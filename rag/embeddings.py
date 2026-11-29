"""Lightweight embeddings via Model2Vec (static embeddings, no torch).

The model is bundled in models/ so serverless cold starts don't hit the network.
"""
from functools import lru_cache

import numpy as np
from model2vec import StaticModel

from config import EMBED_MODEL_PATH


@lru_cache(maxsize=1)
def get_model() -> StaticModel:
    return StaticModel.from_pretrained(EMBED_MODEL_PATH)


def embed(texts):
    """Return L2-normalised embeddings, shape (n, dim), float32."""
    vecs = np.asarray(get_model().encode(list(texts)), dtype=np.float32)
    norms = np.linalg.norm(vecs, axis=1, keepdims=True)
    norms[norms == 0] = 1.0
    return vecs / norms
