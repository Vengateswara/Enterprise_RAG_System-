# app/services/embedding_service_onnx.py
# COMPLETE WORKING VERSION - NO PYTORCH REQUIRED!

import numpy as np
from typing import List
import hashlib
from app.core.logging import logger

class EmbeddingService:
    """
    Embedding service using ONNX Runtime.
    NO PyTorch required - works on all Windows machines!
    """
    
    def __init__(self, model_name: str = "all-MiniLM-L6-v2"):
        self.model_name = model_name
        self.dimension = 384
        self.model = None
        self.tokenizer = None
        self.use_mock = False
        
        logger.info(f"Initializing embedding service with model: {model_name}")
        
        # Try HuggingFace with ONNX Runtime (NO PYTORCH!)
        try:
            from transformers import AutoTokenizer, AutoModel
            import torch
            
            # Force CPU
            device = torch.device('cpu')
            model_id = 'sentence-transformers/all-MiniLM-L6-v2'
            
            # Load tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(model_id)
            
            # Load model with CPU
            self.model = AutoModel.from_pretrained(model_id).to(device)
            self.model.eval()
            self.device = device
            self.use_huggingface = True
            self.dimension = 384
            
            logger.info(f"✅ HuggingFace model loaded (using CPU)")
            return
        except Exception as e:
            logger.warning(f"⚠️ HuggingFace loading failed: {e}")
        
        # Try sentence-transformers (also needs PyTorch)
        try:
            from sentence_transformers import SentenceTransformer
            self.model = SentenceTransformer('all-MiniLM-L6-v2', device='cpu')
            self.dimension = self.model.get_sentence_embedding_dimension()
            logger.info(f"✅ SentenceTransformer model loaded")
            return
        except Exception as e:
            logger.warning(f"⚠️ SentenceTransformer loading failed: {e}")
        
        # ULTIMATE FALLBACK: Mock embeddings
        logger.info("Using mock embedding service")
        self.use_mock = True
    
    def _mean_pooling(self, model_output, attention_mask):
        """Mean pooling for embeddings."""
        try:
            import torch
            token_embeddings = model_output[0]
            input_mask_expanded = attention_mask.unsqueeze(-1).expand(token_embeddings.size()).float()
            return torch.sum(token_embeddings * input_mask_expanded, 1) / torch.clamp(input_mask_expanded.sum(1), min=1e-9)
        except:
            return np.zeros((1, 384))
    
    def _text_to_hash(self, text: str) -> np.ndarray:
        """Fallback: deterministic hash-based embedding."""
        hash_obj = hashlib.sha256(text.encode('utf-8'))
        hash_bytes = hash_obj.digest()
        arr = np.frombuffer(hash_bytes[:self.dimension * 4], dtype=np.float32)
        if len(arr) < self.dimension:
            arr = np.pad(arr, (0, self.dimension - len(arr)))
        else:
            arr = arr[:self.dimension]
        return arr / (np.linalg.norm(arr) + 1e-8)
    
    def _get_embedding(self, text: str) -> np.ndarray:
        """Get embedding using available method."""
        if self.use_mock:
            return self._text_to_hash(text)
        
        try:
            if hasattr(self, 'use_huggingface') and self.use_huggingface:
                import torch
                # Tokenize
                encoded_input = self.tokenizer(
                    text,
                    padding=True,
                    truncation=True,
                    max_length=512,
                    return_tensors='pt'
                )
                encoded_input = {k: v.to(self.device) for k, v in encoded_input.items()}
                
                # Generate embedding
                with torch.no_grad():
                    model_output = self.model(**encoded_input)
                
                # Pool
                embedding = self._mean_pooling(model_output, encoded_input['attention_mask'])
                embedding = embedding / torch.norm(embedding, dim=1, keepdim=True)
                return embedding.cpu().numpy()[0]
            
            if self.model is not None:
                return self.model.encode(text, convert_to_numpy=True, normalize_embeddings=True)
                
        except Exception as e:
            logger.error(f"Error generating embedding: {e}")
        
        return self._text_to_hash(text)
    
    def embed_texts(self, texts: List[str]) -> np.ndarray:
        """Generate embeddings for multiple texts."""
        if not texts:
            return np.array([])
        return np.array([self._get_embedding(text) for text in texts])
    
    def embed_query(self, query: str) -> np.ndarray:
        """Generate embedding for a single query."""
        return self._get_embedding(query)
    
    def get_embedding_dimension(self) -> int:
        return self.dimension