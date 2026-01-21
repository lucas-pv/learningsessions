"""Data access and persistence layer."""

import logging
from datetime import datetime
from decimal import Decimal
from typing import Optional

from sqlalchemy import select, and_
from sqlalchemy.orm import Session

from src.storage.models import (
    Bank, Account, Transaction, SourceFile, ImportBatch,
    AccountTypeEnum, TransactionTypeEnum, ImportStatusEnum,
)
from src.importing.dedupe import NormalizedTransaction

logger = logging.getLogger(__name__)


class Repository:
    """Data access layer for persistence."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def get_or_create_bank(self, bank_code: str, bank_name: str = "Unknown") -> Bank:
        """Get or create a bank."""
        bank = self.session.query(Bank).filter_by(code=bank_code).first()
        if bank:
            return bank
        
        bank = Bank(code=bank_code, name=bank_name)
        self.session.add(bank)
        self.session.commit()
        logger.info(f"Created bank: {bank_code}")
        return bank
    
    def get_or_create_account(
        self,
        bank_id: int,
        account_number: str,
        account_type: str,
        currency: str = "BRL",
        name: Optional[str] = None,
    ) -> Account:
        """Get or create an account."""
        # Validate account_type enum
        try:
            acc_type_enum = AccountTypeEnum[account_type.upper()] if account_type else AccountTypeEnum.CHECKING
        except KeyError:
            acc_type_enum = AccountTypeEnum.OTHER
        
        account = self.session.query(Account).filter(
            and_(
                Account.bank_id == bank_id,
                Account.account_number == account_number,
            )
        ).first()
        
        if account:
            return account
        
        account = Account(
            bank_id=bank_id,
            account_number=account_number,
            account_type=acc_type_enum,
            currency=currency,
            name=name,
        )
        self.session.add(account)
        self.session.commit()
        logger.info(f"Created account: {bank_id}:{account_number}")
        return account
    
    def source_file_exists(self, sha256: str) -> bool:
        """Check if a source file has already been imported."""
        result = self.session.query(SourceFile).filter_by(sha256=sha256).first()
        return result is not None
    
    def create_source_file(
        self,
        batch_id: int,
        original_path: str,
        sha256: str,
        status: ImportStatusEnum,
        tx_count: int = 0,
        error_message: Optional[str] = None,
    ) -> SourceFile:
        """Create a source file record."""
        source_file = SourceFile(
            batch_id=batch_id,
            original_path=original_path,
            sha256=sha256,
            status=status,
            tx_count=tx_count,
            error_message=error_message,
        )
        self.session.add(source_file)
        self.session.commit()
        logger.info(f"Created source file record: {sha256}")
        return source_file
    
    def insert_or_skip_transactions(
        self,
        account_id: int,
        source_file_id: int,
        transactions: list[NormalizedTransaction],
    ) -> tuple[int, int]:
        """
        Insert transactions with dedupe.
        
        Returns:
            (inserted_count, skipped_count)
        """
        inserted = 0
        skipped = 0
        
        for tx in transactions:
            # Check if transaction already exists by dedupe_key
            existing = self.session.query(Transaction).filter_by(
                dedupe_key=tx.dedupe_key
            ).first()
            
            if existing:
                skipped += 1
                continue
            
            # Insert new transaction
            tx_record = Transaction(
                account_id=account_id,
                source_file_id=source_file_id,
                posted_at=tx.posted_at,
                amount=tx.amount,
                type=tx.type,
                description_raw=tx.description_raw,
                memo=tx.memo,
                fitid=tx.fitid,
                checknum=tx.checknum,
                dedupe_key=tx.dedupe_key,
            )
            self.session.add(tx_record)
            inserted += 1
        
        self.session.commit()
        logger.info(f"Inserted {inserted} transactions, skipped {skipped} (duplicates)")
        return inserted, skipped
    
    def create_import_batch(self, source: str = "CLI", notes: Optional[str] = None) -> ImportBatch:
        """Create a new import batch."""
        batch = ImportBatch(source=source, notes=notes)
        self.session.add(batch)
        self.session.commit()
        logger.info(f"Created import batch: {batch.id}")
        return batch
    
    def get_import_summary(self, batch_id: int) -> dict:
        """Get summary stats for an import batch."""
        source_files = self.session.query(SourceFile).filter_by(batch_id=batch_id).all()
        
        summary = {
            "batch_id": batch_id,
            "files_imported": 0,
            "files_skipped": 0,
            "files_failed": 0,
            "total_transactions": 0,
            "duplicate_transactions": 0,
        }
        
        for sf in source_files:
            if sf.status == ImportStatusEnum.IMPORTED:
                summary["files_imported"] += 1
            elif sf.status == ImportStatusEnum.SKIPPED:
                summary["files_skipped"] += 1
            elif sf.status == ImportStatusEnum.FAILED:
                summary["files_failed"] += 1
            
            summary["total_transactions"] += sf.tx_count
        
        return summary
