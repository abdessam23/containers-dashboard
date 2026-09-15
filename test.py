# import spacy

# # 1. Load the lightweight English model
# nlp = spacy.load("en_core_web_sm")

# # 2. (Optional but Recommended) Add an Entity Ruler for specific tech jargon
# # This forces the model to recognize niche terms that standard English misses.
# ruler = nlp.add_pipe("entity_ruler", before="ner")
# tech_patterns = [
#     {"label": "TECH_SKILL", "pattern": "C++"},
#     {"label": "TECH_SKILL", "pattern": "Docker"},
#     {"label": "TECH_SKILL", "pattern": "CentOS"},
#     {"label": "TECH_SKILL", "pattern": "CCNA"},
#     {"label": "TECH_SKILL", "pattern": "DevSecOps"},
#     {"label": "TECH_SKILL", "pattern": "Java"}
# ]
# ruler.add_patterns(tech_patterns)

# def extract_keywords(resume_text):
#     """
#     Parses a raw resume and extracts high-value technical keywords.
#     """
#     # Process the text through the NLP pipeline
#     doc = nlp(resume_text)
  
#     extracted_keywords = set() # Use a set to prevent duplicates
    
#     for token in doc:
#         # Check 1: Is it a custom tech skill we defined above?
#         if token.ent_type_ == "TECH_SKILL":
#             extracted_keywords.add(token.text)
#             continue
            
#         # Check 2: Filter out stop words, punctuation, and numbers
#         if token.is_stop or token.is_punct or token.like_num or token.is_space:
#             continue
            
#         # Check 3: Part-of-Speech Tagging
#         # PROPN = Proper Noun (e.g., "Python", "Linux")
#         # NOUN = Standard Noun (e.g., "server", "network", "socket")
#         if token.pos_ in ["PROPN", "NOUN"]:
#             # Convert to lowercase to ensure 'Server' and 'server' match later
#             extracted_keywords.add(token.text.lower())
            
#     return list(extracted_keywords)

# # --- Test the Pipeline ---
# raw_resume = """
# I am a systems engineering student currently studying in a common core curriculum. 
# I hold a CCNA certification and have experience with C++ network programming, Java
# managing CentOS servers, and deploying Docker containers. I am passionate about DevSecOps.
# """

# keywords = extract_keywords(raw_resume)
# print("Raw Resume Length:", len(raw_resume.split()), "words")
# print("Extracted Keywords:", keywords)