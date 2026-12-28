from datetime import datetime

from copilot.integrations import CRM, ERP, book_test_drive


def test_book_test_drive_creates_event_and_draft_without_personal_data_in_log(tmp_path):
    log = tmp_path / "actions.jsonl"
    rec = book_test_drive(2, datetime(2027, 1, 12, 11, 0), outbox=tmp_path / "outbox", log_path=log)
    lead = CRM().get_lead(2)
    assert rec["status"] == "booked"
    assert (tmp_path / "outbox" / rec["event"]).exists()
    assert (tmp_path / "outbox" / rec["email_draft"]).exists()
    text = log.read_text(encoding="utf-8")
    assert lead["customer_name"] not in text


def test_erp_skips_models_out_of_stock():
    assert all(int(r["in_stock"]) > 0 for r in ERP().available("Borealis"))
