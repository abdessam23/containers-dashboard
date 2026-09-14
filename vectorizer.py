"""
vectorizer.py

Step 2 of the pipeline: turn a list of keywords into one embedding vector
using a local Sentence-Transformers model. Runs on your own machine --
no external API call, no per-request cost.

Setup:
    pip install sentence-transformers
"""

import numpy as np
from sentence_transformers import SentenceTransformer

_model = None

MODEL_NAME = "all-MiniLM-L6-v2"  # 384-dim, fast, solid default for short text


def _get_model():
    global _model
    if _model is None:
        _model = SentenceTransformer(MODEL_NAME)
    return _model


def embed_keywords(keywords: list[str]) -> np.ndarray:
    """
    Combines the keyword list into one short "profile" string and encodes
    it. Returns a normalized (unit-length) vector, so cosine similarity
    downstream reduces to a plain dot product.
    """
    if not keywords:
        # A zero vector matches nothing -- the right behavior for an
        # empty profile. Callers can check `np.any(vector)` if they need
        # to distinguish "no skills detected" from a real match attempt.
        return np.zeros(_get_model().get_sentence_embedding_dimension())

    profile_text = " ".join(keywords)
    return _get_model().encode(profile_text, normalize_embeddings=True)
