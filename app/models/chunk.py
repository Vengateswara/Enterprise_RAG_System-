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