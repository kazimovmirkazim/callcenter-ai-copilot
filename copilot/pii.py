"""Reversible masking of personal data before a prompt leaves the company.

Personal values are replaced with tokens such as [PHONE_1]; the mapping stays
local so the answer can be restored for the agent. Nothing unmasked is sent to
an external model.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

PATTERNS: list[tuple[str, re.Pattern]] = [
    ("EMAIL", re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")),
    ("CARD", re.compile(r"\b(?:\d{4}[ -]?){3}\d{4}\b")),
    ("PHONE", re.compile(r"(?:\+994|\b0)[ -]?\(?\d{2}\)?[ -]?\d{3}[ -]?\d{2}[ -]?\d{2}\b")),
    ("FIN", re.compile(r"\bFIN(?: code)?[: ]+[0-9A-Z]{7}\b", re.I)),
    ("IBAN", re.compile(r"\bAZ\d{2}[A-Z]{4}\d{20}\b")),
    # self-introductions in free text: "this is Aysel Mammadova", "my name is ..."
    ("NAME", re.compile(r"(?<=\bthis is )[A-Z][a-z]+(?: [A-Z][a-z]+)?|(?<=\bmy name is )[A-Z][a-z]+(?: [A-Z][a-z]+)?|(?<=\bmənim adım )[A-ZƏÖÜÇŞĞİ][a-zəöüçşğı]+")),
]


@dataclass
class Masker:
    """Masks known patterns plus any names from a local dictionary."""

    names: set[str] = field(default_factory=set)
    mapping: dict[str, str] = field(default_factory=dict)
    _counts: dict[str, int] = field(default_factory=dict)

    def _token(self, kind: str, value: str) -> str:
        for tok, val in self.mapping.items():
            if val == value:
                return tok
        self._counts[kind] = self._counts.get(kind, 0) + 1
        tok = f"[{kind}_{self._counts[kind]}]"
        self.mapping[tok] = value
        return tok

    def mask(self, text: str) -> str:
        for kind, pat in PATTERNS:
            text = pat.sub(lambda m, k=kind: self._token(k, m.group(0)), text)
        for name in sorted(self.names, key=len, reverse=True):
            text = re.sub(rf"\b{re.escape(name)}\b", lambda m: self._token("NAME", m.group(0)), text)
        return text

    def unmask(self, text: str) -> str:
        for tok, val in self.mapping.items():
            text = text.replace(tok, val)
        return text

    def found(self) -> dict[str, int]:
        return dict(self._counts)


def leaks(text: str, secrets: list[str]) -> list[str]:
    """Return the secret values that still appear in a text (used in tests and eval)."""
    return [s for s in secrets if s and s in text]
