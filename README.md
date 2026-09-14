# Local matching pipeline (spaCy + Sentence-Transformers)

## Setup

```bash
pip install spacy sentence-transformers numpy
python -m spacy download en_core_web_sm
```

## Files

- `extractor.py` — text → clean technical keyword list
- `vectorizer.py` — keyword list → embedding vector (local model, no API call)
- `matcher.py` — client vector vs. stored job vectors → top N by cosine similarity
- `pipeline.py` — glue code, marks where each step is triggered

## Wiring it into Django (Flask/FastAPI: same idea, different hook point)

Store both the detected keywords and the vector alongside each profile and
each job offer, and recompute only when the underlying text changes:

```python
# models.py
from django.db import models

class ClientProfile(models.Model):
    raw_bio_text = models.TextField()
    detected_skills = models.JSONField(default=list)
    profile_vector = models.JSONField(default=list)  # or pgvector's VectorField(384)

class JobOffer(models.Model):
    description = models.TextField()
    detected_skills = models.JSONField(default=list)
    job_vector = models.JSONField(default=list)
```

```python
# signals.py
from django.db.models.signals import post_save
from django.dispatch import receiver
from pipeline import compute_profile_vector, compute_job_vector
from .models import ClientProfile, JobOffer

@receiver(post_save, sender=ClientProfile)
def refresh_profile_vector(sender, instance, **kwargs):
    keywords, vector = compute_profile_vector(instance.raw_bio_text)
    # .update() instead of .save() to avoid re-triggering this signal
    ClientProfile.objects.filter(pk=instance.pk).update(
        detected_skills=keywords, profile_vector=vector.tolist()
    )

@receiver(post_save, sender=JobOffer)
def refresh_job_vector(sender, instance, **kwargs):
    keywords, vector = compute_job_vector(instance.description)
    JobOffer.objects.filter(pk=instance.pk).update(
        detected_skills=keywords, job_vector=vector.tolist()
    )
```

Then on dashboard load:

```python
import numpy as np
from pipeline import get_top_matches_for_client

client_vector = np.array(client.profile_vector)
job_vectors = {
    job.id: np.array(job.job_vector)
    for job in JobOffer.objects.exclude(job_vector=[])
}
top = get_top_matches_for_client(client_vector, job_vectors, top_n=3, threshold=0.80)
# -> [(job_id, score), ...] sorted best-first
```

## A note on combining this with the earlier LLM-based service

This pipeline is built for speed and volume: it can instantly rank a
client against hundreds of jobs with no per-request cost, which is exactly
what a "top 3 matches" dashboard widget needs. What it can't do is explain
*why* — it gives you a percentage, not a written recommendation of what
skills to add or how the candidate's experience level fits.

The `matching_service.py` from the LLM-based version earlier is good at
exactly that, but too slow/costly to run against every job for every
client. A natural combination:

1. Use this pipeline to instantly filter down to the client's top 3
   matches (cheap, runs on every dashboard load).
2. Only when the client clicks into one of those 3 offers, call the
   Claude-based `score_client_for_offer` for the detailed percentage +
   written feedback (expensive-ish, but now only called on demand for one
   job at a time instead of the whole catalog).

Happy to wire that combined flow up if it's useful — just say the word.
