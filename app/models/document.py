# app/models/document.py
from datetime import datetime
from typing import Optional, List
from pydantic import BaseModel, Field
from enum import Enum

class DocumentStatus(str, Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"

class DocumentMetadata(BaseModel):
    """Metadata for uploaded documents."""
    filename: str
    file_size: int
    file_type: str
    page_count: Optional[int] = None
    word_count: Optional[int] = None
    language: Optional[str] = None
    created_at: datetime = Field(default_factory=datetime.utcnow)
    modified_at: datetime = Field(default_factory=datetime.utcnow)
    processed_at: Optional[datetime] = None

class Document(BaseModel):
    """Document model for storage and retrieval."""
    id: str = Field(..., description="Unique document identifier")
    metadata: DocumentMetadata
    content: Optional[str] = None
    chunks: List[str] = Field(default_factory=list)
    embedding_ids: List[str] = Field(default_factory=list)
    status: DocumentStatus = DocumentStatus.PENDING
    error: Optional[str] = None
    
class DocumentUpload(BaseModel):
    """Document upload request model."""
    filename: str
    content_type: str
    size: int

# app/models/chunk.py
from typing import Optional, List
from pydantic import BaseModel, Field

class ChunkMetadata(BaseModel):
    """Metadata for document chunks."""
    document_id: str
    document_name: str
    chunk_index: int
    total_chunks: int
    page_number: Optional[int] = None
    char_count: int
    token_count: Optional[int] = None

class DocumentChunk(BaseModel):
    """Document chunk model."""
    id: str = Field(..., description="Unique chunk identifier")
    content: str
    metadata: ChunkMetadata
    embedding: Optional[List[float]] = None
    score: Optional[float] = None

# app/models/query.py
from typing import Optional, List
from pydantic import BaseModel, Field

class QueryRequest(BaseModel):
    """Query request model."""
    question: str = Field(..., min_length=1, max_length=500)
    session_id: Optional[str] = None
    top_k: Optional[int] = 4
    include_sources: bool = True
    
class QueryResponse(BaseModel):
    """Query response model."""
    answer: str
    sources: List['SourceCitation']
    confidence_score: float
    processing_time: float
    tokens_used: Optional[int] = None

# app/models/response.py
from typing import Optional, List
from pydantic import BaseModel, Field

class SourceCitation(BaseModel):
    """Citation model for sources."""
    document_name: str
    document_id: str
    chunk_id: str
    chunk_index: int
    page_number: Optional[int] = None
    content_preview: str
    relevance_score: float
    confidence_score: float