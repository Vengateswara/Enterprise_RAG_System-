# app/api/routes.py - Complete Updated Version
from fastapi import APIRouter, UploadFile, File, HTTPException
from typing import List
import uuid
import time
import os
from pathlib import Path

router = APIRouter()

print("🚀 Loading routes.py...")

# ============================================================
# 1. IMPORT SERVICES WITH FALLBACKS
# ============================================================

# Document Loader Service
try:
    from app.services.document_service import DocumentLoaderService
    document_service = DocumentLoaderService()
    print("✅ DocumentLoaderService loaded")
except ImportError as e:
    print(f"⚠️ DocumentLoaderService import error: {e}")
    document_service = None
except Exception as e:
    print(f"⚠️ DocumentLoaderService init error: {e}")
    document_service = None

# Text Splitter Service
try:
    from app.services.text_splitter_service import TextSplitterService
    text_splitter = TextSplitterService()
    print("✅ TextSplitterService loaded")
except ImportError as e:
    print(f"⚠️ TextSplitterService import error: {e}")
    text_splitter = None
except Exception as e:
    print(f"⚠️ TextSplitterService init error: {e}")
    text_splitter = None

# Embedding Service (with mock fallback)
try:
    from app.services.embedding_service import EmbeddingService
    embedding_service = EmbeddingService()
    print("✅ EmbeddingService loaded")
except ImportError as e:
    print(f"⚠️ EmbeddingService import error: {e}")
    # Create mock embedding service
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
except Exception as e:
    print(f"⚠️ EmbeddingService init error: {e}")
    # Fallback mock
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

# Vector Store Service
try:
    from app.services.vector_store_service import VectorStoreService
    vector_store = VectorStoreService(embedding_service)
    print("✅ VectorStoreService loaded")
except ImportError as e:
    print(f"⚠️ VectorStoreService import error: {e}")
    # Create simple vector store
    class SimpleVectorStore:
        def __init__(self, embedding_service):
            self.embedding_service = embedding_service
            self.documents = []
            self.embeddings = []
            self.doc_ids = []
            print("✅ SimpleVectorStore initialized")
        
        def add_documents(self, documents, doc_ids=None):
            if not documents:
                return 0
            texts = [doc.page_content for doc in documents]
            embeddings = self.embedding_service.embed_texts(texts)
            self.documents.extend(documents)
            self.embeddings.extend(embeddings)
            if doc_ids:
                self.doc_ids.extend(doc_ids)
            else:
                self.doc_ids.extend([f"doc_{i}" for i in range(len(documents))])
            print(f"✅ Added {len(documents)} documents")
            return len(documents)
        
        def similarity_search(self, query, k=4, score_threshold=0.0):
            if not self.documents:
                return []
            import numpy as np
            query_embedding = self.embedding_service.embed_query(query)
            scores = []
            for emb in self.embeddings:
                score = np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb) + 1e-8)
                scores.append(score)
            indices = np.argsort(scores)[::-1][:k]
            results = []
            for idx in indices:
                if scores[idx] > score_threshold:
                    results.append((self.documents[idx], float(scores[idx])))
            return results
        
        def get_document_count(self):
            return len(self.documents)
        
        def delete_document(self, doc_id):
            self.documents = []
            self.embeddings = []
            self.doc_ids = []
            return True
    
    vector_store = SimpleVectorStore(embedding_service)
except Exception as e:
    print(f"⚠️ VectorStoreService init error: {e}")
    # Create simple vector store
    class SimpleVectorStore:
        def __init__(self, embedding_service):
            self.embedding_service = embedding_service
            self.documents = []
            self.embeddings = []
            self.doc_ids = []
            print("✅ SimpleVectorStore initialized")
        
        def add_documents(self, documents, doc_ids=None):
            if not documents:
                return 0
            texts = [doc.page_content for doc in documents]
            embeddings = self.embedding_service.embed_texts(texts)
            self.documents.extend(documents)
            self.embeddings.extend(embeddings)
            if doc_ids:
                self.doc_ids.extend(doc_ids)
            else:
                self.doc_ids.extend([f"doc_{i}" for i in range(len(documents))])
            print(f"✅ Added {len(documents)} documents")
            return len(documents)
        
        def similarity_search(self, query, k=4, score_threshold=0.0):
            if not self.documents:
                return []
            import numpy as np
            query_embedding = self.embedding_service.embed_query(query)
            scores = []
            for emb in self.embeddings:
                score = np.dot(query_embedding, emb) / (np.linalg.norm(query_embedding) * np.linalg.norm(emb) + 1e-8)
                scores.append(score)
            indices = np.argsort(scores)[::-1][:k]
            results = []
            for idx in indices:
                if scores[idx] > score_threshold:
                    results.append((self.documents[idx], float(scores[idx])))
            return results
        
        def get_document_count(self):
            return len(self.documents)
        
        def delete_document(self, doc_id):
            self.documents = []
            self.embeddings = []
            self.doc_ids = []
            return True
    
    vector_store = SimpleVectorStore(embedding_service)

# LLM Service
try:
    from app.services.llm_service import LLMService
    llm_service = LLMService()
    print("✅ LLMService loaded")
except ImportError as e:
    print(f"⚠️ LLMService import error: {e}")
    # Create simple LLM
    class SimpleLLM:
        def __init__(self):
            self.provider = "simple"
            self.model_name = "simple"
            print("✅ SimpleLLM initialized")
        
        def generate_response(self, query, context, session_id=None):
            return {
                "answer": f"📝 Based on the documents, here's what I found about: '{query}'. The context contains relevant information.",
                "tokens_used": 0,
                "model": "simple"
            }
    
    llm_service = SimpleLLM()
