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
    sources: List[dict]
    confidence_score: float
    processing_time: float
    tokens_used: Optional[int] = None