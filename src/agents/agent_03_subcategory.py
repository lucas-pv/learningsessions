import pandas as pd
from src.rules.rule_engine import load_rules, RuleDecision
from src.core.logging_config import create_logger

SUBCATEGORY_RULES_PATH = "data/kb/subcategory_rules.yaml"


def decide_subcategory(text: str, parent_categoria: str, rules: dict) -> RuleDecision:
    """Find matching subcategory rule based on normalized description and parent category."""
    for r in (rules.get("subcategory_rules") or []):
        # Only apply rules that match the parent category
        if r.get("parent_categoria") != parent_categoria:
            continue
        
        # Check if description matches this rule
        match_spec = r.get("match", {})
        t = (text or "").upper()
        mtype = (match_spec.get("type") or "").lower()
        val = match_spec.get("value") or ""
        
        matched = False
        if mtype == "contains":
            matched = str(val).upper() in t
        elif mtype == "starts_with":
            matched = t.startswith(str(val).upper())
        elif mtype == "regex":
            import re
            matched = re.search(val, t) is not None
        
        if matched:
            s = r.get("set", {})
            return RuleDecision(
                value=s.get("subcategoria", "Outros"),
                conf=float(s.get("conf", 0.0)),
                reason=s.get("reason", "rule"),
                rule_id=r.get("id", "unknown"),
            )
    
    # No subcategory rule matched
    return None


def add_subcategory_defaults(df: pd.DataFrame) -> pd.DataFrame:
    """Add subcategory classification using rule engine."""
    logger = create_logger("agent_03_subcategory")
    rules = load_rules(SUBCATEGORY_RULES_PATH)
    out = df.copy()
    
    run_id = out["run_id"].iloc[0] if len(out) > 0 else "unknown"
    
    subcats, confs, reasons = [], [], []
    rule_matches = {}
    
    for idx, row in out.iterrows():
        desc = row.get("descricao_norm", "")
        parent_cat = row.get("categoria", "Outros")
        
        decision = decide_subcategory(desc, parent_cat, rules)
        if decision:
            subcats.append(decision.value)
            confs.append(decision.conf)
            reasons.append(decision.reason)
            rule_matches[decision.rule_id] = rule_matches.get(decision.rule_id, 0) + 1
        else:
            subcats.append("Outros")
            confs.append(0.0)
            reasons.append(f"default (no rule match for parent '{parent_cat}')")
    
    out["subcategoria"] = subcats
    out["subcategoria_conf"] = confs
    out["subcategoria_reason"] = reasons
    
    logger.info(f"Added subcategories to {len(out)} transactions", run_id=run_id,
                num_transactions=len(out), rule_matches=rule_matches)
    
    return out
