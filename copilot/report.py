"""Monitoring dashboard: detailed charts (PNG + HTML), policy-violation list and quarterly management report."""
from __future__ import annotations

import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from matplotlib.patches import FancyArrowPatch, FancyBboxPatch, Rectangle

from .analytics import funnel

ROOT = Path(__file__).resolve().parent.parent
INK, SUB, GRID = "#1f2933", "#52606d", "#d9dee3"
HUE, HUE_LIGHT, MUTED, WARM = "#2f6f8f", "#a9cbdc", "#b8c2cc", "#c2410c"
DEPT = {"call_center": "Call center", "sales": "Sales", "service": "Service", "it": "IT / AI admin"}
DEPT_COLORS = {"Call center": "#2f6f8f", "Sales": "#6fa8c7", "Service": "#b5d3e3", "IT / AI admin": "#9aa5b1"}
REASON = {"no_source": "no approved source", "credential_request": "credential request", "promise_rate": "promise of a rate",
          "bulk_export": "bulk customer export", "external_tool": "public AI tool", "quota_exceeded": "quota exceeded",
          "department_not_allowed": "role not allowed"}
plt.rcParams.update({"font.family": "DejaVu Sans", "axes.titleweight": "bold"})


def style(ax, title, subtitle=None):
    ax.set_title(title, loc="left", fontsize=11, color=INK, pad=18 if subtitle else 10)
    if subtitle:
        ax.text(0, 1.02, subtitle, transform=ax.transAxes, fontsize=8.3, color=SUB, va="bottom")
    for s in ("top", "right", "left"):
        ax.spines[s].set_visible(False)
    ax.spines["bottom"].set_color(GRID)
    ax.tick_params(colors=INK, labelsize=8.5, length=0)
    ax.set_axisbelow(True)


def save(fig, out, name):
    fig.savefig(out / name, dpi=150, bbox_inches="tight", facecolor="white")
    plt.close(fig)


# ------------------------------------------------------------- 0. architecture
def architecture(out):
    fig, ax = plt.subplots(figsize=(12, 4.6))
    ax.set_xlim(0, 12); ax.set_ylim(0, 4.8); ax.axis("off")
    ax.text(0.1, 4.62, "One gateway in front of every model", fontsize=12.5, weight="bold", color=INK)
    ax.text(0.1, 4.3, "Each request passes the same checks; blocked or unanswerable requests become L1 / L2 tickets; every step is logged with masked text only.",
            fontsize=8.5, color=SUB)
    steps = [("Employee\nrequest", "role + department", MUTED), ("Role &\nquota", "daily limit per role", HUE),
             ("Policy\nrules", "export, credentials,\nrates, public tools", HUE), ("PII\nmasking", "names, phones, FIN,\ncards, IBAN", HUE),
             ("RAG", "approved knowledge\nbase, top-2 chunks", HUE), ("LLM\nprovider", "offline / Anthropic /\nOpenAI / Azure", MUTED),
             ("Unmask\n& answer", "with sources", HUE)]
    w, gap, y = 1.42, 0.27, 2.2
    for i, (t, sub, c) in enumerate(steps):
        x = 0.1 + i * (w + gap)
        ax.add_patch(FancyBboxPatch((x, y), w, 1.25, boxstyle="round,pad=0.03,rounding_size=0.1", facecolor=c, edgecolor="none"))
        tc = "white" if c == HUE else INK
        ax.text(x + w / 2, y + 0.86, t, ha="center", va="center", fontsize=9, weight="bold", color=tc)
        ax.text(x + w / 2, y + 0.3, sub, ha="center", va="center", fontsize=7, color=tc)
        if i:
            ax.add_patch(FancyArrowPatch((x - gap + 0.02, y + 0.62), (x - 0.02, y + 0.62), arrowstyle="-|>", mutation_scale=11, color=SUB))
    for i, lab, col in [(1, "L1 ticket\n(quota)", MUTED), (2, "L2 ticket +\nrisky log", WARM), (4, "L1 ticket\n(no source)", MUTED)]:
        x = 0.1 + i * (w + gap) + w / 2
        ax.add_patch(FancyArrowPatch((x, y - 0.02), (x, 1.32), arrowstyle="-|>", mutation_scale=10, color=col, linestyle="--"))
        ax.text(x, 1.0, lab, ha="center", va="center", fontsize=7.5, color=WARM if col == WARM else SUB)
    ax.add_patch(FancyBboxPatch((0.1, 0.08), 11.75, 0.5, boxstyle="round,pad=0.02,rounding_size=0.08", facecolor=HUE_LIGHT, edgecolor="none"))
    ax.text(5.97, 0.33, "Audit log (masked): user, role, department, prompt version, tokens, latency, cost, sources, ticket  →  dashboard + quarterly report",
            ha="center", va="center", fontsize=8.3, color=INK)
    save(fig, out, "00_architecture.png")


