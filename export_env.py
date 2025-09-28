import os
from config.settings import settings

def export_env_variables():
    """Export all environment variables defined in the settings."""
    env_vars = {
        "GOOGLE_API_KEY": settings.google_api_key,
        "QDRANT_URL": settings.qdrant_url,
        "QDRANT_API_KEY": settings.qdrant_api_key,
        "QDRANT_COLLECTION_NAME": settings.qdrant_collection_name,
        "EMBEDDING_SIZE": settings.embedding_size,
        "EMBEDDING_MODEL": settings.embedding_model,
        "LLM_MODEL": settings.llm_model,
        "TOP_K_RETRIEVAL": settings.top_k_retrieval,
        "RERANK_ENABLED": settings.rerank_enabled,
        "RERANK_TOP_K": settings.rerank_top_k,
        "APP_NAME": settings.app_name,
        "DEBUG": settings.debug,
        "LOG_LEVEL": settings.log_level,
        "MAX_CRAWL_DEPTH": settings.max_crawl_depth,
        "REQUEST_DELAY": settings.request_delay,
        "USER_AGENT": settings.user_agent,
    }

    for key, value in env_vars.items():
        if value is not None:
            os.environ[key] = str(value)
            print(f"Exported {key}={value}")

if __name__ == "__main__":
    export_env_variables()
