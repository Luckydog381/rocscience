from pydantic_settings import BaseSettings
from typing import Optional
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()

class Settings(BaseSettings):
    # Google AI Configuration
    google_api_key: str
    
    # Qdrant Configuration
    qdrant_url: str = "http://localhost:6333"
    qdrant_api_key: Optional[str] = None
    qdrant_collection_name: str = "rocscience_docs"
    embedding_size: int = 768 
    
    # RAG Configuration
    embedding_model: str = "text-embedding-004"
    llm_model: str = "gemini-1.5-flash"
    top_k_retrieval: int = 5
    rerank_enabled: bool = True
    rerank_top_k: int = 3
    
    # Hybrid Search Configuration
    hybrid_search_enabled: bool = True
    hybrid_alpha: float = 0.5  # 0.0 = only sparse (BM25), 1.0 = only dense (cosine), 0.5 = balanced
    hybrid_fusion_method: str = "dbsf"  # Options: "rrf" (Reciprocal Rank Fusion), "dbsf" (Distribution Based Score Fusion)
    
    # Application Settings
    app_name: str = "Rocscience Geotechnical Chatbot"
    debug: bool = True
    log_level: str = "INFO"
    
    # Web Scraping Configuration
    max_crawl_depth: int = 30
    request_delay: float = 1.0
    user_agent: str = "RocscienceBot/1.0"
    use_crawl4ai: bool = True  # Set to False to use simple HTTP requests instead
    crawl4ai_retries: int = 3
    crawl4ai_timeout: int = 30
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"

settings = Settings()
