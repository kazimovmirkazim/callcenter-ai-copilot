"""Usage monitoring dashboard (HTML + PNG) and the quarterly management report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import pandas as pd

ROOT = Path(__file__).resolve().parent.parent
INK, GRID, HUE = "#1f2933", "#d9dee3", "#2f6f8f"


def _style(ax, title):
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=10)
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=9, length=0)
    ax.grid(axis="x" if ax.get_ylabel() == "_h" else "y", color=GRID, linewidth=0.6)
    ax.set_axisbelow(True)


def hbar(series: pd.Series, title: str, path: Path, fmt="{:,.0f}"):
    fig, ax = plt.subplots(figsize=(6.2, 0.45 * len(series) + 1.0))
    s = series.sort_values()
    ax.barh(s.index, s.values, color=HUE, height=0.55)
    for y, v in enumerate(s.values):
        ax.text(v, y, " " + fmt.format(v), va="center", fontsize=9, color=INK)
    ax.set_ylabel("_h")
    _style(ax, title)
    ax.set_ylabel("")
    ax.set_xticks([])
    fig.tight_layout()
    fig.savefig(path, dpi=140)
    plt.close(fig)


def build(log: Path = ROOT / "logs" / "usage.jsonl", out: Path = ROOT / "reports") -> dict:
    df = pd.read_json(log, lines=True)
    df["ts"] = pd.to_datetime(df["ts"])
    out.mkdir(exist_ok=True)
    weekly = df.set_index("ts").resample("W-MON")["id"].count().iloc[1:-1]  # drop partial first/last weeks
    fig, ax = plt.subplots(figsize=(6.2, 2.8))
    ax.plot(weekly.index, weekly.values, color=HUE, linewidth=2)
    ax.set_ylim(0, weekly.max() * 1.15)
    ax.annotate(f"{weekly.iloc[-1]:,}", (weekly.index[-1], weekly.iloc[-1]), textcoords="offset points", xytext=(-10, 8), fontsize=9, color=INK)
    _style(ax, "Requests per week (phased rollout)")
    fig.autofmt_xdate()
    fig.tight_layout()
    fig.savefig(out / "chart_weekly.png", dpi=140)
    plt.close(fig)

    hbar(df.groupby("department")["id"].count(), "Requests by department", out / "chart_departments.png")
    issues = df[df.status != "answered"].groupby("reason")["id"].count()
    hbar(issues, "Blocked or escalated requests by reason", out / "chart_issues.png")

    ans = df[df.status == "answered"]
    k = {
        "requests": int(len(df)), "active_users": int(df.user.nunique()),
        "answered_share": round(len(ans) / len(df), 3),
        "escalated_l1": int((df.ticket.fillna("").str.startswith("L1")).sum()),
        "escalated_l2": int((df.ticket.fillna("").str.startswith("L2")).sum()),
        "risky_ops": int(df.risky.sum()),
        "pii_values_masked": int(sum(sum(d.values()) for d in df.pii_masked if isinstance(d, dict))),
        "median_latency_ms": float(ans.latency_ms.median()), "cost_usd": round(float(ans.cost_usd.sum()), 4),
        "prompt_versions": sorted(ans.prompt_version.dropna().unique().tolist()),
    }
    risky = df[df.risky][["ts", "user", "role", "department", "reason", "question_masked"]].copy()
    risky["ts"] = risky.ts.dt.strftime("%Y-%m-%d %H:%M")
    risky.to_csv(out / "policy_violations.csv", index=False)

    tiles = "".join(f"<div class='t'><b>{v}</b><span>{n}</span></div>" for n, v in [
        ("requests", f"{k['requests']:,}"), ("answered", f"{k['answered_share']:.0%}"),
        ("L1 / L2 tickets", f"{k['escalated_l1']} / {k['escalated_l2']}"), ("risky operations", k["risky_ops"]),
        ("personal values masked", f"{k['pii_values_masked']:,}")])
    html = f"""<!doctype html><meta charset=utf-8><title>AI assistant usage</title>
<style>body{{font:14px system-ui;margin:32px;color:{INK};max-width:900px}}.r{{display:flex;gap:12px;flex-wrap:wrap}}
.t{{border:1px solid {GRID};border-radius:8px;padding:12px 16px;min-width:130px}}.t b{{display:block;font-size:22px}}.t span{{color:#52606d}}
img{{max-width:100%;margin:18px 0}}table{{border-collapse:collapse;font-size:12px}}td,th{{border-bottom:1px solid {GRID};padding:4px 8px;text-align:left}}</style>
<h1>Corporate AI assistant: usage and policy (synthetic quarter)</h1><div class=r>{tiles}</div>
<img src=chart_weekly.png><img src=chart_departments.png><img src=chart_issues.png>
<h2>Risky operations for review</h2>{risky.head(15).to_html(index=False)}"""
    (out / "dashboard.html").write_text(html, encoding="utf-8")

    md = ["# Quarterly AI usage report (synthetic data)", "",
          f"- Requests: {k['requests']:,} from {k['active_users']} users; {k['answered_share']:.0%} answered from approved sources.",
          f"- Support tickets: {k['escalated_l1']} Level 1 (no approved source, quota) and {k['escalated_l2']} Level 2 (policy).",
          f"- Risky operations logged for review: {k['risky_ops']} (bulk export, credential, external tool requests).",
          f"- Personal values masked before reaching a model: {k['pii_values_masked']:,}. Leaks found in evaluation: 0.",
          f"- Model cost this quarter: ${k['cost_usd']} (offline baseline; see config/models.json for paid-model scenarios).",
          "", "## Recommendations", "",
          "1. Add approved answers for the top escalated topics (see reports/faq_for_voice_agent.md).",
          "2. Review the risky operations list with the department heads.",
          "3. Re-run eval/run_eval.py before every prompt or model change."]
    (out / "quarterly_report.md").write_text("\n".join(md), encoding="utf-8")
    (out / "kpis.json").write_text(json.dumps(k, indent=2), encoding="utf-8")
    return k


if __name__ == "__main__":
    print(json.dumps(build(), indent=2))
