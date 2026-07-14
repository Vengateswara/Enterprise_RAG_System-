# app/services/embedding_service.py - OPENAI VERSION (NO PYTORCH)
import openai
import numpy as np
from typing import List
from app.core.config import settings
from app.core.logging import logger

class EmbeddingService:
    """
    Embedding service using OpenAI API.
    NO PYTORCH REQUIRED - Works on any Windows machine!
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = "text-embedding-ada-002"
        self.dimension = 1536
        self.client = None
        self.use_openai = False
        
        logger.info(f"Initializing embedding service with OpenAI")
        
        try:
            if settings.OPENAI_API_KEY:
                self.client = openai.OpenAI(api_key=settings.OPENAI_API_KEY)
                self.use_openai = True
                logger.info(f"✅ OpenAI embeddings ready (dimension: 1536)")
                return
        except Exception as e:
            logger.warning(f"⚠️ OpenAI embeddings failed: {e}")
        
        logger.info("⚠️ Using random embeddings (search won't work properly)")
        self.dimension = 384
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts."""
        if not texts:
            return np.array([])
        
        if self.use_openai:
            try:
                response = self.client.embeddings.create(
                    model="text-embedding-ada-002",
                    input=texts
                )
                embeddings = [item.embedding for item in response.data]
                return np.array(embeddings)
            except Exception as e:
                logger.error(f"OpenAI embedding failed: {e}")
        
        # Fallback: random embeddings
        return np.random.randn(len(texts), self.dimension)
    
    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for a single query."""
        return self.embed_texts([query])[0]
    
    def get_embedding_dimension(self) -> int:
        return self.dimension