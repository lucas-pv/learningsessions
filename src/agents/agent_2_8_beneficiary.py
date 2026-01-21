"""Agent 2.8 - Beneficiary Classification."""

import logging
import pandas as pd
from src.rules.beneficiary_detector import classify_all_beneficiary

logger = logging.getLogger(__name__)


def enrich_beneficiary(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich transactions with beneficiary classification.
    
    Args:
        df: DataFrame with controllability classification (output of Agent 2.7)
        
    Returns:
        DataFrame with added beneficiary columns:
        - beneficiario: B1, B2, B3, or B4
        - beneficiario_descricao: descriptive text
        - beneficiario_conf: confidence score
        - beneficiario_razao: reasoning
    """
    
    logger.info("👥 Agent 2.8: Starting beneficiary classification...")
    
    # Classify beneficiary
    result_dict = classify_all_beneficiary(df)
    
    # Add columns
    df['beneficiario'] = result_dict['beneficiario']
    df['beneficiario_descricao'] = result_dict['beneficiario_descricao']
    df['beneficiario_conf'] = result_dict['beneficiario_conf']
    df['beneficiario_razao'] = result_dict['beneficiario_razao']
    
    # Log distribution
    dist = df['beneficiario'].value_counts()
    logger.info("📊 Beneficiary distribution:")
    for benef, count in dist.items():
        pct = (count / len(df)) * 100
        logger.info(f"  {benef}: {count:3d} tx ({pct:5.1f}%)")
    
    # Log by category
    logger.info("📋 By category:")
    for cat in sorted(df['categoria'].unique()):
        subset = df[df['categoria'] == cat]
        b1 = len(subset[subset['beneficiario'] == 'B1'])
        b2 = len(subset[subset['beneficiario'] == 'B2'])
        b3 = len(subset[subset['beneficiario'] == 'B3'])
        b4 = len(subset[subset['beneficiario'] == 'B4'])
        logger.info(f"  {cat:20s}: B1={b1:2d} B2={b2:2d} B3={b3:2d} B4={b4:2d}")
    
    # Log confidence metrics
    mean_conf = df['beneficiario_conf'].mean()
    logger.info(f"✅ Average confidence: {mean_conf:.2f}")
    
    return df
