from fastapi import FastAPI, HTTPException
from modules import AIJobFeedback
from ai_agent import evaluate_candidate_match
from database import fetch_user_profile, fetch_job_offer # Your DB bridge functions

app = FastAPI(title="AI Job Matcher Microservice")

@app.get("/api/evaluate", response_model=AIJobFeedback)
async def get_offer_evaluation(user_id: int, offer_id: int):
    # 1. Bridge to your Database: Fetch real data safely
    user_profile = await fetch_user_profile(user_id)
    job_offer = await fetch_job_offer(offer_id)
    
    if not user_profile or not job_offer:
        raise HTTPException(status_code=404, detail="User or Job not found in database.")

    # 2. Convert database rows to readable text context for the AI
    candidate_context = f"Skills: {user_profile['skills']}, Exp: {user_profile['experience']}"
    job_context = f"Reqs: {job_offer['requirements']}, Role: {job_offer['description']}"

    # 3. Call the AI Agent (Asynchronous so it doesn't block the server)
    try:
        evaluation = await evaluate_candidate_match(candidate_context, job_context)
        return evaluation
    except Exception as e:
        # Failsafe if the AI API goes down
        raise HTTPException(status_code=500, detail="AI processing failed.")
