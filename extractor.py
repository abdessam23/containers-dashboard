"""
extractor.py

Step 1 of the pipeline: turn raw profile/job text into a clean list of
technical keywords using spaCy.

Setup:
    pip install spacy
    python -m spacy download en_core_web_sm
"""

import spacy

_nlp = None


def _get_nlp():
    global _nlp
    if _nlp is None:
        _nlp = spacy.load("en_core_web_sm")
    return _nlp


# Starter technical vocabulary. This is the piece that actually separates
# "CentOS" and "Python" from "student" and "experience" -- POS tagging
# alone can't tell a technology from any other noun, it can only tell you
# something IS a noun. Expand this list for your domain, or swap it for a
# real skills taxonomy (ESCO, LinkedIn Skills, O*NET) once you outgrow a
# hand-written set.
TECH_VOCABULARY = {
    "python", "java", "javascript", "typescript", "c++", "c#", "go", "rust",
    "php", "ruby", "swift", "kotlin", "sql", "html", "css", "bash", "shell",
    "django", "flask", "fastapi", "react", "vue", "angular", "node.js",
    "express", "spring", "laravel", ".net",
    "docker", "kubernetes", "terraform", "ansible", "jenkins", "git",
    "linux", "centos", "ubuntu", "debian", "windows server", "unix",
    "aws", "azure", "gcp", "cloud",
    "postgresql", "mysql", "mongodb", "redis", "elasticsearch", "sqlite",
    "pandas", "numpy", "scikit-learn", "tensorflow", "pytorch", "spacy",
    "servers", "server", "networking", "devops", "ci/cd", "api", "apis",
    "microservices", "rest", "graphql",
}


def extract_keywords(text: str) -> list[str]:
    """
    Returns a deduplicated list of technical keywords found in `text`,
    preserving their original casing and order of first appearance.
    """
    doc = _get_nlp()(text)

    candidates = []
    seen = set()

    # Noun chunks catch multi-word terms ("windows server"); individual
    # NOUN/PROPN tokens catch single-word ones spaCy doesn't chunk.
    spans = list(doc.noun_chunks) + [
        token for token in doc if token.pos_ in ("NOUN", "PROPN")
    ]

    for span in spans:
        raw = span.text.strip()
        for article in ("a ", "an ", "the "):
            if raw.lower().startswith(article):
                raw = raw[len(article):]

        key = raw.lower()
        if key in TECH_VOCABULARY and key not in seen:
            seen.add(key)
            candidates.append(raw)

    return candidates


if __name__ == "__main__":
    sample = (
        "I am an enthusiastic student looking for an internship. I have "
        "experience managing CentOS servers and writing Python scripts."
    )
    print(extract_keywords(sample))
    # -> ['CentOS', 'servers', 'Python']