except Exception as e:
    print(f"⚠️ LLMService init error: {e}")
    # Create simple LLM
    class SimpleLLM:
        def __init__(self):
            self.provider = "simple"
            self.model_name = "simple"
            print("✅ SimpleLLM initialized")
        
        def generate_response(self, query, context, session_id=None):
            return {
                "answer": f"📝 Based on the documents, here's what I found about: '{query}'. The context contains relevant information.",
                "tokens_used": 0,
                "model": "simple"
            }
    
    llm_service = SimpleLLM()

# ============================================================
# 2. IN-MEMORY DOCUMENT TRACKING
# ============================================================
documents = {}

# ============================================================
# 3. API ROUTES
# ============================================================

@router.get("/test")
async def test():
    """Test endpoint to verify services are loaded."""
    return {
        "status": "working",
        "services": {
            "document_service": document_service is not None,
            "text_splitter": text_splitter is not None,
            "embedding_service": embedding_service.model_name,
            "vector_store": vector_store is not None,
            "llm_service": llm_service is not None
        },
        "documents_count": len(documents)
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
    """Process a query using RAG pipeline with general response support."""
    try:
        question = request.get("question", "")
        session_id = request.get("session_id", str(uuid.uuid4()))
        top_k = request.get("top_k", 4)
        include_sources = request.get("include_sources", True)
        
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
        
        # ============================================================
        # CHECK FOR GENERAL/GREETING QUESTIONS (Send to LLM)
        # ============================================================
        general_keywords = ["hi", "hello", "hey", "greetings", "good morning", "good evening", "good afternoon"]
        is_greeting = any(word in question.lower() for word in general_keywords)
        
        help_keywords = ["help", "how to use", "what can you do", "who are you", "about", "capabilities"]
        is_help = any(word in question.lower() for word in help_keywords)
        
        format_keywords = ["what formats", "supported formats", "file types", "document types", "accept"]
        is_format = any(word in question.lower() for word in format_keywords)
        
        thank_keywords = ["thank", "thanks", "goodbye", "bye"]
        is_thank = any(word in question.lower() for word in thank_keywords)
        
        # ============================================================
        # SEND GENERAL QUESTIONS TO LLM
        # ============================================================
        if is_greeting or is_help or is_format or is_thank:
            context = f"""
            System Information:
            - This is an Enterprise RAG (Retrieval-Augmented Generation) System
            - Supports document formats: PDF, DOCX, TXT, CSV, MD, PPTX, XLSX
            - Users can upload documents and ask questions
            - Current documents in system: {vector_store.get_document_count()}
            - Uploaded document count: {len(documents)}
            - LLM Provider: {llm_service.provider if hasattr(llm_service, 'provider') else 'unknown'}
            
            User asked: {question}
            Please respond as a helpful assistant with a friendly and informative tone.
            """
            
            llm_response = llm_service.generate_response(question, context, session_id)
            
            return {
                "answer": llm_response["answer"],
                "sources": [],
                "confidence_score": 0.95,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": llm_response.get("tokens_used", 0)
            }
        
        # ============================================================
        # CHECK IF DOCUMENTS EXIST
        # ============================================================
        if vector_store.get_document_count() == 0:
            context = f"""
            System Information:
            - No documents have been uploaded yet
            - User asked: {question}
            - Please respond as a helpful assistant, letting the user know they need to upload documents first
            - Also offer help on how to upload documents
            """
            
            llm_response = llm_service.generate_response(question, context, session_id)
            
            return {
                "answer": llm_response["answer"],
                "sources": [],
                "confidence_score": 0.5,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": llm_response.get("tokens_used", 0)
            }
        
        # ============================================================
        # RAG QUERY - Search documents
        # ============================================================
        results = vector_store.similarity_search(question, k=top_k)
        
        if not results:
            context = f"""
            The user asked: {question}
            No relevant information was found in the documents.
            Please let the user know that you couldn't find this information in their documents.
            Suggest they upload more relevant documents or ask a different question.
            """
            
            llm_response = llm_service.generate_response(question, context, session_id)
            
            return {
                "answer": llm_response["answer"],
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": llm_response.get("tokens_used", 0)
            }
        
        # ============================================================
        # CHECK RELEVANCE SCORE
        # ============================================================
        top_score = results[0][1] if results else 0
        
        if top_score < 50:
            context = f"""
            The user asked: {question}
            The search results had low relevance scores (top score: {top_score}).
            Please let the user know that you couldn't find good matches in their documents.
            """
            
            llm_response = llm_service.generate_response(question, context, session_id)
            
            return {
                "answer": llm_response["answer"],
                "sources": [],
                "confidence_score": 0.0,
                "processing_time": time.time() - start_time,
                "session_id": session_id,
                "tokens_used": llm_response.get("tokens_used", 0)
            }
        
        # ============================================================
        # RAG QUERY - Results found
        # ============================================================
        context = "\n\n".join([doc.page_content for doc, score in results])
        
        llm_response = llm_service.generate_response(question, context, session_id)
        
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
            "answer": llm_response["answer"],
            "sources": sources if include_sources else [],
            "confidence_score": min(len(results) / top_k * 0.9 + 0.1, 1.0),
            "processing_time": time.time() - start_time,
            "session_id": session_id,
            "tokens_used": llm_response.get("tokens_used", 0)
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
    """List all uploaded documents."""
    return list(documents.values())

@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """Delete a document and its embeddings."""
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
        "llm_model": llm_service.model_name if hasattr(llm_service, 'model_name') else "simple",
        "services": {
            "document_service": document_service is not None,
            "text_splitter": text_splitter is not None,
            "vector_store": vector_store is not None,
            "llm_service": llm_service is not None
        }
    }