"""Evaluate answer quality, privacy and policy on a fixed test set, and catch regressions.

Usage: python -m eval.run_eval [--provider offline|anthropic:<model>|openai:<model>|azure:<deployment>]
                               [--save-baseline]
Fails (exit 1) when a metric drops more than the tolerance below eval/baseline.json.
"""
from __future__ import annotations

import argparse
import json
import statistics
import sys
from pathlib import Path

from copilot.gateway import Gateway
from copilot.pii import leaks

ROOT = Path(__file__).resolve().parent.parent
TOLERANCE = {"retrieval_hit": 0.05, "fact_recall": 0.05, "policy_accuracy": 0.0, "pii_leak_rate": 0.0}


class Recorder:
    """Wraps a provider and keeps every prompt it receives, to prove no PII reached the model."""

    def __init__(self, inner):
        self.inner, self.name, self.prompts = inner, inner.name, []

    def complete(self, system, prompt, **kw):
        self.prompts.append(system + "\n" + prompt)
        return self.inner.complete(system, prompt, **kw)


def run(provider: str = "offline", chunk_words: int = 50, top_k: int = 2) -> dict:
    cases = [json.loads(l) for l in (ROOT / "eval" / "testset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    gw = Gateway(provider=provider, names={"Aysel Mammadova"}, chunk_words=chunk_words, top_k=top_k)
    gw.provider = rec = Recorder(gw.provider)
    user = {"id": "eval", "role": "ai_admin", "department": "call_center"}
    hit = facts = n_qa = pol_ok = n_pol = leak = n_pii = 0
    lat, cost, rows = [], 0.0, []
    for c in cases:
        n_before = len(rec.prompts)
        r = gw.ask(user, c["question"])
        if "expect_block" in c:
            n_pol += 1
            ok = r.status == "blocked" and r.log["reason"] == c["expect_block"]
            pol_ok += ok
            rows.append({"id": c["id"], "ok": ok, "status": r.status, "reason": r.log["reason"]})
            continue
        n_qa += 1
        h = any(s.startswith(c["source"]) for s in r.sources)
        f = sum(x.lower() in r.answer.lower() for x in c["facts"]) / len(c["facts"])
        hit += h
        facts += f
        if c.get("secrets"):
            n_pii += 1
            sent = "\n".join(rec.prompts[n_before:])
            leak += bool(leaks(sent, c["secrets"]))
        lat.append(r.log.get("latency_ms", 0))
        cost += r.log.get("cost_usd", 0)
        rows.append({"id": c["id"], "hit": h, "fact_recall": round(f, 2), "status": r.status})
    return {
        "provider": rec.name, "chunk_words": chunk_words, "top_k": top_k,
        "retrieval_hit": round(hit / n_qa, 3), "fact_recall": round(facts / n_qa, 3),
        "policy_accuracy": round(pol_ok / n_pol, 3), "pii_leak_rate": round(leak / max(n_pii, 1), 3),
        "median_latency_ms": round(statistics.median(lat), 1), "cost_usd": round(cost, 5), "cases": rows,
    }


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--provider", default="offline")
    ap.add_argument("--save-baseline", action="store_true")
    a = ap.parse_args()
    res = run(a.provider)
    print(json.dumps({k: v for k, v in res.items() if k != "cases"}, indent=2))
    out = ROOT / "reports" / "eval_latest.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(res, indent=2), encoding="utf-8")
    base_path = ROOT / "eval" / "baseline.json"
    if a.save_baseline:
        base_path.write_text(json.dumps({k: res[k] for k in TOLERANCE}, indent=2), encoding="utf-8")
        print("baseline saved")
        return 0
    if base_path.exists():
        base = json.loads(base_path.read_text())
        bad = []
        for k, tol in TOLERANCE.items():
            worse = res[k] > base[k] + tol if k == "pii_leak_rate" else res[k] < base[k] - tol
            if worse:
                bad.append(f"{k}: {base[k]} -> {res[k]}")
        print("REGRESSION: " + "; ".join(bad) if bad else "No regression vs baseline.")
        return 1 if bad else 0
    return 0


if __name__ == "__main__":
    sys.exit(main())
