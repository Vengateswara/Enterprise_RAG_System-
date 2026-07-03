# app/pipelines/rag_pipeline.py
from typing import List, Dict, Any, Optional
import time
import uuid
from datetime import datetime

from app.core.logging import logger
from app.core.config import settings
from app.services.document_service import DocumentLoaderService
from app.services.text_splitter_service import TextSplitterService
from app.services.embedding_service import EmbeddingService
from app.services.vector_store_service import VectorStoreService
from app.services.llm_service import LLMService
from app.memory.conversation_memory import ConversationMemory
from app.models.document import Document, DocumentStatus
from app.models.chunk import DocumentChunk
from app.models.query import QueryRequest, QueryResponse
from app.models.response import SourceCitation

class RAGPipeline:
    """
    End-to-end RAG pipeline for document processing and question answering.
    
    Workflow:
    1. Upload Document -> Load -> Clean -> Split -> Embed -> Store
    2. User Query -> Embed -> Retrieve -> Context -> LLM -> Answer
    """
    
    def __init__(self):
        self.document_loader = DocumentLoaderService()
        self.text_splitter = TextSplitterService()
        self.embedding_service = EmbeddingService()
        self.vector_store = VectorStoreService(self.embedding_service)
        self.llm_service = LLMService()
        self.memory = ConversationMemory()
        
        logger.info("RAG Pipeline initialized")
    
    async def process_document(self, file_content: bytes, filename: str) -> Document:
        """
        Process an uploaded document through the pipeline.
        
        Args:
            file_content: File content as bytes
            filename: Name of the file
            
        Returns:
            Processed document record
        """
        logger.info(f"Processing document: {filename}")
        
        start_time = time.time()
        
        try:
            # 1. Save uploaded file
            file_path = self.document_loader.save_uploaded_file(file_content, filename)
            
            # 2. Load document
            docs = self.document_loader.load_document(file_path)
            
            # 3. Create document record
            document = self.document_loader.create_document_record(file_path, docs)
            
            # 4. Split into chunks
            chunks = []
            all_doc_chunks = []
            
            for doc in docs:
                split_chunks = self.text_splitter.split_document(doc)
                doc_chunks = self.text_splitter.create_chunks_with_metadata(
                    split_chunks,
                    document.id,
                    filename
                )
                all_doc_chunks.extend(doc_chunks)
            
            # 5. Generate embeddings and store
            chunks_added = self.vector_store.add_documents(all_doc_chunks)
            
            # 6. Update document status
            document.status = DocumentStatus.COMPLETED
            document.processed_at = datetime.utcnow()
            document.chunks = [chunk.content for chunk in all_doc_chunks]
            
            elapsed_time = time.time() - start_time
            
            logger.info(
                f"Document processed in {elapsed_time:.2f}s. "
                f"Chunks: {chunks_added}, Size: {file_path.stat().st_size} bytes"
            )
            
            return document
            
        except Exception as e:
            logger.error(f"Error processing document: {e}")
            document = Document(
                id=str(uuid.uuid4()),
                metadata=self.document_loader.extract_metadata(file_path, []),
                status=DocumentStatus.FAILED,
                error=str(e)
            )
            return document
    
    async def process_query(
        self,
        query: str,
        session_id: Optional[str] = None,
        top_k: int = settings.TOP_K,
        include_sources: bool = True
    ) -> QueryResponse:
        """
        Process a user query through the RAG pipeline.
        
        Args:
            query: User question
            session_id: Session identifier for conversation memory
            top_k: Number of documents to retrieve
            include_sources: Whether to include source citations
            
        Returns:
            Query response with answer and sources
        """
        logger.info(f"Processing query: {query[:50]}...")
        
        start_time = time.time()
        
        try:
            # 1. Retrieve relevant chunks
            retrieval_start = time.time()
            results = self.vector_store.similarity_search(
                query=query,
                top_k=top_k,
                score_threshold=settings.SCORE_THRESHOLD
            )
            retrieval_time = time.time() - retrieval_start
            
            # 2. Prepare context from retrieved chunks
            context = "\n\n".join([chunk.content for chunk, _ in results])
            sources = []
            
            for chunk, score in results:
                source = SourceCitation(
                    document_name=chunk.metadata.document_name,
                    document_id=chunk.metadata.document_id,
                    chunk_id=chunk.id,
                    chunk_index=chunk.metadata.chunk_index,
                    page_number=chunk.metadata.page_number,
                    content_preview=chunk.content[:200] + "...",
                    relevance_score=score,
                    confidence_score=min(score * 1.2, 1.0)  # Simple calibration
                )
                sources.append(source)
            
            # 3. Get conversation history
            history = []
            if session_id:
                history = self.memory.get_history(session_id)
            
            # 4. Generate response using LLM
            llm_start = time.time()
            response_data = self.llm_service.generate_response(
                query=query,
                context=context,
                chat_history=history
            )
            llm_time = time.time() - llm_start
            
            # 5. Store in conversation memory
            if session_id:
                self.memory.add_message(session_id, "user", query)
                self.memory.add_message(session_id, "assistant", response_data["answer"])
            
            # 6. Calculate metrics
            total_time = time.time() - start_time
            
            response = QueryResponse(
                answer=response_data["answer"],
                sources=sources if include_sources else [],
                confidence_score=min(1.0, len(sources) / top_k * 0.9 + 0.1),
                processing_time=total_time,
                tokens_used=response_data.get("usage", {}).get("total_tokens", 0)
            )
            
            # Log performance metrics
            logger.info(
                f"Query processed in {total_time:.2f}s. "
                f"Retrieval: {retrieval_time:.2f}s, LLM: {llm_time:.2f}s. "
                f"Results: {len(sources)}"
            )
            
            return response
            
        except Exception as e:
            logger.error(f"Error processing query: {e}")
            raise
    
    def delete_document(self, document_id: str) -> bool:
        """
        Delete a document from the pipeline.
        
        Args:
            document_id: ID of the document to delete
            
        Returns:
            True if deleted successfully
        """
        try:
            self.vector_store.delete_documents([document_id])
            logger.info(f"Document deleted: {document_id}")
            return True
        except Exception as e:
            logger.error(f"Error deleting document: {e}")
            return False
    
    def list_documents(self) -> List[Dict[str, Any]]:
        """List all processed documents."""
        return self.vector_store.list_documents()
    
    def get_vector_store_stats(self) -> Dict[str, Any]:
        """Get statistics about the vector store."""
        return {
            "total_documents": len(self.vector_store.documents),
            "total_chunks": self.vector_store.get_document_count(),
            "index_type": self.vector_store.index_type,
            "embedding_dimension": self.embedding_service.get_embedding_dimension(),
            "model_name": self.embedding_service.model_name
        }