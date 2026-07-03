# app/services/vector_store_service.py
import numpy as np
from pathlib import Path
from typing import List, Tuple, Optional
from langchain_core.documents import Document

from app.core.config import settings
from app.core.logging import logger
from app.services.embedding_service import EmbeddingService

class VectorStoreService:
    """
    In-memory vector store with FAISS-like functionality.
    Uses FAISS if available, otherwise uses simple numpy.
    """
    
    def __init__(
        self,
        embedding_service: EmbeddingService,
        vector_db_path: str = settings.VECTOR_DB_PATH,
        index_type: str = "Flat"
    ):
        self.embedding_service = embedding_service
        self.vector_db_path = Path(vector_db_path)
        self.vector_db_path.mkdir(parents=True, exist_ok=True)
        self.index_type = index_type
        
        self.documents: List[Document] = []
        self.embeddings: List[np.ndarray] = []
        self.doc_ids: List[str] = []
        self.dimension = embedding_service.get_embedding_dimension()
        self.use_faiss = False
        
        # Try to use FAISS
        try:
            import faiss
            self.faiss = faiss
            self.use_faiss = True
            self.index = faiss.IndexFlatIP(self.dimension)
            logger.info(f"✅ FAISS index initialized (dimension: {self.dimension})")
        except Exception as e:
            logger.warning(f"⚠️ FAISS not available: {e}")
            logger.info("Using simple numpy vector store")
            self.use_faiss = False
        
        self._load_or_initialize()
    
    def _load_or_initialize(self):
        """Load existing vector store or initialize new one."""
        if self.use_faiss:
            try:
                index_path = self.vector_db_path / "index.faiss"
                docs_path = self.vector_db_path / "documents.pkl"
                
                if index_path.exists() and docs_path.exists():
                    import pickle
                    self.index = self.faiss.read_index(str(index_path))
                    with open(docs_path, 'rb') as f:
                        data = pickle.load(f)
                        self.documents = data.get('documents', [])
                        self.doc_ids = data.get('doc_ids', [])
                    logger.info(f"✅ Loaded vector store with {len(self.documents)} documents")
                    return
            except Exception as e:
                logger.error(f"Error loading vector store: {e}")
        
        logger.info("Initializing new vector store")
    
    def add_documents(
        self,
        documents: List[Document],
        doc_ids: Optional[List[str]] = None
    ) -> int:
        """Add documents to the vector store."""
        if not documents:
            return 0
        
        logger.info(f"Adding {len(documents)} documents to vector store")
        
        # Extract texts and generate embeddings
        texts = [doc.page_content for doc in documents]
        embeddings = self.embedding_service.embed_texts(texts)
        
        # Generate IDs if not provided
        if doc_ids is None:
            doc_ids = [f"doc_{i}" for i in range(len(documents))]
        
        # Add to index
        if self.use_faiss:
            self.index.add(embeddings)
        
        # Store documents
        self.documents.extend(documents)
        self.embeddings.extend(embeddings)
        self.doc_ids.extend(doc_ids)
        
        # Save to disk
        self._save()
        
        logger.info(f"✅ Added {len(documents)} documents to vector store")
        return len(documents)
    
    def similarity_search(
        self,
        query: str,
        k: int = settings.TOP_K,
        score_threshold: float = settings.SCORE_THRESHOLD
    ) -> List[Tuple[Document, float]]:
        """Search for similar documents."""
        if len(self.documents) == 0:
            logger.warning("No documents in vector store")
            return []
        
        logger.info(f"Searching for: {query[:50]}...")
        
        try:
            query_embedding = self.embedding_service.embed_query(query)
            
            if self.use_faiss:
                query_embedding = query_embedding.reshape(1, -1)
                k = min(k, len(self.documents))
                scores, indices = self.index.search(query_embedding, k)
                
                results = []
                for score, idx in zip(scores[0], indices[0]):
                    if idx == -1 or idx >= len(self.documents):
                        continue
                    if score < score_threshold:
                        continue
                    doc = self.documents[idx]
                    results.append((doc, float(score)))
                return results
            else:
                # Simple numpy similarity search
                query_norm = query_embedding / (np.linalg.norm(query_embedding) + 1e-8)
                scores = []
                for emb in self.embeddings:
                    emb_norm = emb / (np.linalg.norm(emb) + 1e-8)
                    score = np.dot(query_norm, emb_norm)
                    scores.append(float(score))
                
                # Get top k
                indices = np.argsort(scores)[::-1][:k]
                results = []
                for idx in indices:
                    if scores[idx] > score_threshold:
                        results.append((self.documents[idx], scores[idx]))
                return results
            
        except Exception as e:
            logger.error(f"Error in similarity search: {e}")
            return []
    
    def delete_document(self, doc_id: str) -> bool:
        """Delete a document from the vector store."""
        try:
            # Find documents to keep
            docs_to_keep = []
            embeddings_to_keep = []
            ids_to_keep = []
            
            for i, doc in enumerate(self.documents):
                if self.doc_ids[i] != doc_id:
                    docs_to_keep.append(doc)
                    embeddings_to_keep.append(self.embeddings[i])
                    ids_to_keep.append(self.doc_ids[i])
            
            if len(docs_to_keep) == len(self.documents):
                logger.warning(f"Document {doc_id} not found")
                return False
            
            # Update stored data
            self.documents = docs_to_keep
            self.embeddings = embeddings_to_keep
            self.doc_ids = ids_to_keep
            
            # Rebuild FAISS index
            if self.use_faiss:
                self.index = self.faiss.IndexFlatIP(self.dimension)
                if self.embeddings:
                    embeddings_array = np.array(self.embeddings)
                    self.index.add(embeddings_array)
            
            self._save()
            logger.info(f"✅ Deleted document {doc_id}")
            return True
            
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            return False
    
    def _save(self):
        """Save vector store to disk."""
        try:
            import pickle
            
            if self.use_faiss:
                index_path = self.vector_db_path / "index.faiss"
                self.faiss.write_index(self.index, str(index_path))
            
            docs_path = self.vector_db_path / "documents.pkl"
            with open(docs_path, 'wb') as f:
                pickle.dump({
                    'documents': self.documents,
                    'doc_ids': self.doc_ids
                }, f)
            
            logger.info("✅ Vector store saved to disk")
        except Exception as e:
            logger.error(f"Error saving vector store: {e}")
    
    def get_document_count(self) -> int:
        """Get the total number of documents in the vector store."""
        return len(self.documents)
    
    def clear(self):
        """Clear all documents from the vector store."""
        logger.info("Clearing vector store")
        self.documents = []
        self.embeddings = []
        self.doc_ids = []
        if self.use_faiss:
            self.index = self.faiss.IndexFlatIP(self.dimension)
        self._save()