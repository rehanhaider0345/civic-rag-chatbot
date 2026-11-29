"""Build the vector index from data/documents/*.txt.

Run:  python -m rag.ingest
Writes data/index/embeddings.npy and data/index/chunks.json.
"""
import glob
import json
import os
import re
import sys

sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import numpy as np

from config import DOCUMENTS_DIR, INDEX_DIR
from rag.embeddings import embed

CHUNK_SIZE = 300
CHUNK_OVERLAP = 80
SEPARATORS = ["\n\n", "\n", ". ", " "]


def _split(text, seps):
    """Recursive character splitter (same idea as LangChain's)."""
    if len(text) <= CHUNK_SIZE:
        return [text]
    if not seps:
        return [text[i:i + CHUNK_SIZE] for i in range(0, len(text), CHUNK_SIZE - CHUNK_OVERLAP)]
    sep, rest = seps[0], seps[1:]
    parts = text.split(sep)
    chunks, current = [], ""
    for part in parts:
        piece = part if not current else current + sep + part
        if len(piece) <= CHUNK_SIZE:
            current = piece
            continue
        if current:
            chunks.append(current)
            tail = current[-CHUNK_OVERLAP:]
            current = tail + sep + part if len(tail + sep + part) <= CHUNK_SIZE else ""
        if not current:
            if len(part) > CHUNK_SIZE:
                chunks.extend(_split(part, rest))
            else:
                current = part
    if current:
        chunks.append(current)
    return chunks


def build_index():
    chunks = []
    for path in sorted(glob.glob(os.path.join(DOCUMENTS_DIR, "*.txt"))):
        with open(path, encoding="utf-8") as f:
            text = f.read()
        source = os.path.basename(path)
        for c in _split(text, SEPARATORS):
            c = re.sub(r"[ \t]+", " ", c).strip()
            if len(c) > 20:
                chunks.append({"text": c, "source": source})
        print(f" - {source}")

    vectors = embed([c["text"] for c in chunks])
    os.makedirs(INDEX_DIR, exist_ok=True)
    np.save(os.path.join(INDEX_DIR, "embeddings.npy"), vectors)
    with open(os.path.join(INDEX_DIR, "chunks.json"), "w", encoding="utf-8") as f:
        json.dump(chunks, f, ensure_ascii=False, indent=1)
    print(f"Indexed {len(chunks)} chunks, dim={vectors.shape[1]}")


if __name__ == "__main__":
    build_index()
