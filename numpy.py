import numpy as np


def add(a,b):
    return a + b

c = np.array([1,2,5])
d = np.array([12,34,45])

print(add(c,d))



classDiagram
    %% Core Account Inheritance
    class Account {
        +int id
        +String email
        +String password
        +Date createdAt
        +login()
        +logout()
    }

    class Admin {
        +manageUsers()
        +createHRAccount()
        +sendConfirmationEmail()
        +viewPlatformStats()
    }

    class HR {
        +String companyName
        +postOffer()
        +manageOffers()
        +reviewApplications()
        +acceptRejectCandidate()
        +initiateChat()
    }

    class Student {
        +String fullName
        +String cvFilePath
        +String profileDetails
        +JSONField embedding
        +createAccount()
        +editProfile()
        +uploadCV()
        +getJobRecommendations()
        +askRAGChatbot(String query)
    }

    class Message {
        +int id
        +String content
        +Date sentAt
    }

    %% Job Board Entities
    class Offer {
        +int id
        +String title
        +String description
        +String requirements
        +Date createdAt
        +boolean isActive
        +JSONField embedding
    }

    class Skill {
        +int id
        +String name
        +boolean extractedByAI
    }

    class Application {
        +int id
        +String status "Pending, Accepted, Rejected"
        +Date appliedAt
        +Float matchScore
    }

    %% Community / RAG Entities
    class Post {
        +int id
        +String content
        +boolean isAnonymous
        +Date createdAt
        +JSONField embedding
    }

    class Comment {
        +int id
        +String content
        +Date createdAt
    }

    %% AI Pipeline Infrastructure Components (Non-DB Services)
    class CeleryAIWorker {
        <<Background Service>>
        +parse_and_embed_cv(studentId)
        +embed_text_data(modelId, text)
        -run_spacy_extraction()
        -run_sentence_transformers()
    }

    class AIEngine {
        <<Python Math & LLM>>
        +calculateCosineSimilarity(vecA, vecB)
        +generateRAGResponse(context, prompt)
    }

    %% Core Inheritance Links
    Account <|-- HR
    Account <|-- Student
    Account <|-- Admin

    %% Database Entity Relations
    HR "1" -- "0..*" Offer : publishes
    Offer "1" -- "0..*" Application : receives
    Student "1" -- "0..*" Application : applies
    Student "1" -- "0..*" Skill : has (AI Extracted)
    Student "1" -- "0..*" Post : creates
    Student "1" -- "0..*" Comment : writes
    Post "1" -- "0..*" Comment : has
    Account "1" -- "0..*" Message : sends/receives

    %% AI Data Flow Relations
    CeleryAIWorker ..> Student : Reads CV / Writes Vector
    CeleryAIWorker ..> Skill : Populates auto-extracted tags
    CeleryAIWorker ..> Offer : Embeds Requirements
    CeleryAIWorker ..> Post : Embeds Context
    
    AIEngine ..> Student : Reads Student Vector
    AIEngine ..> Offer : Calculates Match Score
    AIEngine ..> Post : Retrieves contextual posts for RAG