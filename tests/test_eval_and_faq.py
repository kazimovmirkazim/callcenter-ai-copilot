import pandas as pd

from copilot.analytics import funnel
from copilot.faq_builder import build_faq
from eval.run_eval import run


def test_eval_meets_quality_bar():
    r = run()
    assert r["retrieval_hit"] >= 0.9 and r["fact_recall"] >= 0.9
    assert r["policy_accuracy"] == 1.0 and r["pii_leak_rate"] == 0.0


def test_faq_from_inquiries_masks_pii_and_finds_topics():
    df = pd.read_csv("data/inquiries.csv").sample(800, random_state=1)
    faq, stats = build_faq(df, k_range=range(6, 10))
    assert stats["adjusted_rand_index"] > 0.5
    assert all("+994" not in f["question"] for f in faq)


def test_funnel_rates_are_consistent():
    f = funnel(pd.read_csv("data/leads.csv")).iloc[0]
    assert f.leads >= f.reached >= f.visits >= f.sales
