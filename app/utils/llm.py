import os
from langchain_google_genai import ChatGoogleGenerativeAI

# Ensure the GOOGLE_API_KEY is set
api_key = os.getenv("GOOGLE_API_KEY")
if not api_key:
    raise ValueError("GOOGLE_API_KEY environment variable not set")

# Initialize the LLM instance
llm = ChatGoogleGenerativeAI(
    model=os.getenv("LLM_MODEL", "gemini-pro"), 
    google_api_key=api_key, 
    temperature=0.3
)

