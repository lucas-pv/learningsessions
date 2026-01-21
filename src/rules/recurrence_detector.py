"""Detect transaction recurrence patterns."""

from dataclasses import dataclass
from datetime import datetime, timedelta
from typing import Optional
from collections import defaultdict
import pandas as pd
import logging

logger = logging.getLogger(__name__)


@dataclass
class RecurrencePattern:
    """Classification result for transaction recurrence."""
    recorrencia: str  # R1, R2, R3
    recorrencia_descricao: str
    confianca: float
    frequencia_estimada: Optional[str]  # "mensal", "semanal", "esporádico"
    razao: str


class RecurrenceDetector:
    """Detect recurrence patterns in transactions."""
    
    # Mínimo de ocorrências para considerar recorrente
    MIN_OCCURRENCES = 2
    
    # Tolerância de dias entre ocorrências (para considerar mesmo intervalo)
    TOLERANCE_DAYS = 5
    
    def __init__(self, df: pd.DataFrame):
        """
        Initialize detector with transaction DataFrame.
        
        Args:
            df: DataFrame com colunas 'posted_at', 'memo', 'amount', 'categoria'
        """
        self.df = df.copy()
        self.df['posted_at'] = pd.to_datetime(self.df['posted_at'])
        self.df = self.df.sort_values('posted_at')
    
    def detect_all(self) -> pd.DataFrame:
        """
        Detect recurrence for all transactions.
        
        Returns:
            DataFrame with added recurrence columns
        """
        recorrencia_list = []
        freq_list = []
        conf_list = []
        razao_list = []
        
        # Group by memo to find patterns
        memo_groups = self.df.groupby('memo').apply(list)
        
        # Build transaction signature to group similar transactions
        tx_signatures = defaultdict(list)
        
        for idx, row in self.df.iterrows():
            # Create signature: normalize memo, round amount for grouping
            sig = self._create_signature(row)
            tx_signatures[sig].append({
                'date': row['posted_at'],
                'amount': row['amount'],
                'index': idx
            })
        
        # Classify recurrence for each transaction
        classification = {}
        
        for sig, transactions in tx_signatures.items():
            # Sort by date
            transactions = sorted(transactions, key=lambda x: x['date'])
            
            # Detect pattern
            if len(transactions) >= self.MIN_OCCURRENCES:
                # Check if amounts are similar (R1) or variable (R2)
                amounts = [t['amount'] for t in transactions]
                amount_variance = self._calculate_variance(amounts)
                
                if amount_variance < 0.05:  # Less than 5% variance
                    recur = "R1"
                    desc = "Fixa recorrente"
                    freq = self._estimate_frequency(transactions)
                    conf = min(0.95, 0.70 + len(transactions) * 0.05)
                    reason = f"{len(transactions)} ocorrências com valor similar (~{freq})"
                else:
                    recur = "R2"
                    desc = "Variável recorrente"
                    freq = self._estimate_frequency(transactions)
                    conf = min(0.90, 0.65 + len(transactions) * 0.04)
                    reason = f"{len(transactions)} ocorrências com valores variáveis (~{freq})"
            else:
                # Única ocorrência ou muitas ocorrências diferentes
                recur = "R3"
                desc = "Pontual"
                freq = None
                conf = 0.85
                reason = f"Ocorrência isolada ou esporádica"
            
            # Store classification for all transactions with this signature
            classification[sig] = (recur, desc, freq, conf, reason)
        
        # Apply classification to dataframe
        for idx, row in self.df.iterrows():
            sig = self._create_signature(row)
            recur, desc, freq, conf, reason = classification[sig]
            
            recorrencia_list.append(recur)
            freq_list.append(freq if freq else "-")
            conf_list.append(conf)
            razao_list.append(reason)
        
        self.df['recorrencia'] = recorrencia_list
        self.df['frequencia_estimada'] = freq_list
        self.df['recorrencia_conf'] = conf_list
        self.df['recorrencia_razao'] = razao_list
        
        logger.info(f"Recurrence detection completed: {len(self.df)} transactions")
        logger.info(f"  R1 (Fixa): {len(self.df[self.df['recorrencia']=='R1'])}")
        logger.info(f"  R2 (Variável): {len(self.df[self.df['recorrencia']=='R2'])}")
        logger.info(f"  R3 (Pontual): {len(self.df[self.df['recorrencia']=='R3'])}")
        
        return self.df
    
    def _create_signature(self, row) -> str:
        """Create transaction signature for grouping similar transactions."""
        # Use memo + rounded category as signature
        # This groups similar recurring transactions together
        memo_normalized = str(row['memo']).upper().strip()
        
        # Remove date suffixes from memo (e.g., "PIX TRANSF LUCAS P30 12" -> "PIX TRANSF LUCAS P")
        # Keep only the meaningful part
        memo_base = self._extract_memo_base(memo_normalized)
        
        return memo_base
    
    def _extract_memo_base(self, memo: str) -> str:
        """Extract base memo pattern for grouping."""
        # Remove trailing dates/numbers at end
        # "VIVO FIXO 9277075998" -> "VIVO FIXO" (remove account number)
        # "PIX TRANSF LUCAS P30 12" -> "PIX TRANSF LUCAS P" (remove date)
        
        # For PIX: keep "PIX" part but remove names and dates
        if "PIX" in memo:
            # Extract just the PIX type
            if "PIX TRANSF" in memo:
                return "PIX TRANSF"
            elif "PIX QRS" in memo:
                return "PIX QRS"
            else:
                return "PIX"
        
        # For fixed transactions, keep the full description
        # VIVO, SPOTIFY, PRUDENTIAL, etc.
        for pattern in ["VIVO", "SPOTIFY", "GLOBO", "DISNEY", "PRUDENTIAL", 
                       "JUROS LIMITE", "IOF", "ELETROPAULO", "DEP DINHEIRO", 
                       "PAG TIT", "INT PAG", "PERS INFINIT", "BOLETO", "TED"]:
            if pattern in memo:
                return pattern
        
        # For other transactions, return full memo
        return memo
    
    def _calculate_variance(self, amounts: list) -> float:
        """Calculate coefficient of variation for amounts."""
        if len(amounts) < 2:
            return 0.0
        
        amounts = [abs(a) for a in amounts]  # Use absolute values
        avg = sum(amounts) / len(amounts)
        
        if avg == 0:
            return 0.0
        
        variance = sum((a - avg) ** 2 for a in amounts) / len(amounts)
        std_dev = variance ** 0.5
        cv = std_dev / avg
        
        return cv
    
    def _estimate_frequency(self, transactions: list) -> str:
        """Estimate recurrence frequency."""
        if len(transactions) < 2:
            return "único"
        
        dates = sorted([t['date'] for t in transactions])
        intervals = []
        
        for i in range(1, len(dates)):
            delta = (dates[i] - dates[i-1]).days
            intervals.append(delta)
        
        avg_interval = sum(intervals) / len(intervals)
        
        if avg_interval <= 7:
            return "semanal"
        elif avg_interval <= 14:
            return "quinzenal"
        elif avg_interval <= 32:
            return "mensal"
        elif avg_interval <= 100:
            return "trimestral"
        else:
            return "anual"


def classify_recurrence(df: pd.DataFrame) -> pd.DataFrame:
    """
    Main function to classify recurrence for all transactions.
    
    Args:
        df: DataFrame with transaction data
        
    Returns:
        DataFrame with added recurrence columns
    """
    detector = RecurrenceDetector(df)
    return detector.detect_all()
