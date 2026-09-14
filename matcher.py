"""
matcher.py

Step 3 of the pipeline: compare a client vector against stored job vectors
and return the top matches.

`top_matches_numpy` below is pure Python/numpy -- simplest to start with,
fine up to a few thousand job vectors held in memory. Once you outgrow
that, the pgvector approach at the bottom of this file scales much
further since Postgres does the nearest-neighbor search itself instead of
you loading every vector into your app process on every request.
"""

import numpy as np


def top_matches_numpy(
    client_vector: np.ndarray,
    job_vectors: dict,
    top_n: int = 3,
    threshold: float = 0.80,
) -> list:
    """
    job_vectors: {job_id: vector}, vectors assumed already normalized
    (embed_keywords returns normalized vectors, so this dot product IS
    the cosine similarity, no extra division needed).

    Returns up to `top_n` (job_id, score) pairs with score >= threshold,
    best match first.
    """
    if not job_vectors or not np.any(client_vector):
        return []

    ids = list(job_vectors.keys())
    matrix = np.stack([job_vectors[i] for i in ids])  # shape (num_jobs, dim)

    scores = matrix @ client_vector

    ranked = sorted(zip(ids, scores), key=lambda pair: pair[1], reverse=True)
    return [(job_id, float(score)) for job_id, score in ranked if score >= threshold][:top_n]


# --- Scaling up: pgvector instead of in-memory numpy ---

# If you're on Postgres, install the pgvector extension and store each
# job's vector as a native `vector` column instead of JSON. Then the
# database does the ranking, and you never load all job vectors into
# your app:

#   CREATE EXTENSION IF NOT EXISTS vector;
#   ALTER TABLE job_offer ADD COLUMN embedding vector(384);
#   CREATE INDEX ON job_offer USING ivfflat (embedding vector_cosine_ops);

#   SELECT id, 1 - (embedding <=> %(client_vector)s) AS score
#   FROM job_offer
#   WHERE 1 - (embedding <=> %(client_vector)s) >= 0.80
#   ORDER BY embedding <=> %(client_vector)s
#   LIMIT 3;

# (`<=>` is pgvector's cosine distance operator; 1 - distance = similarity.)
# Django: use the `django-pgvector` or `pgvector.django.VectorField`
# package instead of a JSONField for the embedding column.
