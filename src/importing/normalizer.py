"""OFX parsing and normalization."""

from datetime import datetime
from decimal import Decimal
from pathlib import Path
from typing import Optional
import logging

from ofxparse import OfxParser

from src.importing.dedupe import NormalizedTransaction

logger = logging.getLogger(__name__)


class ParsedOFX:
    """Result of parsing an OFX file."""
    
    def __init__(
        self,
        bank_code: str,
        account_number: str,
        account_type: str,
        account_name: Optional[str],
        transactions: list[NormalizedTransaction],
    ):
        self.bank_code = bank_code
        self.account_number = account_number
        self.account_type = account_type
        self.account_name = account_name
        self.transactions = transactions


def parse_ofx_file(ofx_path: Path) -> ParsedOFX:
    """
    Parse OFX file and return normalized transactions.
    
    Handles variable OFX structures and extracts:
    - Bank code (from routing number or institution)
    - Account number and type
    - Transactions with posted_at, amount, description, FITID, memo
    
    Args:
        ofx_path: Path to .ofx file
        
    Returns:
        ParsedOFX with normalized data
        
    Raises:
        RuntimeError: If OFX structure is invalid or no transactions
    """
    try:
        with open(ofx_path, "rb") as f:
            ofx = OfxParser.parse(f)
    except Exception as e:
        raise RuntimeError(f"Failed to parse OFX: {e}") from e
    
    # Extract account and statement
    accounts = []
    if hasattr(ofx, "accounts") and ofx.accounts:
        accounts = ofx.accounts
    elif hasattr(ofx, "account"):
        accounts = [ofx.account]
    
    if not accounts:
        raise RuntimeError("No accounts found in OFX file")
    
    # Use first account (v1: single account per OFX)
    acc = accounts[0]
    statement = getattr(acc, "statement", None)
    if not statement:
        raise RuntimeError("No statement found in account")
    
    # Extract bank and account info
    bank_code = _extract_bank_code(acc)
    account_number = _extract_account_number(acc)
    account_type = _extract_account_type(acc)
    account_name = _extract_account_name(acc)
    
    # Parse transactions
    transactions = []
    for tx in statement.transactions:
        try:
            norm_tx = _normalize_transaction(tx)
            transactions.append(norm_tx)
        except Exception as e:
            logger.warning(f"Skipped transaction in {ofx_path}: {e}")
            continue
    
    logger.info(f"Parsed {len(transactions)} transactions from {ofx_path}")
    
    return ParsedOFX(
        bank_code=bank_code,
        account_number=account_number,
        account_type=account_type,
        account_name=account_name,
        transactions=transactions,
    )


def _extract_bank_code(account) -> str:
    """Extract bank code from OFX account."""
    # Try routing number (common in OFX)
    if hasattr(account, "routing_number") and account.routing_number:
        return str(account.routing_number)
    
    # Try institution code
    if hasattr(account, "institution") and hasattr(account.institution, "code"):
        return str(account.institution.code)
    
    # Fallback
    return "000000"


def _extract_account_number(account) -> str:
    """Extract account number from OFX account."""
    if hasattr(account, "number") and account.number:
        return str(account.number)
    if hasattr(account, "account_number") and account.account_number:
        return str(account.account_number)
    return "UNKNOWN"


def _extract_account_type(account) -> str:
    """Extract account type from OFX account."""
    if hasattr(account, "type"):
        acc_type = str(account.type).upper()
        if "CHECKING" in acc_type or "DEPOSIT" in acc_type:
            return "CHECKING"
        elif "SAVINGS" in acc_type:
            return "SAVINGS"
        elif "CREDITCARD" in acc_type or "CREDIT CARD" in acc_type:
            return "CREDITCARD"
    return "OTHER"


def _extract_account_name(account) -> Optional[str]:
    """Extract account name/description from OFX account."""
    if hasattr(account, "description") and account.description:
        return str(account.description)
    if hasattr(account, "name") and account.name:
        return str(account.name)
    return None


def _normalize_transaction(tx) -> NormalizedTransaction:
    """Normalize a single OFX transaction to canonical form."""
    # Extract date
    tx_date = tx.date
    if hasattr(tx_date, "date"):  # datetime object
        posted_at = datetime.combine(tx_date.date(), datetime.min.time())
    else:
        posted_at = tx_date if isinstance(tx_date, datetime) else datetime.fromisoformat(str(tx_date))
    
    # Extract amount
    amount = Decimal(str(tx.amount))
    
    # Extract description/memo
    description = getattr(tx, "memo", "") or getattr(tx, "payee", "") or ""
    memo = getattr(tx, "memo", None)
    
    # Extract OFX-specific fields
    fitid = getattr(tx, "id", None)
    checknum = getattr(tx, "checknum", None)
    
    return NormalizedTransaction(
        account_id=None,  # Will be set during storage
        posted_at=posted_at,
        amount=amount,
        description_raw=str(description),
        fitid=fitid,
        checknum=checknum,
        memo=memo,
    )
