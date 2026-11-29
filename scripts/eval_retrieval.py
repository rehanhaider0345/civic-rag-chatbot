"""Retrieval evaluation: hit@1, hit@3, MRR on the labelled eval set,
comparing dense-only, BM25-only and hybrid search.

Run:  python -m scripts.eval_retrieval
"""
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

import rag.retriever as r
from rag.embeddings import embed
from rag.intent import detect_intent
from tests.eval_set import EVAL_SET


def production_ranks():
    """Full production retrieval: hybrid + Roman Urdu expansion + topic boost."""
    out = []
    for q, expected in EVAL_SET:
        docs, _ = r.get_docs(q, intent=detect_intent(q))
        order = [d.metadata["source"] for d in docs]
        out.append(order.index(expected) + 1 if expected in order else None)
    return out


def ranks(weight):
    vectors, chunks, tfs, lengths, idf = r._load_index()
    out = []
    for q, expected in EVAL_SET:
        q = r.expand_query(q)
        dense = vectors @ embed([q])[0]
        sparse = r._bm25(q, tfs, lengths, idf)
        if sparse.max() > 0:
            sparse = sparse / sparse.max()
        score = weight * dense + (1 - weight) * sparse
        order = [chunks[i]["source"] for i in np.argsort(-score)[:5]]
        out.append(order.index(expected) + 1 if expected in order else None)
    return out


def metrics(rs):
    n = len(rs)
    return (sum(1 for x in rs if x == 1) / n,
            sum(1 for x in rs if x and x <= 3) / n,
            sum(1 / x for x in rs if x) / n)


if __name__ == "__main__":
    print(f"{len(EVAL_SET)} labelled queries\n")
    print(f"{'method':<26}{'hit@1':>8}{'hit@3':>8}{'MRR':>8}")
    for name, w in [("Dense only", 1.0), ("BM25 only", 0.0), (f"Hybrid (w={r.DENSE_WEIGHT})", r.DENSE_WEIGHT)]:
        h1, h3, mrr = metrics(ranks(w))
        print(f"{name:<26}{h1:>8.2f}{h3:>8.2f}{mrr:>8.2f}")
    h1, h3, mrr = metrics(production_ranks())
    print(f"{'Hybrid + topic boost':<26}{h1:>8.2f}{h3:>8.2f}{mrr:>8.2f}")
