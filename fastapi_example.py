"""
fastapi_example.py

Example wiring for a "check my fit" endpoint the client's dashboard calls
after they select an offer. Swap the placeholder data-access functions
(get_offer_or_404, get_client_cv_or_404, get_cached_match, save_match_result)
for your actual ORM calls -- SQLAlchemy, Tortoise, or Django ORM all fit
the same shape. If you're on Flask or Django instead of FastAPI, only this
routing layer changes; `score_client_for_offer` stays identical.

Suggested table (any ORM):

    class MatchResult(Model):
        client_id      FK
        offer_id       FK
        match_score    int
        verdict        text
        matched_skills JSON
        missing_skills JSON
        experience_fit text
        recommendation text
        cv_version     int      # bump this whenever the client re-uploads a CV
        computed_at    datetime
        unique_together = (client_id, offer_id)

Caching logic: only call the model again if the cached row is missing,
older than CACHE_TTL, or the client's CV has been updated since
(cv_version mismatch) or the offer text changed (offer_version mismatch,
if you version offers too). Otherwise serve the cached row -- this is the
part that keeps your API costs and latency down, since most clients will
revisit the same offer more than once.
"""

from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException

from matching_service import (
    score_client_for_offer,
    UnsupportedCVFormat,
    MatchAgentError,
)

router = APIRouter()

CACHE_TTL = timedelta(days=7)


@router.post("/api/offers/{offer_id}/match")
def check_fit(offer_id: int, current_client=Depends(get_current_client)):
    offer = get_offer_or_404(offer_id)
    cv = get_client_cv_or_404(current_client.id)  # must expose .file_bytes, .filename, .version

    cached = get_cached_match(current_client.id, offer_id)
    if (
        cached
        and cached.computed_at > datetime.utcnow() - CACHE_TTL
        and cached.cv_version == cv.version
    ):
        return cached.to_dict()

    try:
        result = score_client_for_offer(
            cv_file_bytes=cv.file_bytes,
            cv_filename=cv.filename,
            job_description=offer.description,
        )
    except UnsupportedCVFormat as e:
        raise HTTPException(status_code=422, detail=str(e))
    except MatchAgentError:
        raise HTTPException(
            status_code=502, detail="Could not complete the fit analysis. Try again shortly."
        )

    save_match_result(current_client.id, offer_id, result, cv_version=cv.version)
    return result.to_dict()


# --- Placeholders: replace with your real data-access layer ---

def get_current_client(...):
    """Pull the authenticated client from your existing auth/session dependency."""
    raise NotImplementedError


def get_offer_or_404(offer_id: int):
    raise NotImplementedError


def get_client_cv_or_404(client_id: int):
    raise NotImplementedError


def get_cached_match(client_id: int, offer_id: int):
    raise NotImplementedError


def save_match_result(client_id: int, offer_id: int, result, cv_version: int):
    raise NotImplementedError
