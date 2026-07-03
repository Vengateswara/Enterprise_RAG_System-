# app/services/embedding_service.py
from typing import List, Optional
import numpy as np
import hashlib
import time

from app.core.config import settings
from app.core.logging import logger

class EmbeddingService:
    """
    Service for generating embeddings.
    Uses sentence-transformers if available, otherwise uses mock embeddings.
    """
    
    def __init__(
        self,
        model_name: str = settings.EMBEDDING_MODEL,
        device: Optional[str] = None
    ):
        self.model_name = model_name
        self.dimension = settings.EMBEDDING_DIMENSION
        self.model = None
        self.use_mock = False
        
        logger.info(f"Initializing embedding service with model: {model_name}")
        
        # Try to load real model
        try:
            from sentence_transformers import SentenceTransformer
            import torch
            
            device = device or ("cuda" if torch.cuda.is_available() else "cpu")
            self.model = SentenceTransformer(model_name, device=device)
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"✅ Model loaded successfully. Dimension: {self.dimension}")
        except Exception as e:
            logger.warning(f"⚠️ Could not load sentence-transformers: {e}")
            logger.info("Using mock embedding service")
            self.use_mock = True
    
    def _text_to_hash(self, text: str) -> np.ndarray:
        """Generate deterministic embedding from text hash."""
        hash_obj = hashlib.sha256(text.encode('utf-8'))
        hash_bytes = hash_obj.digest()
        
        # Convert to numpy array
        arr = np.frombuffer(hash_bytes[:self.dimension * 4], dtype=np.float32)
        if len(arr) < self.dimension:
            arr = np.pad(arr, (0, self.dimension - len(arr)))
        else:
            arr = arr[:self.dimension]
        
        # Normalize
        norm = np.linalg.norm(arr) + 1e-8
        arr = arr / norm
        return arr
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts."""
        if not texts:
            return np.array([])
        
        if self.use_mock or self.model is None:
            # Use mock embeddings
            embeddings = np.array([self._text_to_hash(text) for text in texts])
            return embeddings
        
        try:
            # Use real model
            embeddings = self.model.encode(
                texts,
                convert_to_numpy=True,
                show_progress_bar=False,
                normalize_embeddings=True
            )
            return embeddings
        except Exception as e:
            logger.error(f"Error generating embeddings: {e}")
            # Fallback to mock
            return np.array([self._text_to_hash(text) for text in texts])
    
    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for a single query."""
        return self.embed_texts([query])[0]
    
    def get_embedding_dimension(self) -> int:
        """Get the dimension of the embedding model."""
        return self.dimension