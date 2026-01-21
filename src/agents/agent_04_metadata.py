import pandas as pd
from src.core.logging_config import create_logger


def add_metadata_defaults(df: pd.DataFrame) -> pd.DataFrame:
    logger = create_logger("agent_04_metadata")
    out = df.copy()
    
    run_id = out["run_id"].iloc[0] if len(out) > 0 else "unknown"

    # regras mínimas consistentes com o que você comentou
    out["natureza"] = out["valor"].apply(lambda v: "Receita" if v > 0 else "Despesa")
    out["recorrencia"] = "Nao"
    out["controle"] = "Nao"
    out["destino"] = "Conta"

    out["meta_conf"] = 0.0
    out["flags"] = "DEFAULTS_APPLIED"
    
    receita_count = (out["natureza"] == "Receita").sum()
    despesa_count = (out["natureza"] == "Despesa").sum()
    
    logger.info(f"Added metadata to {len(out)} transactions", run_id=run_id,
                num_transactions=len(out), receitas=receita_count, despesas=despesa_count)
    
    return out
