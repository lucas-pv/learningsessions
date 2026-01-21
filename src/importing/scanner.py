"""Path scanning and resolution for OFX files."""

from pathlib import Path
from typing import List, Set
import logging

logger = logging.getLogger(__name__)


class ScannerError(Exception):
    """Scanner validation error."""
    pass


def resolve_input_paths(
    input_files: List[str] | None = None,
    input_dir: str | None = None,
    recursive: bool = False,
) -> List[Path]:
    """
    Resolve and validate input paths from CLI arguments.
    
    Args:
        input_files: List of file paths or glob patterns
        input_dir: Directory to scan for .ofx files
        recursive: Whether to scan subdirectories
        
    Returns:
        Sorted list of valid .ofx file paths
        
    Raises:
        ScannerError: If no files found or validation fails
    """
    resolved: Set[Path] = set()

    # Process explicit files
    if input_files:
        for pattern in input_files:
            path = Path(pattern)
            
            # Treat as glob pattern if contains wildcards
            if "*" in pattern or "?" in pattern:
                matches = list(Path(".").glob(pattern))
                if not matches:
                    logger.warning(f"Glob pattern '{pattern}' matched no files")
                for match in matches:
                    resolved.add(match)
            else:
                # Direct file path
                if not path.exists():
                    raise ScannerError(f"File not found: {path}")
                if not path.is_file():
                    raise ScannerError(f"Not a file: {path}")
                resolved.add(path)

    # Process directory scan
    if input_dir:
        dir_path = Path(input_dir)
        if not dir_path.exists():
            raise ScannerError(f"Directory not found: {dir_path}")
        if not dir_path.is_dir():
            raise ScannerError(f"Not a directory: {dir_path}")
        
        pattern = "**/*.ofx" if recursive else "*.ofx"
        matches = list(dir_path.glob(pattern))
        logger.info(f"Found {len(matches)} .ofx files in {dir_path} (recursive={recursive})")
        resolved.update(matches)

    if not resolved:
        raise ScannerError("No .ofx files found. Check --input and/or --input-dir.")

    # Validate all files
    for file_path in resolved:
        if not file_path.suffix.lower() == ".ofx":
            raise ScannerError(f"File must have .ofx extension: {file_path}")
        if not file_path.is_file():
            raise ScannerError(f"File is not readable: {file_path}")
        if not file_path.stat().st_size > 0:
            logger.warning(f"Empty file: {file_path}")

    # Return sorted for stable ordering
    return sorted(list(resolved))
