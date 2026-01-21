"""Pipeline configuration."""

from dataclasses import dataclass
from pathlib import Path
from typing import Optional, List

from src.importing.scanner import resolve_input_paths, ScannerError


@dataclass
class PipelineConfig:
    """Configuration for pipeline execution."""
    
    input_files: List[Path]
    db_url: str
    on_duplicate: str = "skip"  # skip | reimport | fail
    
    @staticmethod
    def from_cli_args(
        input_args: Optional[List[str]] = None,
        input_dir: Optional[str] = None,
        recursive: bool = False,
        on_duplicate: str = "skip",
        db_url: str = "sqlite:///data/finance.db",
    ) -> "PipelineConfig":
        """
        Create config from CLI arguments.
        
        Args:
            input_args: List of file paths or glob patterns
            input_dir: Directory to scan
            recursive: Scan subdirectories
            on_duplicate: Deduplication strategy
            db_url: Database connection URL
            
        Returns:
            PipelineConfig
            
        Raises:
            ScannerError: If input validation fails
        """
        try:
            input_files = resolve_input_paths(input_args, input_dir, recursive)
        except ScannerError as e:
            raise ValueError(f"Input validation failed: {e}") from e
        
        if on_duplicate not in ("skip", "reimport", "fail"):
            raise ValueError(f"Invalid --on-duplicate: {on_duplicate}")
        
        return PipelineConfig(
            input_files=input_files,
            db_url=db_url,
            on_duplicate=on_duplicate,
        )
