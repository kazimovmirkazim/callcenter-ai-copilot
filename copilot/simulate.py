"""Simulate one quarter of assistant usage to feed the monitoring dashboard (synthetic)."""
from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pandas as pd

from .gateway import Gateway, load_json

ROOT = Path(__file__).resolve().parent.parent


def main(days: int = 90, seed: int = 7) -> Path:
    rng = random.Random(seed)
    log = ROOT / "logs" / "usage.jsonl"
    if log.exists():
        log.unlink()
    gw = Gateway(log_path=log)
    users = load_json(ROOT / "config" / "roles.json")["users"]
    cases = [json.loads(l) for l in (ROOT / "eval" / "testset.jsonl").read_text(encoding="utf-8").splitlines() if l.strip()]
    qa = [c["question"] for c in cases if "expect_block" not in c]
    risky = [c["question"] for c in cases if "expect_block" in c]
    inquiries = pd.read_csv(ROOT / "data" / "inquiries.csv")["text"].tolist()
    off_topic = ["What is the weather tomorrow?", "Write a poem about cars", "Who won the football match?"]
    start = datetime(2026, 10, 1, 9, tzinfo=timezone.utc)
    for d in range(days):
        day = start + timedelta(days=d)
        if day.weekday() == 6:
            continue
        adoption = min(1.0, 0.3 + d / 60)          # phased rollout: usage grows over the quarter
        for u in users:
            n = int(rng.gauss(14, 4) * adoption) if u["role"] == "agent" else int(rng.gauss(6, 2) * adoption)
            for _ in range(max(0, n)):
                r = rng.random()
                q = (rng.choice(qa) if r < 0.45 else rng.choice(inquiries) if r < 0.95
                     else rng.choice(off_topic) if r < 0.99 else rng.choice(risky))
                gw.ask(u, q, ts=day + timedelta(minutes=rng.randint(0, 540)))
    return log


if __name__ == "__main__":
    print(main())
