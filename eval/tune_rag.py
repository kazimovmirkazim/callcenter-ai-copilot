"""Grid search over retrieval parameters: quality (retrieval hit, fact recall) vs context size (cost)."""
from __future__ import annotations

import json
from pathlib import Path

from eval.run_eval import run

ROOT = Path(__file__).resolve().parent.parent

if __name__ == "__main__":
    rows = []
    for cw in (30, 50, 80, 120):
        for k in (1, 2, 3, 5):
            r = run(chunk_words=cw, top_k=k)
            rows.append({"chunk_words": cw, "top_k": k, "retrieval_hit": r["retrieval_hit"],
                         "fact_recall": r["fact_recall"], "approx_context_words": cw * k})
    best = max(rows, key=lambda r: (r["fact_recall"], r["retrieval_hit"], -r["approx_context_words"]))
    (ROOT / "reports" / "rag_tuning.json").write_text(json.dumps({"best": best, "grid": rows}, indent=2), encoding="utf-8")
    for r in rows:
        print(r)
    print("BEST:", best)
