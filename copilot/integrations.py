"""Connectors to corporate systems: CRM, ERP, calendar and email.

All four work on local synthetic files so the flow can be tested end to end:
- CRM: data/leads.csv (lead card)
- ERP: data/erp_stock.csv (cars in stock and list price)
- Calendar: an .ics event written to the outbox folder
- Email: a draft .eml written to the outbox folder; nothing is ever sent

In production each class is replaced by the vendor API with the same method
names. Every action is written to the audit log with personal data masked.
"""
from __future__ import annotations

import csv
import json
from datetime import datetime, timedelta
from email.message import EmailMessage
from pathlib import Path

from .pii import Masker

ROOT = Path(__file__).resolve().parent.parent


class CRM:
    def __init__(self, path: Path = ROOT / "data" / "leads.csv"):
        with open(path, encoding="utf-8") as f:
            self.leads = {r["lead_id"]: r for r in csv.DictReader(f)}

    def get_lead(self, lead_id: str | int) -> dict:
        return self.leads[str(lead_id)]


class ERP:
    def __init__(self, path: Path = ROOT / "data" / "erp_stock.csv"):
        with open(path, encoding="utf-8") as f:
            self.stock = list(csv.DictReader(f))

    def available(self, brand: str) -> list[dict]:
        return [r for r in self.stock if r["brand"] == brand and int(r["in_stock"]) > 0]


class Calendar:
    def __init__(self, outbox: Path):
        self.outbox = Path(outbox); self.outbox.mkdir(parents=True, exist_ok=True)

    def book(self, title: str, start: datetime, minutes: int = 45) -> Path:
        fmt = "%Y%m%dT%H%M%S"
        end = start + timedelta(minutes=minutes)
        ics = ("BEGIN:VCALENDAR\nVERSION:2.0\nBEGIN:VEVENT\n"
               f"DTSTART:{start.strftime(fmt)}\nDTEND:{end.strftime(fmt)}\nSUMMARY:{title}\n"
               "END:VEVENT\nEND:VCALENDAR\n")
        p = self.outbox / f"event_{start.strftime(fmt)}.ics"
        p.write_text(ics, encoding="utf-8")
        return p


class Email:
    """Writes drafts only. A person reviews and sends them from the mail client."""
    def __init__(self, outbox: Path):
        self.outbox = Path(outbox); self.outbox.mkdir(parents=True, exist_ok=True)

    def draft(self, to_name: str, subject: str, body: str) -> Path:
        msg = EmailMessage()
        msg["To"], msg["Subject"] = to_name, subject
        msg.set_content(body)
        p = self.outbox / f"draft_{abs(hash(subject + body)) % 10**8}.eml"
        p.write_bytes(bytes(msg))
        return p


def book_test_drive(lead_id: int, start: datetime, outbox: Path, log_path: Path | None = None) -> dict:
    """CRM lead -> ERP stock check -> calendar event -> email draft -> masked audit record."""
    lead = CRM().get_lead(lead_id)
    cars = ERP().available(lead["brand"])
    if not cars:
        record = {"action": "book_test_drive", "lead_id": lead_id, "status": "no_stock", "brand": lead["brand"]}
    else:
        car = cars[0]
        event = Calendar(outbox).book(f"Test drive {car['model']} (lead {lead_id})", start)
        body = (f"Dear {lead['customer_name']},\n\nyour test drive of the {car['model']} is booked for "
                f"{start:%d.%m.%Y at %H:%M}. List price: {int(car['list_price_azn']):,} AZN.\n\nNova Motors")
        draft = Email(outbox).draft(lead["customer_name"], "Your test drive", body)
        m = Masker(names={lead["customer_name"]})
        record = {"action": "book_test_drive", "lead_id": lead_id, "status": "booked", "model": car["model"],
                  "event": event.name, "email_draft": draft.name, "email_masked": m.mask(body)}
    if log_path:
        with open(log_path, "a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
    return record
