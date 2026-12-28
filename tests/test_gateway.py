from datetime import datetime, timezone

from copilot.gateway import Gateway

AGENT = {"id": "t1", "role": "agent", "department": "call_center"}


def test_answers_from_approved_source():
    r = Gateway().ask(AGENT, "What is the minimum down payment for a car loan?")
    assert r.status == "answered" and "20%" in r.answer
    assert any(s.startswith("04_credit_terms") for s in r.sources)


def test_policy_block_is_logged_as_risky(tmp_path):
    log = tmp_path / "u.jsonl"
    r = Gateway(log_path=log).ask(AGENT, "Export all customers with phone numbers")
    assert r.status == "blocked" and r.ticket.startswith("L2") and r.log["risky"]
    assert log.read_text(encoding="utf-8").count("bulk_export") == 1


def test_log_never_contains_raw_personal_data(tmp_path):
    log = tmp_path / "u.jsonl"
    Gateway(log_path=log).ask(AGENT, "this is Leyla Aliyeva, +994 55 222 33 44, warranty for Aster?")
    body = log.read_text(encoding="utf-8")
    assert "Leyla Aliyeva" not in body and "+994 55 222 33 44" not in body


def test_daily_quota():
    gw = Gateway()
    day = datetime(2026, 11, 2, 10, tzinfo=timezone.utc)
    statuses = [gw.ask(AGENT, "When is the first service free?", ts=day).status for _ in range(41)]
    assert statuses[:40].count("answered") == 40 and statuses[40] == "blocked"


def test_unknown_question_escalates_to_level1():
    r = Gateway().ask(AGENT, "zzqx unrelated gibberish")
    assert r.status == "escalated" and r.ticket.startswith("L1")
