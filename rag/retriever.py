"""Hybrid retrieval: dense cosine similarity (Model2Vec) + sparse BM25 keyword score."""
import json
import logging
import math
import os
import re
from collections import Counter
from dataclasses import dataclass, field
from functools import lru_cache

import numpy as np

from config import INDEX_DIR, SOURCE_TOPICS, TOP_K, TOPIC_BOOST
from rag.embeddings import embed

log = logging.getLogger(__name__)

DENSE_WEIGHT = 0.7      # share of the final score from semantic similarity
SIM_FLOOR, SIM_CEIL = 0.15, 0.75   # cosine range mapped to 0-100% confidence
BM25_K1, BM25_B = 1.5, 0.75

_STOP = set("""a an the and or of to in on for with is are was be my our your i we you it this that
what how who where when which can do does at by from as me please there their about any""".split())


def _tokens(text):
    return [t for t in re.findall(r"[a-z0-9]+", text.lower()) if t not in _STOP and len(t) > 1]


# Roman Urdu -> English terms, appended to the query so both dense and BM25
# search can match the English knowledge base.
ROMAN_URDU = {
    "bijli": "electricity power outage", "light": "electricity", "pani": "water supply",
    "kachra": "garbage waste", "kooda": "garbage waste", "safai": "sanitation cleaning",
    "nala": "drain drainage", "gutter": "sewage manhole", "sadak": "road", "sarak": "road",
    "chori": "theft stolen", "chor": "thief theft", "dakaiti": "robbery", "thana": "police station",
    "aag": "fire", "hadsa": "accident", "zakhmi": "injured", "shikayat": "complaint",
    "darkhwast": "application complaint", "arzi": "application", "bill": "bill billing",
    "ghante": "hours", "mohalla": "neighbourhood street", "gali": "street",
}


def expand_query(query):
    words = re.findall(r"[a-z]+", query.lower())
    extra = [ROMAN_URDU[w] for w in words if w in ROMAN_URDU]
    return f"{query} {' '.join(extra)}" if extra else query


@dataclass
class Doc:
    page_content: str
    metadata: dict = field(default_factory=dict)


@lru_cache(maxsize=1)
def _load_index():
    vectors = np.load(os.path.join(INDEX_DIR, "embeddings.npy"))
    with open(os.path.join(INDEX_DIR, "chunks.json"), encoding="utf-8") as f:
        chunks = json.load(f)
    tfs = [Counter(_tokens(c["text"])) for c in chunks]
    lengths = np.array([sum(tf.values()) for tf in tfs], dtype=np.float32)
    df = Counter(t for tf in tfs for t in tf)
    n = len(chunks)
    idf = {t: math.log(1 + (n - d + 0.5) / (d + 0.5)) for t, d in df.items()}
    return vectors, chunks, tfs, lengths, idf


def _bm25(query, tfs, lengths, idf):
    avg = float(lengths.mean()) or 1.0
    scores = np.zeros(len(tfs), dtype=np.float32)
    for t in set(_tokens(query)):
        if t not in idf:
            continue
        for i, tf in enumerate(tfs):
            f = tf.get(t, 0)
            if f:
                scores[i] += idf[t] * f * (BM25_K1 + 1) / (
                    f + BM25_K1 * (1 - BM25_B + BM25_B * lengths[i] / avg))
    return scores


def get_docs(query, k=TOP_K, intent=None):
    """Return (docs, confidence). Each doc carries its hybrid score in metadata."""
    vectors, chunks, tfs, lengths, idf = _load_index()
    if not chunks or not query.strip():
        return [], 0

    query = expand_query(query)
    dense = vectors @ embed([query])[0]
    sparse = _bm25(query, tfs, lengths, idf)
    if sparse.max() > 0:
        sparse = sparse / sparse.max()
    hybrid = DENSE_WEIGHT * dense + (1 - DENSE_WEIGHT) * sparse
    if intent and intent != "general":
        # Small boost for chunks from documents about the detected topic
        boost = np.array([TOPIC_BOOST if intent in SOURCE_TOPICS.get(c["source"], ()) else 0.0
                          for c in chunks], dtype=np.float32)
        hybrid = hybrid + boost

    top = np.argsort(-hybrid)[:k]
    docs = [Doc(chunks[i]["text"], {"source": chunks[i]["source"], "score": float(hybrid[i])})
            for i in top]

    # Confidence reflects semantic match quality of the best chunk
    best = float(dense[top].max())
    confidence = round((best - SIM_FLOOR) / (SIM_CEIL - SIM_FLOOR) * 100)
    confidence = max(0, min(100, confidence))
    log.info("retrieval top_sim=%.3f confidence=%d", best, confidence)
    return docs, confidence
