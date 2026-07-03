# app/core/logging.py
import logging
import sys
from pathlib import Path
from logging.handlers import RotatingFileHandler
from datetime import datetime
import json
from typing import Dict, Any

class JSONFormatter(logging.Formatter):
    """Custom JSON formatter for structured logging."""
    
    def format(self, record):
        log_data = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": record.levelname,
            "name": record.name,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        if hasattr(record, "extra"):
            log_data.update(record.extra)
            
        if record.exc_info:
            log_data["exception"] = self.formatException(record.exc_info)
            
        return json.dumps(log_data)

def setup_logging():
    """Configure logging for the application."""
    
    # Create logs directory
    log_dir = Path("logs")
    log_dir.mkdir(exist_ok=True)
    
    # Root logger
    logger = logging.getLogger()
    logger.setLevel(logging.INFO)
    
    # Console handler
    console_handler = logging.StreamHandler(sys.stdout)
    console_handler.setLevel(logging.INFO)
    console_format = logging.Formatter(
        '%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    console_handler.setFormatter(console_format)
    logger.addHandler(console_handler)
    
    # File handler for errors
    error_handler = RotatingFileHandler(
        log_dir / "error.log",
        maxBytes=10_000_000,
        backupCount=5
    )
    error_handler.setLevel(logging.ERROR)
    error_handler.setFormatter(console_format)
    logger.addHandler(error_handler)
    
    # JSON structured logs
    json_handler = RotatingFileHandler(
        log_dir / "app.json",
        maxBytes=50_000_000,
        backupCount=10
    )
    json_handler.setLevel(logging.INFO)
    json_handler.setFormatter(JSONFormatter())
    logger.addHandler(json_handler)
    
    # Performance logs
    perf_logger = logging.getLogger("performance")
    perf_handler = RotatingFileHandler(
        log_dir / "performance.log",
        maxBytes=10_000_000,
        backupCount=5
    )
    perf_handler.setLevel(logging.INFO)
    perf_handler.setFormatter(JSONFormatter())
    perf_logger.addHandler(perf_handler)
    perf_logger.propagate = False
    
    return logger

logger = setup_logging()

class LoggingContext:
    """Context manager for adding extra fields to logs."""
    
    def __init__(self, **kwargs):
        self.kwargs = kwargs
        self.old_factory = None
        
    def __enter__(self):
        self.old_factory = logging.getLogRecordFactory()
        def factory(*args, **kwargs):
            record = self.old_factory(*args, **kwargs)
            for key, value in self.kwargs.items():
                setattr(record, key, value)
            return record
        logging.setLogRecordFactory(factory)
        
    def __exit__(self, *args):
        logging.setLogRecordFactory(self.old_factory)