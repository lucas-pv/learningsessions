from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Dict, Optional
import re
import yaml


@dataclass
class RuleDecision:
    value: str
    conf: float
    reason: str
    rule_id: str


@dataclass
class RulesMetadata:
    version: str
    effective_date: str
    description: str = ""


def load_rules(path: str) -> Dict[str, Any]:
    with open(path, "r", encoding="utf-8") as f:
        return yaml.safe_load(f) or {}


def get_rules_metadata(path: str) -> RulesMetadata:
    """Extract metadata from rules file."""
    rules = load_rules(path)
    meta = rules.get("metadata", {})
    return RulesMetadata(
        version=meta.get("version", "unknown"),
        effective_date=meta.get("effective_date", "unknown"),
        description=meta.get("description", ""),
    )


def _match(text: str, match_spec: Dict[str, Any]) -> bool:
    t = (text or "").upper()
    mtype = (match_spec.get("type") or "").lower()
    val = match_spec.get("value") or ""

    if mtype == "contains":
        return str(val).upper() in t
    if mtype == "starts_with":
        return t.startswith(str(val).upper())
    if mtype == "regex":
        return re.search(val, t) is not None
    return False


def decide_category(text: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    for r in (rules.get("category_rules") or []):
        if _match(text, r.get("match", {})):
            s = r.get("set", {})
            return RuleDecision(
                value=s.get("categoria", "Outros"),
                conf=float(s.get("conf", 0.0)),
                reason=s.get("reason", "rule"),
                rule_id=r.get("id", "unknown"),
            )
    return None

