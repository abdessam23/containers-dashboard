"""
pipeline.py

Ties the three steps together and marks where each one gets triggered.
None of this makes a network call -- spaCy and Sentence-Transformers both
run locally once their models are downloaded, so it's fast and free per
request (unlike the LLM-based version from earlier).
"""

from extractor import extract_keywords
from vectorizer import embed_keywords
from matcher import top_matches_numpy


def compute_profile_vector(raw_text: str):
    """
    Call this whenever a client updates their profile text.
    Returns (keywords, vector) -- store both. The keywords are worth
    keeping even though only the vector is used for matching, since
    they're useful to show the client "here's what we detected on your
    profile" for transparency/correction.
    """
    keywords = extract_keywords(raw_text)
    vector = embed_keywords(keywords)
    return keywords, vector


def compute_job_vector(raw_text: str):
    """Call this whenever a job offer is created or edited."""
    keywords = extract_keywords(raw_text)
    vector = embed_keywords(keywords)
    return keywords, vector


def get_top_matches_for_client(client_vector, all_job_vectors, top_n=3, threshold=0.80):
    """
    Call this when the dashboard needs the client's top job matches.
    `all_job_vectors` is {job_id: vector} pulled from your DB -- swap for
    a pgvector query (see matcher.py) once that table gets large.
    """
    return top_matches_numpy(client_vector, all_job_vectors, top_n=top_n, threshold=threshold)
