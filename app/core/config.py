# app/core/config.py
import os
from typing import Optional, List
from pydantic_settings import BaseSettings
from pydantic import Field
from dotenv import load_dotenv
from pathlib import Path

# Force load .env from the correct path
env_path = Path(__file__).parent.parent / ".env"
load_dotenv(env_path, override=True)

# Also try current directory
load_dotenv(override=True)

# Debug: Print the key (remove after testing)
print(f"🔑 API Key loaded: {bool(os.getenv('OPENAI_API_KEY'))}")

class Settings(BaseSettings):
    # ... rest of your code stays the same
    """Application configuration settings."""
    
    # API Keys
    OPENAI_API_KEY: Optional[str] = None
    GOOGLE_API_KEY: Optional[str] = None
    ANTHROPIC_API_KEY: Optional[str] = None
    
    # Model Configuration
    LLM_PROVIDER: str = "openai"
    LLM_MODEL: str = "gpt-4o-mini"
    EMBEDDING_MODEL: str = "all-MiniLM-L6-v2"
    EMBEDDING_DIMENSION: int = 384
    
    # Vector Database
    VECTOR_DB_TYPE: str = "faiss"
    VECTOR_DB_PATH: str = "./data/vector_store"
    
    # Chunking Configuration
    CHUNK_SIZE: int = 500
    CHUNK_OVERLAP: int = 50
    
    # Retrieval Configuration
    TOP_K: int = 4
    SCORE_THRESHOLD: float = 0.7
    
    # Application Configuration
    MAX_FILE_SIZE: int = 10 * 1024 * 1024
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".docx", ".txt", ".csv", ".md", ".pptx", ".xlsx"]
    RATE_LIMIT: int = 100
    LOG_LEVEL: str = "INFO"
    
    class Config:
        env_file = ".env"
        env_prefix = ""
        extra = "ignore"  # Allow extra fields

settings = Settings()

# For debugging
if __name__ == "__main__":
    print(f"LLM Provider: {settings.LLM_PROVIDER}")
    print(f"LLM Model: {settings.LLM_MODEL}")
    print(f"Embedding Model: {settings.EMBEDDING_MODEL}")