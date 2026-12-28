"""Corporate AI gateway: the single approved door to LLMs.

Every request goes through: role and quota check -> policy check -> PII masking
-> retrieval (RAG) -> model call -> unmasking -> audit log. Blocked or
low-confidence requests open a Level 1 / Level 2 support ticket.
"""
from __future__ import annotations

import json
import re
import uuid
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

from .pii import Masker
from .providers import get_provider
from .rag import Retriever

ROOT = Path(__file__).resolve().parent.parent


def load_json(path: Path) -> dict:
    return json.loads(Path(path).read_text(encoding="utf-8"))


@dataclass
class Result:
    status: str          # answered | blocked | escalated
    answer: str
    sources: list[str]
    ticket: str | None
    log: dict


class Gateway:
    def __init__(self, provider: str = "offline", log_path: Path | None = None, names: set[str] | None = None,
                 chunk_words: int = 50, top_k: int = 2):
        self.roles = load_json(ROOT / "config" / "roles.json")
        self.policy = load_json(ROOT / "config" / "policy.json")
        self.models = load_json(ROOT / "config" / "models.json")
        self.prompts = load_json(ROOT / "prompts" / "library.json")
        self.provider = get_provider(provider)
        self.retriever = Retriever(ROOT / "data" / "kb", chunk_words=chunk_words, top_k=top_k)
        self.names = names or set()
        self.log_path = Path(log_path) if log_path else None
        self.usage: dict[str, int] = {}

    # ---- checks -------------------------------------------------------
    def _quota_left(self, user: dict, day: str) -> int:
        limit = self.roles["roles"][user["role"]]["daily_requests"]
        return limit - self.usage.get(f"{user['id']}|{day}", 0)

    def _policy_violation(self, text: str, user: dict) -> str | None:
        low = text.lower()
        for rule in self.policy["blocked_intents"]:
            if any(re.search(p, low) for p in rule["patterns"]):
                return rule["id"]
        if user["role"] not in self.prompts["departments"].get(user["department"], {}).get("allowed_roles", []):
            return "department_not_allowed"
        return None

    # ---- main entry ---------------------------------------------------
    def ask(self, user: dict, question: str, task: str = "kb_answer", ts: datetime | None = None) -> Result:
        rid = uuid.uuid4().hex[:10]
        ts = ts or datetime.now(timezone.utc)
        day = ts.date().isoformat()
        masker = Masker(names=self.names)
        masked_q = masker.mask(question)
        entry = {"id": rid, "ts": ts.isoformat(timespec="seconds"), "user": user["id"],
                 "role": user["role"], "department": user["department"], "task": task,
                 "pii_masked": masker.found(), "question_masked": masked_q, "model": self.provider.name}

        if self._quota_left(user, day) <= 0:
            return self._finish(entry, "blocked", "Daily quota reached. Ask your Level 1 lead to raise it.", [], "L1", "quota_exceeded")
        violation = self._policy_violation(question, user)
        if violation:
            return self._finish(entry, "blocked", self.policy["messages"].get(violation, "Request blocked by AI policy."), [], "L2", violation)

        hits = self.retriever.search(masked_q)
        if not hits:
            return self._finish(entry, "escalated", "No approved source answers this. A Level 1 ticket was opened.", [], "L1", "no_source")

        dept = self.prompts["departments"][user["department"]]
        tmpl = dept["tasks"].get(task) or self.prompts["shared"][task]
        context = "\n".join(f"[{c.doc} / {c.section}] {c.text}" for c, _ in hits)
        prompt = tmpl["template"].format(context=context, question=masked_q)
        reply = self.provider.complete(tmpl["system"], prompt)
        self.usage[f"{user['id']}|{day}"] = self.usage.get(f"{user['id']}|{day}", 0) + 1

        price = self.models["prices_usd_per_1m"].get(reply.model, {"input": 0, "output": 0})
        entry.update({"prompt_version": tmpl["version"], "input_tokens": reply.input_tokens,
                      "output_tokens": reply.output_tokens, "latency_ms": round(reply.latency_ms, 1),
                      "cost_usd": round(reply.input_tokens / 1e6 * price["input"] + reply.output_tokens / 1e6 * price["output"], 6),
                      "top_score": round(hits[0][1], 3)})
        sources = [f"{c.doc}#{c.section}" for c, _ in hits]
        return self._finish(entry, "answered", masker.unmask(reply.text), sources, None, None)

    def _finish(self, entry: dict, status: str, answer: str, sources: list[str], level: str | None, reason: str | None) -> Result:
        ticket = f"{level}-{entry['id']}" if level else None
        entry.update({"status": status, "reason": reason, "ticket": ticket, "sources": sources,
                      "risky": reason in self.policy["risky_reasons"] if reason else False})
        if self.log_path:
            self.log_path.parent.mkdir(parents=True, exist_ok=True)
            with open(self.log_path, "a", encoding="utf-8") as f:
                f.write(json.dumps(entry, ensure_ascii=False) + "\n")
        return Result(status, answer, sources, ticket, entry)
