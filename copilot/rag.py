"""Retrieval over the corporate knowledge base (RAG).

Markdown files are split by section into chunks and indexed with TF-IDF.
chunk_words and top_k are the search parameters tuned by eval/tune_rag.py.
"""
from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity


@dataclass
class Chunk:
    doc: str
    section: str
    text: str


def load_chunks(kb_dir: Path, chunk_words: int = 80) -> list[Chunk]:
    chunks: list[Chunk] = []
    for path in sorted(Path(kb_dir).glob("*.md")):
        title, section, buf = path.stem, "", []
        for line in path.read_text(encoding="utf-8").splitlines() + ["## END"]:
            if line.startswith("## "):
                words = " ".join(buf).split()
                for i in range(0, len(words), chunk_words):
                    piece = " ".join(words[i:i + chunk_words])
                    if piece:
                        chunks.append(Chunk(title, section, piece))
                section, buf = line[3:].strip(), []
            elif not line.startswith("# "):
                buf.append(line.strip())
    return chunks


class Retriever:
    def __init__(self, kb_dir: Path, chunk_words: int = 80, top_k: int = 3, min_score: float = 0.08):
        self.chunks = load_chunks(kb_dir, chunk_words)
        self.top_k, self.min_score = top_k, min_score
        docs = [f"{c.section} {c.text}" for c in self.chunks]
        self.vec = TfidfVectorizer(ngram_range=(1, 2), sublinear_tf=True, stop_words="english")
        self.matrix = self.vec.fit_transform(docs)

    def search(self, query: str) -> list[tuple[Chunk, float]]:
        q = self.vec.transform([re.sub(r"\[[A-Z]+_\d+\]", " ", query)])
        scores = cosine_similarity(q, self.matrix).ravel()
        order = scores.argsort()[::-1][: self.top_k]
        return [(self.chunks[i], float(scores[i])) for i in order if scores[i] >= self.min_score]
