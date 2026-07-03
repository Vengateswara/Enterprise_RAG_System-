# app/utils/validators.py
from typing import List, Optional
import re
from fastapi import UploadFile

from app.core.config import settings
from app.core.logging import logger

def validate_file(file: UploadFile) -> None:
    """
    Validate uploaded file.
    
    Args:
        file: Uploaded file
        
    Raises:
        ValueError: If validation fails
    """
    # Check file extension
    filename = file.filename.lower()
    has_valid_extension = any(
        filename.endswith(ext) for ext in settings.ALLOWED_EXTENSIONS
    )
    
    if not has_valid_extension:
        raise ValueError(
            f"Invalid file type. Allowed types: {', '.join(settings.ALLOWED_EXTENSIONS)}"
        )
    
    # Check file size
    if file.size > settings.MAX_FILE_SIZE:
        raise ValueError(
            f"File too large. Maximum size: {settings.MAX_FILE_SIZE / 1024 / 1024:.1f} MB"
        )
    
    # Check content type (optional additional check)
    allowed_content_types = [
        "application/pdf",
        "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        "text/plain",
        "text/csv",
        "text/markdown",
        "application/vnd.openxmlformats-officedocument.presentationml.presentation",
        "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    ]
    
    # Skip content type validation for now as it can be unreliable
    logger.info(f"File validated: {file.filename}, Size: {file.size} bytes")

def validate_question(question: str) -> None:
    """
    Validate user question.
    
    Args:
        question: User question
        
    Raises:
        ValueError: If validation fails
    """
    if not question or not question.strip():
        raise ValueError("Question cannot be empty")
    
    if len(question) > 500:
        raise ValueError("Question is too long. Maximum length: 500 characters")
    
    # Check for potential injection patterns
    suspicious_patterns = [
        r"DROP\s+TABLE",
        r"DELETE\s+FROM",
        r"INSERT\s+INTO",
        r"UPDATE\s+SET",
        r"EXEC\s+",
        r"UNION\s+SELECT"
    ]
    
    for pattern in suspicious_patterns:
        if re.search(pattern, question, re.IGNORECASE):
            logger.warning(f"Potential injection detected in query: {question[:50]}...")
            raise ValueError("Question contains suspicious content")

def sanitize_text(text: str) -> str:
    """
    Sanitize text content.
    
    Args:
        text: Text to sanitize
        
    Returns:
        Sanitized text
    """
    # Remove control characters
    import unicodedata
    sanitized = ''.join(
        char for char in text
        if unicodedata.category(char)[0] != 'C'
    )
    
    # Normalize whitespace
    sanitized = ' '.join(sanitized.split())
    
    return sanitized

# app/utils/helpers.py
from typing import List, Dict, Any, Optional
import hashlib
import json
from datetime import datetime
import re

def generate_hash(content: str) -> str:
    """Generate a hash for content."""
    return hashlib.sha256(content.encode('utf-8')).hexdigest()[:16]

def extract_text_metadata(text: str) -> Dict[str, Any]:
    """
    Extract basic metadata from text.
    
    Args:
        text: Text content
        
    Returns:
        Dictionary with metadata
    """
    lines = text.split('\n')
    lines = [line for line in lines if line.strip()]
    
    return {
        "character_count": len(text),
        "word_count": len(text.split()),
        "line_count": len(lines),
        "paragraph_count": len([p for p in text.split('\n\n') if p.strip()])
    }

def format_time(seconds: float) -> str:
    """Format time in a human-readable way."""
    if seconds < 0.001:
        return f"{seconds * 1000:.1f}ms"
    elif seconds < 1:
        return f"{seconds * 1000:.0f}ms"
    elif seconds < 60:
        return f"{seconds:.2f}s"
    else:
        minutes = int(seconds // 60)
        remaining = seconds % 60
        return f"{minutes}m {remaining:.0f}s"

def truncate_text(text: str, max_length: int = 200, suffix: str = "...") -> str:
    """Truncate text to a maximum length."""
    if len(text) <= max_length:
        return text
    return text[:max_length - len(suffix)] + suffix

def extract_keywords(text: str, top_n: int = 5) -> List[str]:
    """
    Extract keywords from text using simple frequency analysis.
    
    Args:
        text: Text to analyze
        top_n: Number of keywords to return
        
    Returns:
        List of keywords
    """
    # Simple implementation - in production you'd use a proper keyword extraction library
    stopwords = {'the', 'a', 'an', 'of', 'to', 'for', 'with', 'on', 'at', 'from',
                 'by', 'in', 'as', 'into', 'like', 'through', 'after', 'over',
                 'between', 'out', 'without', 'so', 'but', 'or', 'and', 'not',
                 'this', 'that', 'these', 'those', 'are', 'was', 'were', 'is',
                 'has', 'have', 'had', 'do', 'does', 'did'}
    
    words = re.findall(r'\b\w+\b', text.lower())
    word_count = {}
    
    for word in words:
        if word not in stopwords and len(word) > 2:
            word_count[word] = word_count.get(word, 0) + 1
    
    sorted_words = sorted(word_count.items(), key=lambda x: x[1], reverse=True)
    return [word for word, _ in sorted_words[:top_n]]

# app/utils/metrics.py
import time
from typing import Dict, Any, List, Optional
from collections import defaultdict
import numpy as np

class MetricsCollector:
    """
    Collect and compute metrics for the RAG system.
    """
    
    def __init__(self):
        self.query_times = []
        self.retrieval_times = []
        self.llm_times = []
        self.embedding_times = []
        self.tokens_used = []
        self.confidence_scores = []
        self.retrieval_counts = []
        self.errors = []
        
        self.metrics_summary = {}
    
    def record_query(self, metrics: Dict[str, Any]) -> None:
        """
        Record metrics for a single query.
        
        Args:
            metrics: Dictionary containing query metrics
        """
        self.query_times.append(metrics.get('total_time', 0))
        self.retrieval_times.append(metrics.get('retrieval_time', 0))
        self.llm_times.append(metrics.get('llm_time', 0))
        self.embedding_times.append(metrics.get('embedding_time', 0))
        self.tokens_used.append(metrics.get('tokens_used', 0))
        self.confidence_scores.append(metrics.get('confidence', 0))
        self.retrieval_counts.append(metrics.get('retrieved_count', 0))
        
        if metrics.get('error'):
            self.errors.append(metrics)
    
    def get_summary(self) -> Dict[str, Any]:
        """
        Get summary statistics of recorded metrics.
        
        Returns:
            Dictionary with summary metrics
        """
        if not self.query_times:
            return {"status": "No data collected"}
        
        return {
            "total_queries": len(self.query_times),
            "avg_total_time": np.mean(self.query_times),
            "avg_retrieval_time": np.mean(self.retrieval_times) if self.retrieval_times else 0,
            "avg_llm_time": np.mean(self.llm_times) if self.llm_times else 0,
            "avg_embedding_time": np.mean(self.embedding_times) if self.embedding_times else 0,
            "avg_tokens": np.mean(self.tokens_used) if self.tokens_used else 0,
            "avg_confidence": np.mean(self.confidence_scores) if self.confidence_scores else 0,
            "avg_retrieved": np.mean(self.retrieval_counts) if self.retrieval_counts else 0,
            "p95_total_time": np.percentile(self.query_times, 95) if self.query_times else 0,
            "error_rate": len(self.errors) / len(self.query_times) if self.query_times else 0
        }
    
    def compute_precision_at_k(self, ground_truth: List[bool], k: int) -> float:
        """
        Compute Precision@K.
        
        Args:
            ground_truth: List of relevance indicators
            k: Number of retrieved items to consider
            
        Returns:
            Precision@K score
        """
        if k > len(ground_truth):
            k = len(ground_truth)
        
        relevant = sum(ground_truth[:k])
        return relevant / k if k > 0 else 0
    
    def compute_recall_at_k(self, ground_truth: List[bool], k: int, total_relevant: int) -> float:
        """
        Compute Recall@K.
        
        Args:
            ground_truth: List of relevance indicators
            k: Number of retrieved items to consider
            total_relevant: Total number of relevant documents
            
        Returns:
            Recall@K score
        """
        if k > len(ground_truth):
            k = len(ground_truth)
        
        relevant = sum(ground_truth[:k])
        return relevant / total_relevant if total_relevant > 0 else 0