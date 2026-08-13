from pydantic import BaseModel, Field
from typing import List, Literal

class AIJobFeedback(BaseModel):
    match_percentage: int = Field(
        description="Compatibility score from 0 to 100 based on skill overlap."
    )
    recommendation_status: Literal["STRONG_MATCH", "NEEDS_WORK", "NOT_RECOMMENDED"]
    strengths: List[str] = Field(
        description="A list of 2-3 technical skills the candidate has that match the job."
    )
    missing_skills: List[str] = Field(
        description="A list of critical skills the job requires but the candidate lacks."
    )
    actionable_advice: str = Field(
        description="One sentence of advice on how to position their application."
    )