import os
from openai import AsyncOpenAI
from modules import AIJobFeedback

# Initialize the async client
client = AsyncOpenAI(api_key=os.getenv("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"))

SYSTEM_PROMPT = """
You are an expert technical career advisor. Evaluate the candidate against the job offer.
Be strict: if they lack core requirements, lower the match percentage.
Always output your evaluation strictly matching the provided JSON schema.
"""

async def evaluate_candidate_match(candidate_text: str, job_text: str) -> AIJobFeedback:
    """Sends the profile and job to the LLM and returns structured JSON."""
    
    prompt = f"CANDIDATE:\n{candidate_text}\n\nJOB OFFER:\n{job_text}"

    # We use `.parse()` to force the LLM to output the exact Pydantic model
    response = await client.beta.chat.completions.parse(
        model="gpt-4o-mini",
        messages=[
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": prompt}
        ],
        response_format=AIJobFeedback,
    )
    
    # Returns the strongly-typed Python object containing the AI's answer
    return response.choices[0].message.parsed