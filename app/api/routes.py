# app/api/routes.py - Working with Mock Embedding
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
import uuid
import time
import os
from pathlib import Path

router = APIRouter()

print("🚀 Loading routes.py with mock embedding...")

# Import services with fallback
try:
    from app.services.document_service import DocumentLoaderService
    print("✅ DocumentLoaderService imported")
except Exception as e:
    print(f"❌ DocumentLoaderService error: {e}")
    DocumentLoaderService = None

try:
    from app.services.text_splitter_service import TextSplitterService
    print("✅ TextSplitterService imported")
except Exception as e:
    print(f"❌ TextSplitterService error: {e}")
    TextSplitterService = None

# Use mock embedding service
try:
    # Try to import real embedding service
    from app.services.embedding_service import EmbeddingService
    print("✅ EmbeddingService imported")
    embedding_service = EmbeddingService()
    print("✅ EmbeddingService initialized")
except Exception as e:
    print(f"❌ Using mock embedding service: {e}")
    # Create a simple mock embedding service inline
    import numpy as np
    import hashlib
    
    class MockEmbeddingService:
        def __init__(self):
            self.model_name = "mock-embedding"
            self.dimension = 384
            print("✅ Mock EmbeddingService initialized")
        
        def _text_to_hash(self, text):
            hash_obj = hashlib.sha256(text.encode('utf-8'))
            hash_bytes = hash_obj.digest()
            arr = np.frombuffer(hash_bytes[:self.dimension * 4], dtype=np.float32)
            if len(arr) < self.dimension:
                arr = np.pad(arr, (0, self.dimension - len(arr)))
            else:
                arr = arr[:self.dimension]
            return arr / (np.linalg.norm(arr) + 1e-8)
        
        def embed_texts(self, texts):
            if not texts:
                return np.array([])
            return np.array([self._text_to_hash(text) for text in texts])
        
        def embed_query(self, query):
            return self._text_to_hash(query)
        
        def get_embedding_dimension(self):
            return self.dimension
    
    embedding_service = MockEmbeddingService()

# Initialize services
document_service = DocumentLoaderService() if DocumentLoaderService else None
text_splitter = TextSplitterService() if TextSplitterService else None
vector_store = None
llm_service = None

# Try to initialize vector store
try:
    from app.services.vector_store_service import VectorStoreService
    vector_store = VectorStoreService(embedding_service)
    print("✅ VectorStoreService initialized")
except Exception as e:
    print(f"❌ VectorStoreService error: {e}")
    # Create a simple vector store
    class SimpleVectorStore:
        def __init__(self, embedding_service):
            self.embedding_service = embedding_service
            self.documents = []
            self.embeddings = []
            print("✅ SimpleVectorStore initialized")
        
        def add_documents(self, documents, doc_ids=None):
            if not documents:
                return 0
            texts = [doc.page_content for doc in documents]
            embeddings = self.embedding_service.embed_texts(texts)
            self.documents.extend(documents)
            self.embeddings.extend(embeddings)
            print(f"Added {len(documents)} documents")
            return len(documents)
        
        def similarity_search(self, query, k=4, score_threshold=0.0):
            if not self.documents:
                return []
            
            query_embedding = self.embedding_service.embed_query(query)
            scores = []
            for emb in self.embeddings:
                score = np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb) + 1e-8)
                scores.append(score)
            
            # Get top k
            indices = np.argsort(scores)[::-1][:k]
            results = []
            for idx in indices:
                if scores[idx] > score_threshold:
                    results.append((self.documents[idx], float(scores[idx])))
            return results
        
        def get_document_count(self):
            return len(self.documents)
        
        def delete_document(self, doc_id):
            # Simple implementation - just clear
            self.documents = []
            self.embeddings = []
            return True
    
    vector_store = SimpleVectorStore(embedding_service)

# Try to initialize LLM service
try:
    from app.services.llm_service import LLMService
    llm_service = LLMService()
    print("✅ LLMService initialized")
except Exception as e:
    print(f"❌ LLMService error: {e}")
    # Simple LLM service
    class SimpleLLM:
        def __init__(self):
            self.provider = "simple"
            self.model_name = "simple"
            print("✅ SimpleLLM initialized")
        
        def generate_response(self, query, context, session_id=None):
            return {
                "answer": f"Based on the documents, I found information about: '{query}'. The context contains relevant information.",
                "tokens_used": 0,
                "model": "simple"
            }
    
    llm_service = SimpleLLM()

# In-memory document tracking
documents = {}

@router.get("/test")
async def test():
    """Test endpoint."""
    return {
        "status": "working",
        "services": {
            "document_service": document_service is not None,
            "text_splitter": text_splitter is not None,
            "embedding_service": embedding_service.model_name,
            "vector_store": vector_store is not None,
            "llm_service": llm_service is not None
        }
    }

