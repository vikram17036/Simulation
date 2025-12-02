"""Structured JSON Logging Setup."""

import json
import logging
import sys
import os
from datetime import datetime
from pathlib import Path
from typing import Any, Dict, Optional
from logging.handlers import RotatingFileHandler

from app.models.schemas import LogEntry


class StructuredLogger:
    """Structured logger that uses Pydantic models."""
    
    def __init__(self, name: str = "property_agent"):
        """Initialize structured logger."""
        self.logger = logging.getLogger(name)
        self.logger.setLevel(logging.INFO)
        
        # Remove existing handlers
        self.logger.handlers.clear()
        
        # Get log file path from environment or use default
        log_dir = Path(os.getenv("LOG_DIR", "./logs"))
        log_dir.mkdir(exist_ok=True)
        
        log_file = log_dir / os.getenv("LOG_FILE", "property_agent.log")
        
        # Create console handler with JSON formatter
        console_handler = logging.StreamHandler(sys.stdout)
        console_handler.setFormatter(JSONFormatter())
        self.logger.addHandler(console_handler)
        
        # Create file handler with rotating logs (max 10MB, keep 5 backups)
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=10 * 1024 * 1024,  # 10MB
            backupCount=5,
            encoding='utf-8'
        )
        file_handler.setFormatter(JSONFormatter())
        self.logger.addHandler(file_handler)
        
        self._log_entries: list[LogEntry] = []
        self.log_file_path = log_file
    
    def info(self, node: str, message: str, data: Optional[Dict[str, Any]] = None) -> LogEntry:
        """Log info message."""
        log_entry = LogEntry(
            level="INFO",
            node=node,
            message=message,
            data=data or {}
        )
        self._log_entries.append(log_entry)
        self.logger.info(
            log_entry.model_dump_json(exclude_none=True)
        )
        return log_entry
    
    def warning(self, node: str, message: str, data: Optional[Dict[str, Any]] = None) -> LogEntry:
        """Log warning message."""
        log_entry = LogEntry(
            level="WARNING",
            node=node,
            message=message,
            data=data or {}
        )
        self._log_entries.append(log_entry)
        self.logger.warning(
            log_entry.model_dump_json(exclude_none=True)
        )
        return log_entry
    
    def error(self, node: str, message: str, data: Optional[Dict[str, Any]] = None) -> LogEntry:
        """Log error message."""
        log_entry = LogEntry(
            level="ERROR",
            node=node,
            message=message,
            data=data or {}
        )
        self._log_entries.append(log_entry)
        self.logger.error(
            log_entry.model_dump_json(exclude_none=True)
        )
        return log_entry
    
    def get_logs(self) -> list[LogEntry]:
        """Get all log entries."""
        return self._log_entries.copy()
    
    def clear_logs(self) -> None:
        """Clear log entries."""
        self._log_entries.clear()


class JSONFormatter(logging.Formatter):
    """JSON formatter for structured logging."""
    
    def format(self, record: logging.LogRecord) -> str:
        """Format log record as JSON."""
        log_data = {
            "timestamp": datetime.now().isoformat(),
            "level": record.levelname,
            "message": record.getMessage(),
            "module": record.module,
            "function": record.funcName,
            "line": record.lineno
        }
        
        # Add extra fields if present
        if hasattr(record, "extra_data"):
            log_data.update(record.extra_data)
        
        return json.dumps(log_data)


# Global logger instance
logger = StructuredLogger()

