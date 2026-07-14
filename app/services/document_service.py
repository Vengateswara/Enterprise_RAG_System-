# app/services/document_service.py
from pathlib import Path
from typing import List
import uuid

try:
    from langchain_community.document_loaders import TextLoader
    print("✅ Document loader imported")
except ImportError:
    try:
        from langchain.document_loaders import TextLoader
        print("✅ Document loader imported (legacy)")
    except ImportError:
        print("❌ Could not import document loader, using fallback")
        # Fallback: simple text loader
        class TextLoader:
            def __init__(self, file_path, encoding='utf-8'):
                self.file_path = file_path
                self.encoding = encoding
            
            def load(self):
                from langchain.schema import Document
                with open(self.file_path, 'r', encoding=self.encoding) as f:
                    content = f.read()
                return [Document(page_content=content, metadata={"source": str(self.file_path)})]

from app.core.logging import logger

class DocumentLoaderService:
    """Service for loading documents."""
    
    def __init__(self):
        self.storage_path = Path("data/documents")
        self.storage_path.mkdir(parents=True, exist_ok=True)
        self.loader = TextLoader
        logger.info("✅ DocumentLoaderService initialized")
    
    def load_document(self, file_path: Path) -> List:
        """Load a document from file path with enhanced metadata."""
        try:
            loader = self.loader(str(file_path), encoding='utf-8')
            docs = loader.load()
            
            # Add enhanced metadata to each document
            for doc in docs:
                doc.metadata['source'] = file_path.name
                doc.metadata['file_path'] = str(file_path)
                doc.metadata['file_type'] = file_path.suffix[1:] if file_path.suffix else 'txt'
                doc.metadata['document_id'] = str(uuid.uuid4())
                doc.metadata['document_name'] = file_path.name
            
            logger.info(f"✅ Loaded {len(docs)} documents from {file_path.name}")
            return docs
            
        except Exception as e:
            logger.error(f"❌ Error loading document: {e}")
            # Fallback: read file directly
            try:
                from langchain.schema import Document
                with open(file_path, 'r', encoding='utf-8') as f:
                    content = f.read()
                
                doc = Document(
                    page_content=content,
                    metadata={
                        "source": file_path.name,
                        "file_path": str(file_path),
                        "file_type": file_path.suffix[1:] if file_path.suffix else 'txt',
                        "document_id": str(uuid.uuid4()),
                        "document_name": file_path.name
                    }
                )
                logger.info(f"✅ Loaded document directly from {file_path.name}")
                return [doc]
            except Exception as e2:
                logger.error(f"❌ Fallback loading failed: {e2}")
                raise