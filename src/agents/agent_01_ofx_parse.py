from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import List
from uuid import uuid4
import unicodedata
import re

import pandas as pd
from ofxparse import OfxParser


@dataclass
class ParseResult:
    df: pd.DataFrame


def _remove_accents(text: str) -> str:
    """Remove diacritical marks from text."""
    nfkd = unicodedata.normalize("NFKD", text)
    return "".join([c for c in nfkd if not unicodedata.combining(c)])


def _expand_abbreviations(text: str) -> str:
    """Expand common abbreviations to normalize variations."""
    abbrev = {
        r"\bTLCOM\b": "TELECOM",
        r"\bTELEFON\b": "TELEFONE",
        r"\bBCO\b": "BANCO",
        r"\bCTA\b": "CONTA",
        r"\bTRF\b": "TRANSFERENCIA",
        r"\bPIX\s+QRS\b": "PIX_QRS",
        r"\bPIX\s+TRANSF\b": "PIX_TRANSF",
        r"\bDA\s+": "DA_",
        r"\bDO\s+": "DO_",
    }
    result = text
    for pattern, replacement in abbrev.items():
        result = re.sub(pattern, replacement, result)
    return result


def _norm_desc(text: str) -> str:
    """Comprehensive text normalization for description matching."""
    if text is None:
        return ""
    
    # Strip and collapse whitespace
    t = " ".join(str(text).strip().split())
    
    # Convert to uppercase
    t = t.upper()
    
    # Remove accents (BANCO ITAÚ -> BANCO ITAU)
    t = _remove_accents(t)
    
    # Expand abbreviations (DA VIVO -> DA_VIVO)
    t = _expand_abbreviations(t)
    
    # Remove special characters but keep spaces
    t = re.sub(r"[^A-Z0-9\s_\-]", "", t)
    
    # Collapse multiple spaces again
    t = " ".join(t.split())
    
    return t


def parse_ofx_to_base_table(ofx_path: str, run_id: str) -> ParseResult:
    """
    Entrada: arquivo OFX
    Saída: DataFrame com colunas:
      run_id, row_id, data, descricao_original, descricao_norm, valor
    """
    from src.core.logging_config import create_logger
    logger = create_logger("agent_01_parse")
    
    logger.info(f"Parsing OFX file", run_id=run_id, ofx_path=ofx_path)
    
    with open(ofx_path, "rb") as f:
        ofx = OfxParser.parse(f)

    rows: List[dict] = []

    # Pega todas as contas/statement disponíveis
    # (varia por OFX; isso cobre os casos mais comuns)
    accounts = []
    if hasattr(ofx, "accounts") and ofx.accounts:
        accounts = ofx.accounts
    elif hasattr(ofx, "account"):
        accounts = [ofx.account]

    for acc in accounts:
        statement = getattr(acc, "statement", None)
        if statement is None:
            continue

        for tx in statement.transactions:
            # tx.date costuma ser datetime
            tx_date: date = tx.date.date() if hasattr(tx.date, "date") else tx.date
            desc = getattr(tx, "memo", "") or getattr(tx, "payee", "") or ""
            amount = float(tx.amount)

            rows.append(
                {
                    "run_id": run_id,
                    "row_id": str(uuid4()),
                    "data": tx_date.isoformat(),
                    "descricao_original": desc,
                    "descricao_norm": _norm_desc(desc),
                    "valor": amount,
                }
            )

    df = pd.DataFrame(rows)
    logger.info(f"Parsed {len(df)} transactions from OFX", run_id=run_id, 
                num_accounts=len(accounts), num_transactions=len(df))
    return ParseResult(df=df)