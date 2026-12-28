"""Build an FAQ knowledge file for the AI voice agent from a year of customer inquiries.

Steps: mask personal data -> cluster inquiry texts (TF-IDF + KMeans, k chosen by
silhouette) -> rank topics by volume -> pick the most typical question of each
topic -> answer it from the approved knowledge base (RAG) -> flag topics with no
approved answer for a business owner. Output: contexts grouped by category (CSV for upload to the bot knowledge base),
JSON, and Markdown for review. Inactive contexts wait for an approved answer.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.cluster import KMeans
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import adjusted_rand_score, silhouette_score

from .pii import Masker
from .providers import OfflineProvider
from .rag import Retriever

ROOT = Path(__file__).resolve().parent.parent


def build_faq(inquiries: pd.DataFrame, k_range=range(5, 13), seed: int = 0) -> tuple[list[dict], dict]:
    masker = Masker()
    texts = [masker.mask(t) for t in inquiries["text"]]
    clean = [" ".join(w for w in t.split() if not w.startswith("[")) for t in texts]
    vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=3, sublinear_tf=True)
    X = vec.fit_transform(clean)

    best = None
    for k in k_range:
        km = KMeans(n_clusters=k, n_init=10, random_state=seed).fit(X)
        s = silhouette_score(X, km.labels_, sample_size=min(1500, X.shape[0]), random_state=seed)
        if best is None or s > best[0]:
            best = (s, k, km)
    sil, k, km = best

    retriever = Retriever(ROOT / "data" / "kb", top_k=2)
    llm = OfflineProvider()
    terms = np.array(vec.get_feature_names_out())
    faq = []
    for c in range(k):
        idx = np.where(km.labels_ == c)[0]
        center = km.cluster_centers_[c]
        rep = idx[np.argmax(X[idx] @ center)]
        question = clean[rep]
        hits = retriever.search(question)
        if hits:
            ctx = " ".join(h.text for h, _ in hits)
            answer = llm.complete("", f"CONTEXT: {ctx}\nQUESTION: {question}").text
            status = "ready"
        else:
            answer, status = "", "needs_owner_answer"
        faq.append({
            "topic_terms": ", ".join(terms[center.argsort()[::-1][:4]]),
            "volume": int(len(idx)), "share": round(len(idx) / len(texts), 3),
            "question": question, "answer": answer, "status": status,
            "sources": [f"{h.doc}#{h.section}" for h, _ in hits],
        })
    faq.sort(key=lambda r: -r["volume"])
    stats = {"inquiries": len(texts), "k": k, "silhouette": round(float(sil), 3),
             "pii_masked": masker.found(),
             "ready": sum(r["status"] == "ready" for r in faq)}
    if "true_topic" in inquiries:  # synthetic data has labels, so clustering quality can be checked
        stats["adjusted_rand_index"] = round(float(adjusted_rand_score(inquiries["true_topic"], km.labels_)), 3)
    return faq, stats


CATEGORY = {"01_telesales_script": "Sales and test drive", "02_objection_handling": "Sales and test drive",
            "03_warranty_service": "Warranty and service", "04_credit_terms": "Credit and trade-in",
            "05_data_privacy_for_agents": "Personal data", "06_escalation": "Complaints and support"}


def to_contexts(faq: list[dict]) -> list[dict]:
    """Bot knowledge-base format: one context = question variants + answer, grouped by category."""
    rows = []
    for r in faq:
        doc = r["sources"][0].split("#")[0] if r["sources"] else ""
        rows.append({"content": f"Question: {r['question']} Answer: {r['answer']}",
                     "category": CATEGORY.get(doc, "Uncategorized"),
                     "used_by": "Chat bot; Voice agent", "status": "active" if r["status"] == "ready" else "inactive",
                     "volume": r["volume"]})
    return rows


def write(faq: list[dict], stats: dict, out_dir: Path) -> None:
    out_dir.mkdir(parents=True, exist_ok=True)
    pd.DataFrame(to_contexts(faq)).to_csv(out_dir / "kb_contexts_upload.csv", index=False)
    (out_dir / "faq_for_voice_agent.json").write_text(json.dumps({"stats": stats, "faq": faq}, indent=2, ensure_ascii=False), encoding="utf-8")
    lines = ["# FAQ for the AI voice agent (generated)", "",
             f"Built from {stats['inquiries']} inquiries, {stats['k']} topics (silhouette {stats['silhouette']}). "
             f"{stats['ready']} topics have an approved answer; the rest go to a business owner.", ""]
    for i, r in enumerate(faq, 1):
        lines += [f"## {i}. {r['question']}", f"*Volume: {r['volume']} ({r['share']:.0%}) | status: {r['status']} | sources: {', '.join(r['sources']) or '-'}*", "",
                  r["answer"] or "_No approved answer yet; send to the topic owner._", ""]
    (out_dir / "faq_for_voice_agent.md").write_text("\n".join(lines), encoding="utf-8")


if __name__ == "__main__":
    df = pd.read_csv(ROOT / "data" / "inquiries.csv")
    faq, stats = build_faq(df)
    write(faq, stats, ROOT / "reports")
    print(json.dumps(stats, indent=2))
