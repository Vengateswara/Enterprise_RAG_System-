# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from app.api.routes import router
from app.core.logging import logger
from app.core.config import settings
import sys

print("🚀 Starting main.py...")
print(f"Python version: {sys.version}")
print(f"Settings loaded: LLM={settings.LLM_PROVIDER}, Model={settings.LLM_MODEL}")

app = FastAPI(
    title="Enterprise RAG System",
    description="Production-ready RAG system for enterprise document Q&A",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Add routes
app.include_router(router, prefix="/api/v1")
print("✅ Routes loaded")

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

@app.get("/health")
async def health_check():
    """Health check endpoint."""
    return {
        "status": "healthy",
        "config": {
            "embedding_model": settings.EMBEDDING_MODEL,
            "llm_provider": settings.LLM_PROVIDER,
            "llm_model": settings.LLM_MODEL
        }
    }

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "app.main:app",
        host="127.0.0.1",
        port=8000,
        reload=True
    )