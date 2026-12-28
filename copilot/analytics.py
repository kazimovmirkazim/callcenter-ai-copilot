"""Telesales funnel KPIs from the CRM: lead -> reached -> showroom visit -> sale."""
from __future__ import annotations

from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parent.parent


def funnel(leads: pd.DataFrame, by: str | None = None) -> pd.DataFrame:
    g = leads.groupby(by) if by else leads.assign(_all="All").groupby("_all")
    out = g.agg(leads=("lead_id", "count"), reached=("reached", "sum"),
                visits=("showroom_visit", "sum"), sales=("sale", "sum"))
    out["contact_rate"] = out.reached / out.leads
    out["visit_rate"] = out.visits / out.reached.where(out.reached > 0)
    out["close_rate"] = out.sales / out.visits.where(out.visits > 0)
    out["lead_to_sale"] = out.sales / out.leads
    return out.round(3).sort_values("leads", ascending=False)


def attempts(calls: pd.DataFrame) -> pd.DataFrame:
    """Share of leads reached on the 1st, 2nd and 3rd attempt (is a 3rd call worth it?)."""
    calls = calls.sort_values(["lead_id", "call_id"]).copy()
    calls["attempt"] = calls.groupby("lead_id").cumcount() + 1
    r = calls.groupby("attempt").agg(calls=("call_id", "count"), reached=("outcome", lambda s: (s == "reached").sum()))
    r["reach_rate"] = (r.reached / r.calls).round(3)
    return r


if __name__ == "__main__":
    leads = pd.read_csv(ROOT / "data" / "leads.csv")
    calls = pd.read_csv(ROOT / "data" / "calls.csv")
    print(funnel(leads).to_string(), "\n")
    print(funnel(leads, "source").to_string(), "\n")
    print(funnel(leads, "agent").to_string(), "\n")
    print(attempts(calls).to_string())
