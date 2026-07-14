# app/services/text_splitter_service.py
from typing import List
import os
import uuid

# Try different import paths
try:
    from langchain.text_splitter import RecursiveCharacterTextSplitter
    print("✅ LangChain text_splitter imported")
except ImportError:
    try:
        from langchain.text_splitter import RecursiveCharacterTextSplitter
        print("✅ LangChain text_splitter imported (alternative)")
    except ImportError:
        print("❌ Could not import text_splitter, using fallback")
        # Fallback: simple text splitter
        class RecursiveCharacterTextSplitter:
            def __init__(self, chunk_size=500, chunk_overlap=50, separators=None, length_function=None):
                self.chunk_size = chunk_size
                self.chunk_overlap = chunk_overlap
            
            def split_text(self, text):
                chunks = []
                start = 0
                while start < len(text):
                    end = min(start + self.chunk_size, len(text))
                    chunks.append(text[start:end])
                    start = end - self.chunk_overlap
                return chunks
            
            def split_documents(self, documents):
                from langchain.schema import Document
                all_chunks = []
                for doc in documents:
                    chunks = self.split_text(doc.page_content)
                    for i, chunk in enumerate(chunks):
                        metadata = doc.metadata.copy() if hasattr(doc, 'metadata') else {}
                        metadata['chunk_index'] = i
                        metadata['total_chunks'] = len(chunks)
                        metadata['chunk_id'] = f"chunk_{i}"
                        
                        # Ensure source is set
                        if 'source' not in metadata or not metadata['source']:
                            metadata['source'] = doc.metadata.get('source', 'Unknown')
                        
                        # Ensure document_id is set
                        if 'document_id' not in metadata:
                            metadata['document_id'] = doc.metadata.get('document_id', str(uuid.uuid4()))
                        
                        all_chunks.append(Document(page_content=chunk, metadata=metadata))
                return all_chunks

from app.core.config import settings
from app.core.logging import logger

class TextSplitterService:
    """Service for splitting documents into chunks."""
    
    def __init__(
        self,
        chunk_size: int = settings.CHUNK_SIZE,
        chunk_overlap: int = settings.CHUNK_OVERLAP
    ):
        self.chunk_size = chunk_size
        self.chunk_overlap = chunk_overlap
        self.splitter = None
        
        try:
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap,
                length_function=len,
                separators=["\n\n", "\n", ". ", " ", ""]
            )
            logger.info(f"✅ TextSplitterService initialized with chunk_size={chunk_size}")
        except Exception as e:
            logger.warning(f"⚠️ Could not initialize splitter: {e}")
            self.splitter = RecursiveCharacterTextSplitter(
                chunk_size=chunk_size,
                chunk_overlap=chunk_overlap
            )
            logger.info("✅ Using fallback TextSplitterService")
    
    def split_documents(self, documents: List) -> List:
        """Split documents into chunks with preserved metadata."""
        if not documents:
            return []
        
        try:
            chunks = self.splitter.split_documents(documents)
            
            # Enhance metadata for each chunk
            for i, chunk in enumerate(chunks):
                # Preserve original metadata from the first document
                if documents and hasattr(documents[0], 'metadata'):
                    original_metadata = documents[0].metadata.copy()
                    chunk.metadata.update(original_metadata)
                
                # Add chunk-specific metadata
                chunk.metadata['chunk_index'] = i
                chunk.metadata['total_chunks'] = len(chunks)
                chunk.metadata['chunk_id'] = f"chunk_{i}"
                
                # Ensure source is set
                if 'source' not in chunk.metadata or not chunk.metadata['source']:
                    chunk.metadata['source'] = documents[0].metadata.get('source', 'Unknown') if documents else 'Unknown'
                
                # Ensure document_id is set
                if 'document_id' not in chunk.metadata:
                    chunk.metadata['document_id'] = documents[0].metadata.get('document_id', str(uuid.uuid4())) if documents else str(uuid.uuid4())
            
            logger.info(f"✅ Split into {len(chunks)} chunks with metadata")
            return chunks
            
        except Exception as e:
            logger.error(f"❌ Error splitting documents: {e}")
            # Fallback: return documents as-is
            return documents