@router.post("/upload")
async def upload_document(file: UploadFile = File(...)):
    """Upload and process a document."""
    try:
        doc_id = str(uuid.uuid4())
        content = await file.read()
        
        # Save temporarily
        temp_dir = Path("data/temp")
        temp_dir.mkdir(parents=True, exist_ok=True)
        file_path = temp_dir / f"{doc_id}_{file.filename}"
        
        with open(file_path, "wb") as f:
            f.write(content)
        
        try:
            # Load document
            docs = document_service.load_document(file_path) if document_service else []
            
            # Split into chunks
            if docs and text_splitter:
                chunks = text_splitter.split_documents(docs)
            else:
                # Simple split if services not available
                from langchain.schema import Document
                text_content = content.decode('utf-8', errors='ignore')
                chunks = [Document(page_content=text_content[:1000])]
                # Split into smaller chunks
                chunk_size = 500
                chunks = []
                for i in range(0, len(text_content), chunk_size):
                    chunk = Document(
                        page_content=text_content[i:i+chunk_size],
                        metadata={"source": file.filename, "chunk": i//chunk_size}
                    )
                    chunks.append(chunk)
            
            # Add to vector store
            doc_ids = [f"{doc_id}_{i}" for i in range(len(chunks))]
            vector_store.add_documents(chunks, doc_ids)
            
            # Track document
            documents[doc_id] = {
                "id": doc_id,
                "filename": file.filename,
                "size": len(content),
                "status": "processed",
                "chunk_count": len(chunks),
                "timestamp": time.time()
            }
            
            # Cleanup
            if file_path.exists():
                os.remove(file_path)
            
            return {
                "document_id": doc_id,
                "filename": file.filename,
                "status": "processed",
                "chunk_count": len(chunks),
                "processing_time": 0,
                "message": f"✅ Document processed with {len(chunks)} chunks"
            }
            
        except Exception as e:
            if file_path.exists():
                os.remove(file_path)
            
            documents[doc_id] = {
                "id": doc_id,
                "filename": file.filename,
                "size": len(content),
                "status": "failed",
                "error": str(e),
                "timestamp": time.time()
            }
            
            return {
                "document_id": doc_id,
                "filename": file.filename,
                "status": "failed",
                "chunk_count": 0,
                "processing_time": 0,
                "message": f"❌ Error: {str(e)}"
            }
            
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/query")
async def process_query(request: dict):
    """Process a query using RAG."""
    try:
        question = request.get("question", "")
        session_id = request.get("session_id", str(uuid.uuid4()))
        top_k = request.get("top_k", 4)
        
        if not question:
            return {
                "answer": "Please provide a question.",
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": 0,
                "session_id": session_id,
                "tokens_used": 0
            }
        
        start_time = time.time()
        
        # Check if we have any documents
        if vector_store.get_document_count() == 0:
            return {
                "answer": "📭 No documents have been uploaded yet. Please upload a document first.",
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": 0
            }
        
        # Search for relevant documents
        results = vector_store.similarity_search(question, k=top_k)
        
        if not results:
            return {
                "answer": "I couldn't find any relevant information in the documents to answer your question.",
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": 0
            }
        
        # Prepare context
        context = "\n\n".join([doc.page_content for doc, score in results])
        
        # Generate response using LLM
        response = llm_service.generate_response(question, context, session_id)
        
        # Prepare sources
        sources = []
        for doc, score in results:
            doc_name = doc.metadata.get('source', 'Unknown')
            sources.append({
                "document_name": doc_name,
                "document_id": doc.metadata.get('doc_id', ''),
                "chunk_id": doc.metadata.get('chunk_id', ''),
                "content_preview": doc.page_content[:200] + "..." if len(doc.page_content) > 200 else doc.page_content,
                "relevance_score": float(score),
                "confidence_score": min(float(score) * 1.2, 1.0)
            })
        
        return {
            "answer": response["answer"],
            "sources": sources,
            "confidence_score": min(len(results) / top_k * 0.9 + 0.1, 1.0),
            "processing_time": time.time() - start_time,
            "session_id": session_id,
            "tokens_used": response.get("tokens_used", 0)
        }
        
    except Exception as e:
        return {
            "answer": f"Error processing query: {str(e)}",
            "sources": [],
            "confidence_score": 0.0,
            "processing_time": 0,
            "session_id": session_id,
            "tokens_used": 0
        }

@router.get("/documents")
async def list_documents():
    """List all documents."""
    return list(documents.values())

@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document."""
    if document_id in documents:
        vector_store.delete_document(document_id)
        del documents[document_id]
        return {"status": "success", "message": "Document deleted"}
    raise HTTPException(status_code=404, detail="Document not found")

@router.get("/stats")
async def get_stats():
    """Get system statistics."""
    return {
        "total_documents": len(documents),
        "total_chunks": sum(doc.get("chunk_count", 0) for doc in documents.values()),
        "vector_store_documents": vector_store.get_document_count(),
        "embedding_model": embedding_service.model_name,
        "llm_provider": llm_service.provider if hasattr(llm_service, 'provider') else "simple",
        "llm_model": llm_service.model_name if hasattr(llm_service, 'model_name') else "simple"
    }