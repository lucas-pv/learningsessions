import pandas as pd
from src.rules.rule_engine import load_rules, decide_category
from src.core.logging_config import create_logger

RULES_PATH = "data/kb/rules.yaml"


def classify_category(df: pd.DataFrame) -> pd.DataFrame:
    """
    Agent 02: Classifica apenas CATEGORIA e SUBCATEGORIA.
    As outras 5 dimensões são classificadas por agentes dedicados (03-07).
    """
    logger = create_logger("agent_02_category")
    rules = load_rules(RULES_PATH)
    out = df.copy()
    
    run_id = out["run_id"].iloc[0] if len(out) > 0 else "unknown"

    # Colunas para armazenar apenas categoria e subcategoria
    cats, confs, reasons = [], [], []
    subcats = []
    rule_matches = {}

    for desc in out["descricao_norm"].fillna(""):
        decision = decide_category(desc, rules)
        if decision:
            cats.append(decision.value)
            confs.append(decision.conf)
            reasons.append(decision.reason)
            subcats.append(decision.subcategoria or "")
            rule_matches[decision.rule_id] = rule_matches.get(decision.rule_id, 0) + 1
        else:
            cats.append("Outros")
            confs.append(0.0)
            reasons.append("default (no rule match)")
            subcats.append("")

    out["categoria"] = cats
    out["categoria_conf"] = confs
    out["categoria_reason"] = reasons
    out["subcategoria"] = subcats
    
    logger.info(f"Agent 02 classified {len(out)} transactions (categoria + subcategoria)", 
                run_id=run_id,
                num_transactions=len(out), 
                rule_matches=rule_matches)
    
    return out
