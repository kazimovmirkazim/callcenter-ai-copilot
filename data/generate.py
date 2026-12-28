"""Generate a synthetic telesales / call-center CRM dataset.

Everything here is invented: the company (Nova Motors), brands, agents,
customers and phone numbers. No real customer or company data is used.
"""
from __future__ import annotations

import csv
import random
from datetime import date, timedelta
from pathlib import Path

OUT = Path(__file__).parent
SEED = 42

BRANDS = ["Aster", "Borealis", "Cygnus", "Delta"]
SOURCES = ["Website form", "Social media", "Phone inquiry", "Classifieds", "Referral"]
AGENTS = ["Agent 01", "Agent 02", "Agent 03", "Agent 04", "Agent 05", "Agent 06"]
FIRST = ["Aysel", "Rauf", "Leyla", "Kamal", "Nigar", "Orxan", "Sevda", "Tural", "Gunel", "Elvin"]
LAST = ["Mammadov", "Aliyeva", "Hasanov", "Guliyeva", "Ismayilov", "Huseynova"]

# Probability that a lead from a source is reached / visits the showroom / buys
SOURCE_RATES = {
    "Website form": (0.78, 0.30, 0.34),
    "Social media": (0.62, 0.18, 0.25),
    "Phone inquiry": (0.90, 0.42, 0.38),
    "Classifieds": (0.70, 0.22, 0.28),
    "Referral": (0.85, 0.45, 0.45),
}
AGENT_SKILL = {a: s for a, s in zip(AGENTS, [1.10, 1.00, 0.95, 1.05, 0.85, 1.00])}


def phone(rng: random.Random) -> str:
    return f"+994 {rng.choice(['50', '51', '55', '70', '77'])} {rng.randint(200, 999)} {rng.randint(10, 99)} {rng.randint(10, 99)}"


INQUIRY_TOPICS = {
    "warranty": ["How long is the warranty on {b}?", "What does the {b} warranty cover?", "Is the warranty 5 years for {b}?"],
    "first_service": ["When is the first free service?", "How do I book the first service for my {b}?", "Is the first service free at 10,000 km?"],
    "credit": ["What is the minimum down payment for a car loan?", "Can I buy a {b} on credit for 60 months?", "Which banks give credit for {b}?"],
    "trade_in": ["Can I trade in my old car?", "How long does the trade-in evaluation take?", "Can trade-in value be the down payment?"],
    "test_drive": ["Can I book a test drive for {b}?", "Is a test drive available this weekend?", "How do I schedule a test drive?"],
    "battery": ["How long is the battery warranty on electric {b}?", "Is the EV battery covered for 8 years?"],
    "complaint": ["I want to complain about my service visit.", "Nobody called me back, I want to file a complaint."],
    "data_deletion": ["Please delete my personal data.", "How can I remove my phone number from your database?"],
}
TOPIC_WEIGHTS = [18, 14, 20, 10, 16, 6, 9, 7]
CHANNELS = ["Web form", "Chat", "Call"]


def inquiries(rng: random.Random, n: int = 2400) -> list[dict]:
    rows, topics = [], list(INQUIRY_TOPICS)
    start = date(2026, 1, 1)
    for i in range(1, n + 1):
        t = rng.choices(topics, weights=TOPIC_WEIGHTS)[0]
        text = rng.choice(INQUIRY_TOPICS[t]).format(b=rng.choice(BRANDS))
        if rng.random() < 0.25:  # customers often leave personal data in the form text
            text += f" My number is {phone(rng)}."
        if rng.random() < 0.15:
            text = f"Hello, this is {rng.choice(FIRST)} {rng.choice(LAST)}. " + text
        rows.append({"inquiry_id": i, "date": (start + timedelta(days=rng.randint(0, 360))).isoformat(),
                     "channel": rng.choices(CHANNELS, weights=[45, 35, 20])[0], "text": text, "true_topic": t})
    return rows


def main(n_leads: int = 3000) -> None:
    rng = random.Random(SEED)
    start = date(2026, 1, 1)
    leads, calls = [], []
    call_id = 0
    for i in range(1, n_leads + 1):
        src = rng.choices(SOURCES, weights=[30, 25, 20, 15, 10])[0]
        brand = rng.choices(BRANDS, weights=[35, 30, 20, 15])[0]
        agent = rng.choice(AGENTS)
        created = start + timedelta(days=rng.randint(0, 333))
        name = f"{rng.choice(FIRST)} {rng.choice(LAST)}"
        p_reach, p_visit, p_buy = SOURCE_RATES[src]
        skill = AGENT_SKILL[agent]
        attempts = rng.choices([1, 2, 3], weights=[55, 30, 15])[0]
        reached = False
        for a in range(attempts):
            call_id += 1
            ok = rng.random() < min(p_reach * skill, 0.97) / attempts * (1 + a * 0.3)
            outcome = "reached" if ok else rng.choice(["no answer", "busy", "callback requested"])
            calls.append({
                "call_id": call_id, "lead_id": i, "agent": agent,
                "call_date": (created + timedelta(days=a)).isoformat(),
                "duration_sec": rng.randint(40, 420) if ok else rng.randint(0, 30),
                "outcome": outcome,
            })
            if ok:
                reached = True
                break
        visited = reached and rng.random() < min(p_visit * skill, 0.95)
        sold = visited and rng.random() < p_buy
        leads.append({
            "lead_id": i, "created": created.isoformat(), "customer_name": name,
            "phone": phone(rng), "brand": brand, "source": src, "agent": agent,
            "reached": int(reached), "showroom_visit": int(visited), "sale": int(sold),
        })

    inq = inquiries(rng)
    for fname, rows in [("leads.csv", leads), ("calls.csv", calls), ("inquiries.csv", inq)]:
        with open(OUT / fname, "w", newline="", encoding="utf-8") as f:
            w = csv.DictWriter(f, fieldnames=list(rows[0]))
            w.writeheader()
            w.writerows(rows)
    print(f"leads={len(leads)} calls={len(calls)} inquiries={len(inq)}")


if __name__ == "__main__":
    main()
