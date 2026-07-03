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