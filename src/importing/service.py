"""High-level orchestration for multi-file OFX imports."""

import hashlib
import logging
from pathlib import Path
from typing import Optional

from sqlalchemy import create_engine
from sqlalchemy.orm import Session

from src.storage.models import init_db, ImportStatusEnum
from src.storage.repo import Repository
from src.importing.normalizer import parse_ofx_file
from src.importing.dedupe import NormalizedTransaction

logger = logging.getLogger(__name__)


class ImportSummary:
    """Result of an import batch."""
    
    def __init__(self):
        self.batch_id: Optional[int] = None
        self.files_imported: int = 0
        self.files_skipped: int = 0
        self.files_failed: int = 0
        self.transactions_inserted: int = 0
        self.transactions_skipped: int = 0
        self.errors: list[str] = []
    
    def exit_code(self) -> int:
        """Return appropriate exit code."""
        return 2 if self.files_failed > 0 else 0


class ImportService:
    """Orchestrates multi-file OFX import process."""
    
    def __init__(self, db_url: str):
        self.db_url = db_url
        # Initialize database
        init_db(db_url)
        self.engine = create_engine(db_url)
    
    def import_files(
        self,
        ofx_paths: list[Path],
        on_duplicate: str = "skip",
    ) -> ImportSummary:
        """
        Import multiple OFX files.
        
        Args:
            ofx_paths: List of OFX file paths
            on_duplicate: "skip" | "reimport" | "fail"
            
        Returns:
            ImportSummary with statistics
        """
        summary = ImportSummary()
        
        # Create a session and repository
        Session = __import__("sqlalchemy.orm", fromlist=["sessionmaker"]).sessionmaker(bind=self.engine)
        session = Session()
        
        try:
            repo = Repository(session)
            
            # Create import batch
            batch = repo.create_import_batch(source="CLI")
            summary.batch_id = batch.id
            
            logger.info(f"Starting import batch {batch.id} for {len(ofx_paths)} file(s)")
            
            # Process each file
            for ofx_path in ofx_paths:
                self._import_single_file(repo, batch.id, ofx_path, on_duplicate, summary)
            
            logger.info(f"Batch {batch.id} completed: "
                       f"{summary.files_imported} imported, "
                       f"{summary.files_skipped} skipped, "
                       f"{summary.files_failed} failed")
        
        finally:
            session.close()
        
        return summary
    
    def _import_single_file(
        self,
        repo: Repository,
        batch_id: int,
        ofx_path: Path,
        on_duplicate: str,
        summary: ImportSummary,
    ) -> None:
        """Import a single OFX file."""
        try:
            logger.info(f"Processing {ofx_path}")
            
            # Compute SHA256
            sha256 = self._compute_sha256(ofx_path)
            
            # Check if already imported
            existing_source_file = repo.session.query(__import__("src.storage.models", fromlist=["SourceFile"]).SourceFile).filter_by(sha256=sha256).first()
            if existing_source_file:
                if on_duplicate == "skip":
                    logger.info(f"File already imported (skipping): {ofx_path}")
                    summary.files_skipped += 1
                    return
                elif on_duplicate == "fail":
                    raise RuntimeError(f"File already imported: {ofx_path}")
                # else: reimport (continue)
            
            # Create SourceFile record FIRST (before inserting transactions)
            source_file = repo.create_source_file(
                batch_id, str(ofx_path), sha256,
                ImportStatusEnum.IMPORTED,
                tx_count=0,
            )
            
            # Parse OFX
            parsed_ofx = parse_ofx_file(ofx_path)
            
            # Get or create bank
            bank = repo.get_or_create_bank(
                parsed_ofx.bank_code,
                bank_name=f"Bank {parsed_ofx.bank_code}"
            )
            
            # Get or create account
            account = repo.get_or_create_account(
                bank.id,
                parsed_ofx.account_number,
                parsed_ofx.account_type,
                name=parsed_ofx.account_name,
            )
            
            # Update transaction account_id and source_file_id
            for tx in parsed_ofx.transactions:
                tx.account_id = account.id
            
            # Insert transactions (with deduplication)
            inserted, skipped = repo.insert_or_skip_transactions(
                account.id,
                source_file_id=source_file.id,
                transactions=parsed_ofx.transactions,
            )
            
            # Update source file with actual count
            source_file.tx_count = inserted
            repo.session.commit()
            
            summary.files_imported += 1
            summary.transactions_inserted += inserted
            summary.transactions_skipped += skipped
            logger.info(f"✓ {ofx_path}: {inserted} inserted, {skipped} duplicates")
        
        except Exception as e:
            logger.error(f"✗ Failed to import {ofx_path}: {e}", exc_info=True)
            
            try:
                # Mark as failed in DB (only if SourceFile wasn't already created)
                sha256 = self._compute_sha256(ofx_path)
                existing = repo.session.query(__import__("src.storage.models", fromlist=["SourceFile"]).SourceFile).filter_by(sha256=sha256).first()
                if not existing:
                    repo.create_source_file(
                        batch_id, str(ofx_path), sha256,
                        ImportStatusEnum.FAILED,
                        error_message=str(e)[:1000],
                    )
            except:
                pass  # Double fault
            
            summary.files_failed += 1
            summary.errors.append(f"{ofx_path}: {str(e)}")
    
    @staticmethod
    def _compute_sha256(file_path: Path) -> str:
        """Compute SHA256 hash of a file."""
        sha256_hash = hashlib.sha256()
        with open(file_path, "rb") as f:
            for chunk in iter(lambda: f.read(4096), b""):
                sha256_hash.update(chunk)
        return sha256_hash.hexdigest()
