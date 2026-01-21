"""Agent 2.6 - Recurrence Detection."""

import logging
import pandas as pd
from src.rules.recurrence_detector import classify_recurrence

logger = logging.getLogger(__name__)


def enrich_recurrence(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich transactions with recurrence classification.
    
    Args:
        df: DataFrame with classified transactions (output of Agent 2)
        
    Returns:
        DataFrame with added recurrence columns:
        - recorrencia: R1, R2, or R3
        - frequencia_estimada: mensal, semanal, trimestral, etc
        - recorrencia_conf: confidence score
        - recorrencia_razao: reasoning
    """
    
    logger.info("🔄 Agent 2.6: Starting recurrence detection...")
    
    # Classify recurrence
    df_enriched = classify_recurrence(df)
    
    # Log distribution
    dist = df_enriched['recorrencia'].value_counts()
    logger.info("📊 Recurrence distribution:")
    for recur, count in dist.items():
        pct = (count / len(df_enriched)) * 100
        logger.info(f"  {recur}: {count:3d} tx ({pct:5.1f}%)")
    
    # Log frequency distribution
    freq_dist = df_enriched['frequencia_estimada'].value_counts()
    logger.info("📅 Frequency distribution:")
    for freq, count in freq_dist.items():
        logger.info(f"  {freq}: {count:3d} tx")
    
    # Log confidence metrics
    mean_conf = df_enriched['recorrencia_conf'].mean()
    logger.info(f"✅ Average confidence: {mean_conf:.2f}")
    
    return df_enriched
