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
    subcategoria: Optional[str] = None
    natureza: Optional[str] = None
    recorrencia: Optional[str] = None
    essencialidade: Optional[str] = None
    impacto_futuro: Optional[str] = None
    grau_controle: Optional[str] = None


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
        # Se o valor contém |, tratar como alternativas (regex)
        if "|" in str(val):
            return re.search(str(val).upper(), t) is not None
        return str(val).upper() in t
    if mtype == "starts_with":
        return t.startswith(str(val).upper())
    if mtype == "regex":
        return re.search(str(val).upper(), t) is not None
    return False


def decide_category(text: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide category using priority-ordered rules.
    
    Rules with higher priority (larger number) are checked first.
    Default priority is 100 if not specified.
    """
    # Sort rules by priority (descending) - higher priority first
    category_rules = rules.get("category_rules") or []
    sorted_rules = sorted(
        category_rules,
        key=lambda r: r.get("priority", 100),
        reverse=True  # Higher priority first
    )
    
    for r in sorted_rules:
        if _match(text, r.get("match", {})):
            s = r.get("set", {})
            return RuleDecision(
                value=s.get("categoria", "Outros"),
                conf=float(s.get("conf", 0.0)),
                reason=s.get("reason", "rule"),
                rule_id=r.get("id", "unknown"),
                subcategoria=s.get("subcategoria"),
                natureza=s.get("natureza"),
                recorrencia=s.get("recorrencia"),
                essencialidade=s.get("essencialidade"),
                impacto_futuro=s.get("impacto_futuro"),
                grau_controle=s.get("grau_controle"),
            )
    return None


def decide_natureza(text: str, categoria: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide 'natureza' dimension for a transaction."""
    # Busca nas regras de categoria para extrair natureza
    for r in (rules.get("category_rules") or []):
        if r.get("set", {}).get("categoria") == categoria and _match(text, r.get("match", {})):
            natureza = r.get("set", {}).get("natureza")
            if natureza:
                return RuleDecision(
                    value=natureza,
                    conf=0.9,
                    reason=f"natureza from categoria rule: {r.get('id', 'unknown')}",
                    rule_id=r.get("id", "unknown"),
                )
    # Default
    return RuleDecision(
        value="Despesa",
        conf=0.0,
        reason="default natureza",
        rule_id="default",
    )


def decide_recorrencia(text: str, categoria: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide 'recorrencia' dimension for a transaction."""
    for r in (rules.get("category_rules") or []):
        if r.get("set", {}).get("categoria") == categoria and _match(text, r.get("match", {})):
            recorrencia = r.get("set", {}).get("recorrencia")
            if recorrencia:
                return RuleDecision(
                    value=recorrencia,
                    conf=0.9,
                    reason=f"recorrencia from categoria rule: {r.get('id', 'unknown')}",
                    rule_id=r.get("id", "unknown"),
                )
    # Default
    return RuleDecision(
        value="Variável previsível",
        conf=0.0,
        reason="default recorrencia",
        rule_id="default",
    )


def decide_essencialidade(text: str, categoria: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide 'essencialidade' dimension for a transaction."""
    for r in (rules.get("category_rules") or []):
        if r.get("set", {}).get("categoria") == categoria and _match(text, r.get("match", {})):
            essencialidade = r.get("set", {}).get("essencialidade")
            if essencialidade:
                return RuleDecision(
                    value=essencialidade,
                    conf=0.9,
                    reason=f"essencialidade from categoria rule: {r.get('id', 'unknown')}",
                    rule_id=r.get("id", "unknown"),
                )
    # Default based on categoria
    defaults = {
        "Moradia": "Essencial",
        "Alimentação": "Essencial",
        "Transporte": "Essencial",
        "Saúde": "Essencial",
        "Educação/Desenvolvimento": "Importante",
        "Lazer & Estilo de Vida": "Dispensável",
        "Consumo Pessoal": "Dispensável",
        "Família/Filhos": "Importante",
        "Financeiro": "Importante",
        "Investimentos": "Importante",
        "Dívidas": "Essencial",
    }
    default_value = defaults.get(categoria, "Importante")
    return RuleDecision(
        value=default_value,
        conf=0.5,
        reason=f"default essencialidade for categoria: {categoria}",
        rule_id="default",
    )


def decide_impacto_futuro(text: str, categoria: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide 'impacto_futuro' dimension for a transaction."""
    for r in (rules.get("category_rules") or []):
        if r.get("set", {}).get("categoria") == categoria and _match(text, r.get("match", {})):
            impacto = r.get("set", {}).get("impacto_futuro")
            if impacto:
                return RuleDecision(
                    value=impacto,
                    conf=0.9,
                    reason=f"impacto_futuro from categoria rule: {r.get('id', 'unknown')}",
                    rule_id=r.get("id", "unknown"),
                )
    # Default based on categoria
    defaults = {
        "Investimentos": "Constrói patrimônio",
        "Dívidas": "Corrói patrimônio",
        "Moradia": "Constrói patrimônio",
        "Educação/Desenvolvimento": "Constrói patrimônio",
    }
    default_value = defaults.get(categoria, "Mantém patrimônio")
    return RuleDecision(
        value=default_value,
        conf=0.5,
        reason=f"default impacto_futuro for categoria: {categoria}",
        rule_id="default",
    )


def decide_grau_controle(text: str, categoria: str, rules: Dict[str, Any]) -> Optional[RuleDecision]:
    """Decide 'grau_controle' dimension for a transaction."""
    for r in (rules.get("category_rules") or []):
        if r.get("set", {}).get("categoria") == categoria and _match(text, r.get("match", {})):
            controle = r.get("set", {}).get("grau_controle")
            if controle:
                return RuleDecision(
                    value=controle,
                    conf=0.9,
                    reason=f"grau_controle from categoria rule: {r.get('id', 'unknown')}",
                    rule_id=r.get("id", "unknown"),
                )
    # Default based on categoria
    defaults = {
        "Investimentos": "Total",
        "Lazer & Estilo de Vida": "Total",
        "Consumo Pessoal": "Total",
        "Dívidas": "Parcial",
        "Moradia": "Parcial",
        "Saúde": "Nenhum",
    }
    default_value = defaults.get(categoria, "Parcial")
    return RuleDecision(
        value=default_value,
        conf=0.5,
        reason=f"default grau_controle for categoria: {categoria}",
        rule_id="default",
    )

