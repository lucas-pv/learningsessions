"""Agent 2.5: Enrich transactions with ControlTower taxonomy."""

import pandas as pd
from src.rules.controlltower_mapper import map_to_controlltower
from src.core.logging_config import create_logger

logger = create_logger("agent_2_5_controlltower")


def enrich_controlltower(df: pd.DataFrame) -> pd.DataFrame:
    """
    Enrich transaction data with ControlTower taxonomy.
    
    Args:
        df: DataFrame with classified transactions (must have 'categoria' and 'confianca' columns)
        
    Returns:
        DataFrame with added ControlTower columns:
        - controlltower: Main dimension (C1-C5, C9)
        - subcategoria: Sub-dimension (e.g., C1.3, C2.2)
        - subcategoria_descricao: Human-readable subcategory
        - controlltower_conf: Confidence of ControlTower mapping
    """
    
    out = df.copy()
    
    if len(out) == 0:
        logger.warning("Empty DataFrame provided")
        return out
    
    controlltower_list = []
    subcategoria_list = []
    subcategoria_desc_list = []
    ct_conf_list = []
    
    run_id = out["run_id"].iloc[0] if len(out) > 0 else "unknown"
    
    logger.info(f"Enriching {len(out)} transactions with ControlTower taxonomy")
    
    for idx, row in out.iterrows():
        categoria = row.get("categoria", "Outros")
        memo = row.get("descricao_original", "")
        conf = row.get("confianca", 0.80)
        
        # Map to ControlTower
        ct_class = map_to_controlltower(categoria, memo, conf)
        
        controlltower_list.append(ct_class.controlltower)
        subcategoria_list.append(ct_class.subcategoria)
        subcategoria_desc_list.append(ct_class.subcategoria_descricao)
        ct_conf_list.append(ct_class.conf)
    
    out["controlltower"] = controlltower_list
    out["subcategoria_controlltower"] = subcategoria_list
    out["subcategoria_descricao"] = subcategoria_desc_list
    out["controlltower_conf"] = ct_conf_list
    
    # Logging
    ct_dist = pd.Series(controlltower_list).value_counts()
    logger.info(f"ControlTower distribution:")
    for ct, count in ct_dist.items():
        logger.info(f"  {ct}: {count} transactions")
    
    return out
