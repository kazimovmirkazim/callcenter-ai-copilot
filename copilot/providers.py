"""LLM provider adapters behind one interface.

OfflineProvider needs no key and is used in tests and the demo: it answers
extractively from the retrieved context, so results are reproducible.
Anthropic, OpenAI and Azure OpenAI adapters call the public REST APIs with keys
from environment variables. Prices are configured in config/models.json.
"""
from __future__ import annotations

import json
import os
import re
import time
import urllib.request
from dataclasses import dataclass


@dataclass
class Reply:
    text: str
    model: str
    input_tokens: int
    output_tokens: int
    latency_ms: float


def approx_tokens(text: str) -> int:
    return max(1, round(len(text) / 4))


class OfflineProvider:
    """Deterministic baseline: returns the context sentences that best overlap the question."""

    name = "offline-extractive"

    def complete(self, system: str, prompt: str, max_sentences: int = 2) -> Reply:
        t0 = time.perf_counter()
        question = prompt.split("QUESTION:")[-1]
        context = prompt.split("CONTEXT:")[-1].split("QUESTION:")[0]
        q = set(re.findall(r"[a-z0-9]+", question.lower())) - {"the", "a", "is", "what", "how", "do", "i", "to", "of", "for", "can"}
        sents = [s.strip() for s in re.split(r"(?<=[.!?])\s+", context) if len(s.split()) > 3]
        ranked = sorted(sents, key=lambda s: -len(q & set(re.findall(r"[a-z0-9]+", s.lower()))))
        text = " ".join(ranked[:max_sentences]) or "I could not find this in the knowledge base."
        return Reply(text, self.name, approx_tokens(system + prompt), approx_tokens(text), (time.perf_counter() - t0) * 1000)


class _HttpProvider:
    url = ""
    key_env = ""

    def __init__(self, model: str):
        self.model = model
        self.name = model
        self.key = os.environ.get(self.key_env, "")
        if not self.key:
            raise RuntimeError(f"Set {self.key_env} to use {self.model}")

    def _post(self, url: str, body: dict, headers: dict) -> dict:
        req = urllib.request.Request(url, json.dumps(body).encode(), {"content-type": "application/json", **headers})
        with urllib.request.urlopen(req, timeout=60) as r:
            return json.loads(r.read())


class AnthropicProvider(_HttpProvider):
    key_env = "ANTHROPIC_API_KEY"

    def complete(self, system: str, prompt: str, max_tokens: int = 400) -> Reply:
        t0 = time.perf_counter()
        d = self._post("https://api.anthropic.com/v1/messages",
                       {"model": self.model, "max_tokens": max_tokens, "system": system,
                        "messages": [{"role": "user", "content": prompt}]},
                       {"x-api-key": self.key, "anthropic-version": "2023-06-01"})
        text = "".join(b.get("text", "") for b in d["content"])
        u = d.get("usage", {})
        return Reply(text, self.model, u.get("input_tokens", 0), u.get("output_tokens", 0), (time.perf_counter() - t0) * 1000)


class OpenAIProvider(_HttpProvider):
    key_env = "OPENAI_API_KEY"
    endpoint = "https://api.openai.com/v1/chat/completions"

    def _headers(self) -> dict:
        return {"authorization": f"Bearer {self.key}"}

    def complete(self, system: str, prompt: str, max_tokens: int = 400) -> Reply:
        t0 = time.perf_counter()
        d = self._post(self.endpoint,
                       {"model": self.model, "max_tokens": max_tokens,
                        "messages": [{"role": "system", "content": system}, {"role": "user", "content": prompt}]},
                       self._headers())
        u = d.get("usage", {})
        return Reply(d["choices"][0]["message"]["content"], self.model, u.get("prompt_tokens", 0),
                     u.get("completion_tokens", 0), (time.perf_counter() - t0) * 1000)


class AzureOpenAIProvider(OpenAIProvider):
    key_env = "AZURE_OPENAI_API_KEY"

    def __init__(self, model: str):
        super().__init__(model)
        base = os.environ.get("AZURE_OPENAI_ENDPOINT", "").rstrip("/")
        self.endpoint = f"{base}/openai/deployments/{model}/chat/completions?api-version=2024-06-01"

    def _headers(self) -> dict:
        return {"api-key": self.key}


def get_provider(spec: str):
    """spec examples: 'offline', 'anthropic:<model>', 'openai:<model>', 'azure:<deployment>'."""
    if spec == "offline":
        return OfflineProvider()
    kind, _, model = spec.partition(":")
    return {"anthropic": AnthropicProvider, "openai": OpenAIProvider, "azure": AzureOpenAIProvider}[kind](model)
