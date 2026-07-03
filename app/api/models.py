# app/api/models.py
from typing import Optional, List
from pydantic import BaseModel, Field
from datetime import datetime

class DocumentUploadResponse(BaseModel):
    """Response for document upload."""
    document_id: str
    filename: str
    status: str
    chunk_count: int
    processing_time: float
    message: str

class QueryRequestModel(BaseModel):
    """Request model for query endpoint."""
    question: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[str] = None
    top_k: Optional[int] = Field(4, ge=1, le=20)
    include_sources: Optional[bool] = True

class QueryResponseModel(BaseModel):
    """Response model for query endpoint."""
    answer: str
    sources: List[dict]
    confidence_score: float
    processing_time: float
    session_id: Optional[str] = None
    tokens_used: Optional[int] = None

class DocumentInfo(BaseModel):
    """Document information response."""
    document_id: str
    document_name: str
    chunk_count: int
    total_chunks: int
    created_at: Optional[str] = None

# app/api/routes.py
from fastapi import APIRouter, UploadFile, File, HTTPException, Query, Body
from fastapi.responses import JSONResponse
from typing import List, Optional
import time
import uuid

from app.core.logging import logger
from app.pipelines.rag_pipeline import RAGPipeline
from app.api.models import (
    DocumentUploadResponse,
    QueryRequestModel,
    QueryResponseModel,
    DocumentInfo
)
from app.core.config import settings
from app.utils.validators import validate_file, validate_question

router = APIRouter()
pipeline = RAGPipeline()

@router.post("/upload", response_model=DocumentUploadResponse)
async def upload_document(
    file: UploadFile = File(...),
    process: bool = True
):
    """
    Upload and process a document.
    
    Args:
        file: Document file to upload
        process: Whether to process the document immediately
        
    Returns:
        Document processing status
    """
    logger.info(f"Upload request: {file.filename}")
    
    try:
        # Validate file
        validate_file(file)
        
        # Read file content
        content = await file.read()
        
        # Process document
        start_time = time.time()
        
        if process:
            document = await pipeline.process_document(content, file.filename)
            processing_time = time.time() - start_time
            
            return DocumentUploadResponse(
                document_id=document.id,
                filename=file.filename,
                status=document.status.value,
                chunk_count=len(document.chunks),
                processing_time=processing_time,
                message="Document processed successfully" if document.status == "completed" else document.error
            )
        else:
            return DocumentUploadResponse(
                document_id=str(uuid.uuid4()),
                filename=file.filename,
                status="uploaded",
                chunk_count=0,
                processing_time=0,
                message="Document uploaded successfully"
            )
            
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Upload error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.post("/query", response_model=QueryResponseModel)
async def process_query(
    request: QueryRequestModel = Body(...)
):
    """
    Process a natural language question.
    
    Args:
        request: Query request containing question and parameters
        
    Returns:
        Answer with sources and metadata
    """
    logger.info(f"Query: {request.question[:50]}...")
    
    try:
        # Validate question
        validate_question(request.question)
        
        # Generate session ID if not provided
        session_id = request.session_id or str(uuid.uuid4())
        
        # Process query
        response = await pipeline.process_query(
            query=request.question,
            session_id=session_id,
            top_k=request.top_k,
            include_sources=request.include_sources
        )
        
        return QueryResponseModel(
            answer=response.answer,
            sources=[source.dict() for source in response.sources],
            confidence_score=response.confidence_score,
            processing_time=response.processing_time,
            session_id=session_id,
            tokens_used=response.tokens_used
        )
        
    except ValueError as e:
        logger.error(f"Validation error: {str(e)}")
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Query error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/documents", response_model=List[DocumentInfo])
async def list_documents():
    """List all processed documents."""
    try:
        documents = pipeline.list_documents()
        return [DocumentInfo(**doc) for doc in documents]
    except Exception as e:
        logger.error(f"Error listing documents: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.delete("/documents/{document_id}")
async def delete_document(document_id: str):
    """
    Delete a document from the system.
    
    Args:
        document_id: ID of the document to delete
        
    Returns:
        Deletion status
    """
    try:
        success = pipeline.delete_document(document_id)
        if success:
            return JSONResponse({"status": "success", "message": "Document deleted"})
        else:
            raise HTTPException(status_code=404, detail="Document not found")
    except Exception as e:
        logger.error(f"Error deleting document: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@router.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "vector_store": pipeline.get_vector_store_stats(),
        "config": {
            "embedding_model": settings.EMBEDDING_MODEL,
            "llm_provider": settings.LLM_PROVIDER,
            "llm_model": settings.LLM_MODEL
        }
    }

@router.get("/stats")
async def get_stats():
    """Get system statistics."""
    return pipeline.get_vector_store_stats()

# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
import uvicorn

from app.api.routes import router
from app.core.logging import logger
from app.core.config import settings

app = FastAPI(
    title="Enterprise RAG System",
    description="Production-ready RAG system for enterprise document Q&A",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure appropriately for production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add routes
app.include_router(router, prefix="/api/v1")

@app.on_event("startup")
async def startup_event():
    """Initialize services on startup."""
    logger.info("Starting RAG System")
    logger.info(f"Using LLM: {settings.LLM_PROVIDER}/{settings.LLM_MODEL}")
    logger.info(f"Using Embedding: {settings.EMBEDDING_MODEL}")

@app.on_event("shutdown")
async def shutdown_event():
    """Clean shutdown."""
    logger.info("Shutting down RAG System")

@app.get("/")
async def root():
    """Root endpoint."""
    return {"message": "Enterprise RAG System API", "docs": "/docs"}

if __name__ == "__main__":
    uvicorn.run(
        "app.main:app",
        host="0.0.0.0",
        port=8000,
        reload=True
    )