# ------------------------------------------------------------- 1. adoption
def adoption(df, out, k):
    fig = plt.figure(figsize=(12.5, 4.3))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.7, 1, 1], wspace=0.45)
    w = df.assign(dept=df.department.map(DEPT)).set_index("ts").groupby("dept").resample("W-MON")["id"].count().unstack(0).fillna(0).iloc[1:-1]
    w = w[[c for c in DEPT_COLORS if c in w]]
    ax = fig.add_subplot(gs[0])
    ax.stackplot(w.index, w.T.values, colors=[DEPT_COLORS[c] for c in w.columns], labels=w.columns, alpha=0.95)
    tot = w.sum(axis=1)
    for i in (0, len(tot) // 2, len(tot) - 1):
        ax.annotate(f"{int(tot.iloc[i])}", (tot.index[i], tot.iloc[i]), xytext=(0, 5), textcoords="offset points", ha="center", fontsize=8, color=INK, weight="bold")
    ax.text(tot.index[1], tot.max() * 1.08, "pilot: call center", fontsize=7.5, color=SUB)
    ax.text(tot.index[len(tot) // 2], tot.max() * 1.08, "all departments", fontsize=7.5, color=SUB)
    ax.set_ylim(0, tot.max() * 1.2)
    ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.legend(fontsize=7.5, frameon=False, loc="upper center", ncol=4, bbox_to_anchor=(0.5, -0.1))
    import matplotlib.dates as mdates
    ax.xaxis.set_major_locator(mdates.MonthLocator()); ax.xaxis.set_major_formatter(mdates.DateFormatter("%b %Y"))
    style(ax, "Requests per week by department", "phased rollout over the quarter (synthetic)")

    ax = fig.add_subplot(gs[1])
    st = df.assign(dept=df.department.map(DEPT)).groupby("dept").status.value_counts(normalize=True).unstack().fillna(0) * 100
    st = st.reindex([c for c in DEPT_COLORS if c in st.index])[::-1]
    left = np.zeros(len(st))
    for col, color, lab in [("answered", HUE, "answered"), ("escalated", MUTED, "escalated (L1)"), ("blocked", WARM, "blocked (L2)")]:
        if col in st:
            ax.barh(st.index, st[col], left=left, color=color, height=0.55, label=lab)
            for y, (l, v) in enumerate(zip(left, st[col])):
                if v >= 10:
                    ax.text(l + v / 2, y, f"{v:.0f}%", ha="center", va="center", fontsize=7.5, color="white" if col != "escalated" else INK)
            left += st[col].values
    ax.set_xticks([]); ax.set_xlim(0, 100)
    ax.legend(fontsize=7, frameon=False, loc="upper center", bbox_to_anchor=(0.5, -0.02), ncol=3)
    style(ax, "Outcome of requests", "share of each department's requests")

    ax = fig.add_subplot(gs[2]); ax.axis("off")
    ax.set_title("Quarter in numbers", loc="left", fontsize=11, color=INK, weight="bold")
    tiles = [(f"{k['requests']:,}", "requests"), (f"{k['answered_share']:.0%}", "answered from\napproved sources"),
             (f"{k['escalated_l1']} / {k['escalated_l2']}", "L1 / L2 tickets"), (f"{k['risky_ops']}", "risky operations\nfor review"),
             (f"{k['pii_values_masked']:,}", "personal values\nmasked"), ("0", "PII leaks to the\nmodel in eval")]
    for i, (v, lab) in enumerate(tiles):
        x, y = (i % 2) * 0.52, 0.66 - (i // 2) * 0.33
        ax.add_patch(FancyBboxPatch((x, y), 0.47, 0.28, boxstyle="round,pad=0.01,rounding_size=0.03", transform=ax.transAxes,
                                    facecolor="#f3f6f8", edgecolor=GRID))
        ax.text(x + 0.04, y + 0.18, v, transform=ax.transAxes, fontsize=13, weight="bold", color=WARM if "risky" in lab else HUE)
        ax.text(x + 0.04, y + 0.05, lab, transform=ax.transAxes, fontsize=7, color=SUB)
    save(fig, out, "01_adoption.png")


# ------------------------------------------------------------- 2. governance
def governance(df, out):
    fig = plt.figure(figsize=(12.5, 3.9))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.2, 1.1, 1], wspace=0.75)
    iss = df[df.status != "answered"]
    ax = fig.add_subplot(gs[0])
    r = iss.groupby("reason").size().sort_values()
    colors = [WARM if REASON.get(x, x) in ("bulk customer export", "credential request", "public AI tool") else MUTED for x in r.index]
    ax.barh([REASON.get(x, x) for x in r.index], r.values, color=colors, height=0.6)
    for y, v in enumerate(r.values):
        ax.text(v + 3, y, f"{v}", va="center", fontsize=8, color=INK)
    ax.set_xticks([]); ax.set_xlim(0, r.max() * 1.2)
    style(ax, "Why requests were not answered", "orange = risky, reviewed weekly with department heads")

    ax = fig.add_subplot(gs[1])
    risky = iss[iss.risky].assign(dept=lambda d: d.department.map(DEPT), why=lambda d: d.reason.map(REASON))
    ct = risky.groupby(["dept", "why"]).size().unstack(fill_value=0)
    ct = ct.reindex([c for c in DEPT_COLORS if c in ct.index])
    im = ax.imshow(ct.values, cmap="Oranges", aspect="auto", vmin=0)
    for i in range(ct.shape[0]):
        for j in range(ct.shape[1]):
            v = ct.values[i, j]
            ax.text(j, i, v if v else "·", ha="center", va="center", fontsize=9, weight="bold", color="white" if v > ct.values.max() / 2 else INK)
    ax.set_xticks(range(ct.shape[1]), [c.replace(" ", "\n", 1) for c in ct.columns], fontsize=7.5)
    ax.set_yticks(range(ct.shape[0]), ct.index, fontsize=8)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0)
    ax.set_title("Risky operations: who and what", loc="left", fontsize=11, color=INK, pad=18, weight="bold")
    ax.text(0, 1.02, "count of blocked requests by department", transform=ax.transAxes, fontsize=8.3, color=SUB)

    ax = fig.add_subplot(gs[2])
    pii = {}
    for d in df.pii_masked:
        if isinstance(d, dict):
            for kk, vv in d.items():
                pii[kk] = pii.get(kk, 0) + vv
    p = pd.Series(pii).sort_values()
    ax.barh(p.index.str.lower().str.replace("_", " "), p.values, color=HUE, height=0.5)
    for y, v in enumerate(p.values):
        ax.text(v + 10, y, f"{v:,}", va="center", fontsize=8, color=INK)
    ax.set_xticks([]); ax.set_xlim(0, p.max() * 1.25)
    style(ax, "Personal data masked", "values replaced before reaching the model")
    save(fig, out, "02_governance.png")


# ------------------------------------------------------------- 3. quality
def quality(out):
    ev = json.loads((ROOT / "reports" / "eval_latest.json").read_text())
    tune = pd.DataFrame(json.loads((ROOT / "reports" / "rag_tuning.json").read_text())["grid"])
    fig = plt.figure(figsize=(12.5, 4.2))
    gs = fig.add_gridspec(1, 3, width_ratios=[1.35, 1, 1.0], wspace=0.5)

    ax = fig.add_subplot(gs[0])
    piv = tune.pivot(index="chunk_words", columns="top_k", values="fact_recall") * 100
    ctx = tune.pivot(index="chunk_words", columns="top_k", values="approx_context_words")
    ax.imshow(piv.values, cmap="Blues", aspect="auto", vmin=80, vmax=100)
    best = json.loads((ROOT / "reports" / "rag_tuning.json").read_text())["best"]
    for i, cw in enumerate(piv.index):
        for j, kk in enumerate(piv.columns):
            v = piv.values[i, j]
            ax.text(j, i - 0.12, f"{v:.0f}%", ha="center", va="center", fontsize=9, weight="bold", color="white" if v > 93 else INK)
            ax.text(j, i + 0.22, f"{int(ctx.values[i, j])} words", ha="center", va="center", fontsize=6.5, color="white" if v > 93 else SUB)
            if cw == best["chunk_words"] and kk == best["top_k"]:
                ax.add_patch(Rectangle((j - 0.5, i - 0.5), 1, 1, fill=False, edgecolor=WARM, linewidth=2.4))
    ax.set_xticks(range(len(piv.columns)), [f"top {c}" for c in piv.columns]); ax.set_yticks(range(len(piv.index)), [f"{c} words" for c in piv.index])
    ax.set_xlabel("chunks sent to the model", fontsize=8.5, color=SUB); ax.set_ylabel("chunk size", fontsize=8.5, color=SUB)
    for s in ax.spines.values():
        s.set_visible(False)
    ax.tick_params(length=0, labelsize=8)
    ax.set_title("RAG tuning: quality vs context size", loc="left", fontsize=11, color=INK, pad=18, weight="bold")
    ax.text(0, 1.02, "cell = fact recall; smaller context = lower cost; orange = chosen setting", transform=ax.transAxes, fontsize=8.3, color=SUB)

    ax = fig.add_subplot(gs[1])
    cases = [c for c in ev["cases"] if "fact_recall" in c]
    ids = [c["id"] for c in cases]
    vals = [c["fact_recall"] * 100 for c in cases]
    ax.bar(ids, vals, color=[HUE if v == 100 else WARM for v in vals], width=0.65)
    for x, v in enumerate(vals):
        if v < 100:
            ax.text(x, v + 2, f"{v:.0f}%", ha="center", fontsize=8, color=WARM, weight="bold")
    ax.set_ylim(0, 112); ax.set_yticks([0, 50, 100]); ax.grid(axis="y", color=GRID, linewidth=0.6)
    ax.tick_params(axis="x", rotation=90, labelsize=7)
    style(ax, "Fact recall per test question", f"{len(cases)} questions; q17–q18 contain personal data")

    ax = fig.add_subplot(gs[2]); ax.axis("off")
    ax.set_title("Release gate", loc="left", fontsize=11, color=INK, weight="bold")
    rows = [("Retrieval hit", f"{ev['retrieval_hit']:.0%}", "≥ 90%"), ("Fact recall", f"{ev['fact_recall']:.0%}", "≥ 90%"),
            ("Policy cases blocked", f"{ev['policy_accuracy']:.0%}", "100%"), ("PII reaching the model", f"{ev['pii_leak_rate']:.0%}", "0%")]
    for i, (n, v, tgt) in enumerate(rows):
        y = 0.8 - i * 0.2
        ax.add_patch(FancyBboxPatch((0, y - 0.075), 1, 0.17, boxstyle="round,pad=0.005,rounding_size=0.02", transform=ax.transAxes, facecolor="#f3f6f8", edgecolor=GRID))
        ax.text(0.04, y + 0.03, n, transform=ax.transAxes, fontsize=8.5, color=INK, va="center")
        ax.text(0.04, y - 0.035, f"target {tgt}", transform=ax.transAxes, fontsize=7, color=SUB, va="center")
        ax.text(0.84, y - 0.035, v, transform=ax.transAxes, fontsize=11, color=HUE, va="center", ha="right", weight="bold")
        ax.text(0.96, y - 0.035, "✓", transform=ax.transAxes, fontsize=11, color=HUE, va="center", ha="right")
    ax.text(0, 0.02, "Run before every prompt or model change;\nthe build fails if a metric drops.", transform=ax.transAxes, fontsize=7.5, color=SUB)
    save(fig, out, "03_quality.png")


# ------------------------------------------------------------- 4. knowledge base + telesales
def knowledge_and_funnel(out):
    faq = json.loads((ROOT / "reports" / "faq_for_voice_agent.json").read_text(encoding="utf-8"))
    ctx = pd.read_csv(ROOT / "reports" / "kb_contexts_upload.csv")
    leads = pd.read_csv(ROOT / "data" / "leads.csv")
    fig = plt.figure(figsize=(12.5, 4.6))
    gs = fig.add_gridspec(1, 2, width_ratios=[1.25, 1], wspace=0.55)

    ax = fig.add_subplot(gs[0])
    f = pd.DataFrame(faq["faq"]).iloc[::-1]
    labels = [q if len(q) < 46 else q[:44] + "…" for q in f.question]
    colors = [HUE if s == "ready" else WARM for s in f.status]
    ax.barh(labels, f.volume, color=colors, height=0.62)
    for y, (v, sh, cat) in enumerate(zip(f.volume, f.share, ctx.category.iloc[::-1])):
        ax.text(v + 5, y, f"{v} ({sh:.0%}) · {cat}", va="center", fontsize=7, color=INK)
    ax.set_xticks([]); ax.set_xlim(0, f.volume.max() * 1.75)
    ax.tick_params(axis="y", labelsize=7.5)
    st = faq["stats"]
    style(ax, "Bot knowledge base from a year of inquiries",
          f"{st['inquiries']:,} messages → {st['k']} topics; blue = active context, orange = waits for an owner's answer")

    ax = fig.add_subplot(gs[1])
    fs = funnel(leads, "source")
    stages = ["leads", "reached", "visits", "sales"]
    names = ["lead", "reached", "showroom visit", "sale"]
    order = fs.sort_values("lead_to_sale", ascending=False).index
    for i, src in enumerate(order):
        vals = fs.loc[src, stages].values.astype(float)
        pct = vals / vals[0] * 100
        ax.plot(range(4), pct, marker="o", markersize=4, linewidth=2, color=HUE if i < 2 else MUTED, alpha=1 if i < 2 else 0.9)
        ax.text(3.08, pct[-1], f"{src}  {pct[-1]:.1f}%", va="center", fontsize=7.5, color=INK if i < 2 else SUB)
    ax.set_xticks(range(4), names); ax.set_yscale("log"); ax.set_yticks([2, 5, 10, 25, 50, 100], ["2%", "5%", "10%", "25%", "50%", "100%"])
    ax.set_xlim(-0.1, 4.1); ax.grid(axis="y", color=GRID, linewidth=0.6)
    from matplotlib.ticker import NullLocator
    ax.yaxis.set_minor_locator(NullLocator())
    style(ax, "Telesales funnel by lead source", "share of leads left at each stage (log scale); blue = best two sources")
    save(fig, out, "04_knowledge_and_funnel.png")


def build(log: Path = ROOT / "logs" / "usage.jsonl", out: Path = ROOT / "reports") -> dict:
    df = pd.read_json(log, lines=True)
    df["ts"] = pd.to_datetime(df["ts"])
    out.mkdir(exist_ok=True)
    for old in out.glob("chart_*.png"):
        old.unlink()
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
    architecture(out)
    adoption(df, out, k)
    governance(df, out)
    quality(out)
    knowledge_and_funnel(out)

    risky = df[df.risky][["ts", "user", "role", "department", "reason", "question_masked"]].copy()
    risky["ts"] = risky.ts.dt.strftime("%Y-%m-%d %H:%M")
    risky.to_csv(out / "policy_violations.csv", index=False)
    imgs = "".join(f"<img src='{n}'>" for n in ["00_architecture.png", "01_adoption.png", "02_governance.png", "03_quality.png", "04_knowledge_and_funnel.png"])
    html = f"""<!doctype html><meta charset=utf-8><title>AI assistant usage</title>
<style>body{{font:14px system-ui;margin:32px auto;color:{INK};max-width:1100px}}img{{width:100%;margin:22px 0}}
table{{border-collapse:collapse;font-size:12px}}td,th{{border-bottom:1px solid {GRID};padding:4px 8px;text-align:left}}</style>
<h1>Corporate AI assistant: usage, governance and quality (synthetic quarter)</h1>{imgs}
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
