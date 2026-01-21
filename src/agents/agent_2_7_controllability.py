"""Agent 2.7 - Controllability Classification."""

import logging
import pandas as pd
from src.rules.controllability_mapper import classify_all_controllability

logger = logging.getLogger(__name__)


def enrich_controllability(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich transactions with controllability classification.
    
    Args:
        df: DataFrame with recurrence classification (output of Agent 2.6)
        
    Returns:
        DataFrame with added controllability columns:
        - controllability: G1, G2, or G3
        - controllability_descricao: descriptive text
        - controllability_conf: confidence score
        - controllability_razao: reasoning
    """
    
    logger.info("💰 Agent 2.7: Starting controllability classification...")
    
    # Classify controllability
    result_dict = classify_all_controllability(df)
    
    # Add columns
    df['controllability'] = result_dict['controllability']
    df['controllability_descricao'] = result_dict['controllability_descricao']
    df['controllability_conf'] = result_dict['controllability_conf']
    df['controllability_razao'] = result_dict['controllability_razao']
    
    # Log distribution
    dist = df['controllability'].value_counts()
    logger.info("📊 Controllability distribution:")
    for control, count in dist.items():
        pct = (count / len(df)) * 100
        logger.info(f"  {control}: {count:3d} tx ({pct:5.1f}%)")
    
    # Log by category
    logger.info("📋 By category:")
    for cat in sorted(df['categoria'].unique()):
        subset = df[df['categoria'] == cat]
        g1 = len(subset[subset['controllability'] == 'G1'])
        g2 = len(subset[subset['controllability'] == 'G2'])
        g3 = len(subset[subset['controllability'] == 'G3'])
        logger.info(f"  {cat:20s}: G1={g1:2d} G2={g2:2d} G3={g3:2d}")
    
    # Log confidence metrics
    mean_conf = df['controllability_conf'].mean()
    logger.info(f"✅ Average confidence: {mean_conf:.2f}")
    
    return df
