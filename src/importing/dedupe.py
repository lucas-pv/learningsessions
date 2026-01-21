"""Transaction deduplication key generation."""

import hashlib
from datetime import datetime
from decimal import Decimal
from typing import Optional
import re


def normalize_for_dedupe(text: str | None) -> str:
    """
    Normalize description for deduplication.
    
    Simple v1: uppercase, trim, collapse spaces, remove repeated tokens.
    """
    if not text:
        return ""
    
    t = str(text).strip().upper()
    # Collapse multiple spaces
    t = re.sub(r"\s+", " ", t)
    # Remove repeated common tokens (simple heuristic)
    t = re.sub(r"\bPIX\s+PIX\b", "PIX", t)
    
    return t


def generate_dedupe_key(
    account_id: int,
    fitid: Optional[str],
    posted_at: datetime,
    amount: Decimal,
    description: Optional[str],
) -> str:
    """
    Generate a stable deduplication key for a transaction.
    
    Strategy:
    - If fitid exists and non-empty: hash(account_id + fitid)
    - Else: hash(account_id + posted_at + amount + normalized_description)
    
    Args:
        account_id: Database account ID
        fitid: OFX transaction ID (if available)
        posted_at: Transaction date
        amount: Transaction amount (Decimal)
        description: Transaction description
        
    Returns:
        Hex SHA256 hash as string
    """
    if fitid and fitid.strip():
        # Use FITID if available and stable
        composite = f"{account_id}:{fitid}".encode("utf-8")
    else:
        # Fallback: account + date + amount + normalized description
        norm_desc = normalize_for_dedupe(description)
        composite = f"{account_id}:{posted_at.isoformat()}:{amount}:{norm_desc}".encode("utf-8")
    
    return hashlib.sha256(composite).hexdigest()


class NormalizedTransaction:
    """Canonical transaction representation for storage."""
    
    def __init__(
        self,
        account_id: int,
        posted_at: datetime,
        amount: Decimal,
        description_raw: str,
        fitid: Optional[str] = None,
        checknum: Optional[str] = None,
        memo: Optional[str] = None,
    ):
        self.account_id = account_id
        self.posted_at = posted_at
        self.amount = amount
        self.description_raw = description_raw
        self.fitid = fitid
        self.checknum = checknum
        self.memo = memo
        self.type = "CREDIT" if amount > 0 else "DEBIT"
        self.dedupe_key = generate_dedupe_key(
            account_id, fitid, posted_at, amount, description_raw
        )
    
    def to_dict(self) -> dict:
        """Convert to dictionary for DB insertion."""
        return {
            "account_id": self.account_id,
            "posted_at": self.posted_at,
            "amount": self.amount,
            "type": self.type,
            "description_raw": self.description_raw,
            "memo": self.memo,
            "fitid": self.fitid,
            "checknum": self.checknum,
            "dedupe_key": self.dedupe_key,
        }
