from sentence_transformers import SentenceTransformer, util

# 1. Load the Model (Runs once on server startup)
# 'all-MiniLM-L6-v2' is the industry standard for fast, local, CPU-friendly embeddings.
print("Loading vector model into memory...")
model = SentenceTransformer('all-MiniLM-L6-v2')
print("Model loaded.")

def calculate_match_percentage(candidate_keywords, job_description_text):
    """
    Converts text to vectors and calculates the Cosine Similarity percentage.
    """
    # 2. Prepare the Data
    # The model expects a single string of text, not a Python list. 
    # We join your extracted keywords into one space-separated string.
    candidate_text = " ".join(candidate_keywords)
    
    # 3. Generate the Vectors (The Math)
    # This turns the strings into 384-dimensional arrays of floats.
    candidate_vector = model.encode(candidate_text)
    job_vector = model.encode(job_description_text)
    
    # 4. Calculate Cosine Similarity
    # util.cos_sim calculates the angle between the two vectors.
    # It returns a PyTorch tensor, so we use .item() to extract the raw float.
    similarity_float = util.cos_sim(candidate_vector, job_vector).item()
    
    # 5. Format for the Frontend
    # Convert a score like 0.8234 to 82%
    match_percentage = round(similarity_float * 100)
    
    # Cosine similarity can technically go down to -100, so we clamp it at 0 for UI purposes.
    return max(0, match_percentage)

# --- Test the Pipeline ---

# The output from your spaCy script in the previous step
extracted_profile_keywords = ['centos', 'devsecops', 'network', 'c++', 'servers', 'ccna', 'docker']

# A mock job offer from your database
job_offer_1 = "Looking for a systems engineer with strong C++ skills, networking knowledge, and experience in containerization using Docker."
job_offer_2 = "Frontend React developer needed. Must be fluent in JavaScript, CSS, and UI design principles."

# Run the calculations
score_1 = calculate_match_percentage(extracted_profile_keywords, job_offer_1)
score_2 = calculate_match_percentage(extracted_profile_keywords, job_offer_2)

print(f"Match with Systems Engineer Job: {score_1}%")
print(f"Match with Frontend Developer Job: {score_2}%")