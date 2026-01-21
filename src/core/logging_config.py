"""Structured logging utilities for pipeline execution."""

import json
import logging
from pathlib import Path
from datetime import datetime
from typing import Any, Optional


class StructuredLogger:
    """Logger that emits JSON-formatted structured logs."""
    
    def __init__(self, name: str, log_dir: Optional[str] = None):
        self.name = name
        self.logger = logging.getLogger(name)
        
        # Set up file handler if log_dir specified
        if log_dir:
            log_path = Path(log_dir)
            log_path.mkdir(parents=True, exist_ok=True)
            handler = logging.FileHandler(log_path / f"{name}.jsonl")
            handler.setFormatter(logging.Formatter("%(message)s"))
            self.logger.addHandler(handler)
            self.logger.setLevel(logging.INFO)
    
    def _emit(self, level: str, message: str, run_id: Optional[str] = None, **context):
        """Emit structured log entry."""
        log_entry = {
            "timestamp": datetime.utcnow().isoformat(),
            "level": level,
            "logger": self.name,
            "message": message,
            "run_id": run_id,
            **context
        }
        self.logger.info(json.dumps(log_entry, ensure_ascii=False, default=str))
    
    def info(self, message: str, run_id: Optional[str] = None, **context):
        self._emit("INFO", message, run_id, **context)
    
    def warning(self, message: str, run_id: Optional[str] = None, **context):
        self._emit("WARNING", message, run_id, **context)
    
    def error(self, message: str, run_id: Optional[str] = None, **context):
        self._emit("ERROR", message, run_id, **context)
    
    def debug(self, message: str, run_id: Optional[str] = None, **context):
        self._emit("DEBUG", message, run_id, **context)


def create_logger(agent_name: str, log_dir: str = "data/logs") -> StructuredLogger:
    """Factory function to create a structured logger."""
    return StructuredLogger(agent_name, log_dir)
