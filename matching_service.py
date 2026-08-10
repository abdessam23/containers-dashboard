"""
matching_service.py

Framework-agnostic core logic for scoring a client's CV against a job offer.
Import `score_client_for_offer` into a Django view, a Flask route, or a
FastAPI endpoint -- it has no dependency on any of them.

Setup:
    pip install anthropic python-docx
    export ANTHROPIC_API_KEY=sk-ant-...
"""

import base64
import io
import json
import os
from dataclasses import dataclass, asdict
from typing import List

import anthropic
import docx  # python-docx, only used for .docx CVs

client = anthropic.Anthropic(api_key=os.environ["ANTHROPIC_API_KEY"])

MODEL = "claude-sonnet-5"

SYSTEM_PROMPT = (
    "You are a careful, evidence-based recruiting analyst. Compare a "
    "candidate's CV against a job posting. Respond with ONLY a raw JSON "
    "object, no markdown fences, no preamble, matching exactly this shape: "
    '{"matchScore": <integer 0-100>, "verdict": "<one short sentence '
    'verdict>", "matchedSkills": ["..."], "missingSkills": ["..."], '
    '"experienceFit": "<1-2 sentence assessment of experience level fit>", '
    '"recommendation": "<1-2 sentence actionable recommendation for the '
    'candidate>"}. Base the score on real overlap between stated '
    "qualifications and stated requirements, not on generic optimism. "
    "List at most 8 items in each skills array."
)


class UnsupportedCVFormat(ValueError):
    pass


class MatchAgentError(RuntimeError):
    """Raised when the model call fails or returns something unparseable."""


@dataclass
class MatchResult:
    match_score: int
    verdict: str
    matched_skills: List[str]
    missing_skills: List[str]
    experience_fit: str
    recommendation: str

    def to_dict(self) -> dict:
        return asdict(self)


def _cv_as_content_block(file_bytes: bytes, filename: str) -> dict:
    """
    Turn a stored CV file into a content block Claude can read.
    PDFs are sent natively -- Claude reads them directly, no parsing needed.
    DOCX files are converted to plain text first, since the Messages API
    doesn't accept .docx as a document type.
    """
    lower = filename.lower()
    if lower.endswith(".pdf"):
        return {
            "type": "document",
            "source": {
                "type": "base64",
                "media_type": "application/pdf",
                "data": base64.b64encode(file_bytes).decode("utf-8"),
            },
        }
    elif lower.endswith(".docx"):
        return {"type": "text", "text": _extract_docx_text(file_bytes)}
    else:
        raise UnsupportedCVFormat(
            f"Unsupported CV file type: {filename}. Expected .pdf or .docx."
        )


def _extract_docx_text(file_bytes: bytes) -> str:
    document = docx.Document(io.BytesIO(file_bytes))
    return "\n".join(p.text for p in document.paragraphs if p.text.strip())


def score_client_for_offer(
    cv_file_bytes: bytes, cv_filename: str, job_description: str
) -> MatchResult:
    """
    Given raw CV file bytes (as stored/uploaded) and a job description,
    returns a structured MatchResult. Raises UnsupportedCVFormat or
    MatchAgentError on failure -- callers should catch these and decide
    how to surface them (e.g. a 422 in the API layer).
    """
    cv_block = _cv_as_content_block(cv_file_bytes, cv_filename)

    try:
        message = client.messages.create(
            model=MODEL,
            max_tokens=1000,
            system=SYSTEM_PROMPT,
            messages=[
                {
                    "role": "user",
                    "content": [
                        cv_block,
                        {"type": "text", "text": f"JOB POSTING:\n{job_description}"},
                    ],
                }
            ],
        )
    except anthropic.APIError as e:
        raise MatchAgentError(f"Anthropic API call failed: {e}") from e

    raw = "".join(block.text for block in message.content if block.type == "text")
    cleaned = raw.replace("```json", "").replace("```", "").strip()

    try:
        data = json.loads(cleaned)
    except json.JSONDecodeError as e:
        raise MatchAgentError(f"Model did not return valid JSON: {raw[:200]}") from e

    return MatchResult(
        match_score=data["matchScore"],
        verdict=data["verdict"],
        matched_skills=data.get("matchedSkills", []),
        missing_skills=data.get("missingSkills", []),
        experience_fit=data.get("experienceFit", ""),
        recommendation=data.get("recommendation", ""),
    )
