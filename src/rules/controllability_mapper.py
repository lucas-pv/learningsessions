"""Detect transaction controllability patterns."""

from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class ControllabilityClassification:
    """Classification result for transaction controllability."""
    controllability: str  # G1, G2, G3
    controllability_descricao: str
    confianca: float
    razao: str


# Mapping base: categoria simples → controllability
CATEGORY_CONTROLLABILITY_MAPPING = {
    # G1: Não controlável (obrigatório, sem opção de evitar)
    "Impostos": {
        "controllability": "G1",
        "descricao": "Não controlável",
        "definicao": "Impostos e taxas obrigatórias",
        "base_conf": 0.95
    },
    "Taxas Bancárias": {
        "controllability": "G1",
        "descricao": "Não controlável",
        "definicao": "Taxas e serviços do banco",
        "base_conf": 0.90
    },
    
    # G2: Parcialmente controlável (necessário mas com opção de reduzir/otimizar)
    "Contas Fixas": {
        "controllability": "G2",
        "descricao": "Parcialmente controlável",
        "definicao": "Serviços essenciais com possibilidade de otimização",
        "base_conf": 0.85
    },
    "Seguros": {
        "controllability": "G2",
        "descricao": "Parcialmente controlável",
        "definicao": "Seguros obrigatórios ou essenciais",
        "base_conf": 0.85
    },
    
    # G3: Totalmente controlável (discricionário, pode evitar ou reduzir)
    "Lazer": {
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "definicao": "Entretenimento e lazer",
        "base_conf": 0.95
    },
    "Receitas": {
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "definicao": "Entradas financeiras",
        "base_conf": 0.90
    },
    "Transferências": {
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "definicao": "Transferências e PIX",
        "base_conf": 0.90
    },
    "Pagamentos": {
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "definicao": "Pagamentos e transferências",
        "base_conf": 0.88
    },
    "Cartão de Crédito": {
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "definicao": "Transações com cartão de crédito",
        "base_conf": 0.88
    },
}

# Refinement rules: override base mapping based on memo patterns
REFINEMENT_RULES = [
    # G1: Enforce non-controllable for specific patterns
    {
        "pattern": "IPVA|LICENCIAMENTO|MULTA",
        "controllability": "G1",
        "descricao": "Não controlável",
        "razao": "Obrigações legais",
        "conf_boost": 0.05
    },
    {
        "pattern": "IOF|TARIFA|JUROS LIMITE",
        "controllability": "G1",
        "descricao": "Não controlável",
        "razao": "Custo obrigatório do serviço",
        "conf_boost": 0.05
    },
    
    # G2: Partially controllable optimizations
    {
        "pattern": "VIVO|ELETROPAULO|OI FIXO|INTERNET",
        "controllability": "G2",
        "descricao": "Parcialmente controlável",
        "razao": "Possibilidade de mudar plano/fornecedor",
        "conf_boost": 0.03
    },
    {
        "pattern": "PRUDENTIAL|SEGUROS",
        "controllability": "G2",
        "descricao": "Parcialmente controlável",
        "razao": "Possibilidade de mudar cobertura ou fornecedor",
        "conf_boost": 0.03
    },
    
    # G3: Fully controllable discretionary
    {
        "pattern": "SPOTIFY|DISNEY|GLOBO|PRIME|STREAMING",
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "razao": "Assinatura discricionária",
        "conf_boost": 0.05
    },
    {
        "pattern": "PIX|TED|TRANSF",
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "razao": "Transferência discricionária",
        "conf_boost": 0.03
    },
    {
        "pattern": "PAG TIT|BOLETO",
        "controllability": "G3",
        "descricao": "Totalmente controlável",
        "razao": "Pagamento discricionário",
        "conf_boost": 0.02
    },
]


def classify_controllability(
    categoria_simples: str,
    memo: str,
    recorrencia: str,
    conf_base: float = 0.80
) -> ControllabilityClassification:
    """
    Classify transaction controllability.
    
    Args:
        categoria_simples: Simple category
        memo: Transaction memo
        recorrencia: R1, R2, or R3
        conf_base: Base confidence score
        
    Returns:
        ControllabilityClassification with G1, G2, or G3
    """
    import re
    
    # Start with base mapping from category
    if categoria_simples in CATEGORY_CONTROLLABILITY_MAPPING:
        base_map = CATEGORY_CONTROLLABILITY_MAPPING[categoria_simples]
        controllability = base_map["controllability"]
        descricao = base_map["descricao"]
        base_conf = base_map["base_conf"]
        razao = f"Categoria: {categoria_simples}"
    else:
        # Default: assume partially controllable for unknown categories
        controllability = "G2"
        descricao = "Parcialmente controlável"
        base_conf = 0.70
        razao = "Categoria desconhecida (padrão)"
    
    # Apply refinement rules based on memo pattern
    memo_upper = str(memo).upper()
    
    for rule in REFINEMENT_RULES:
        if re.search(rule["pattern"], memo_upper):
            controllability = rule["controllability"]
            descricao = rule["descricao"]
            base_conf = min(0.95, base_conf + rule["conf_boost"])
            razao = rule["razao"]
            break
    
    # Confidence adjustment based on recurrence
    # R1 (fixed) → more controllable (can change plan)
    # R3 (sporadic) → less controllable (unpredictable)
    if recorrencia == "R1":
        base_conf = min(0.95, base_conf + 0.05)
        razao += f" (R1: fixa, maior controle)"
    elif recorrencia == "R3":
        base_conf = max(0.70, base_conf - 0.05)
        razao += f" (R3: esporádica, menor controle)"
    
    return ControllabilityClassification(
        controllability=controllability,
        controllability_descricao=descricao,
        confianca=min(0.95, base_conf),
        razao=razao
    )


def classify_all_controllability(df) -> dict:
    """
    Classify controllability for DataFrame.
    
    Args:
        df: DataFrame with 'categoria', 'memo', 'recorrencia' columns
        
    Returns:
        Dict with controllability classifications
    """
    import pandas as pd
    
    controllability_list = []
    descricao_list = []
    conf_list = []
    razao_list = []
    
    for _, row in df.iterrows():
        categoria = row.get('categoria', 'Outros')
        memo = row.get('memo', '')
        recorrencia = row.get('recorrencia', 'R2')
        
        result = classify_controllability(categoria, memo, recorrencia)
        
        controllability_list.append(result.controllability)
        descricao_list.append(result.controllability_descricao)
        conf_list.append(result.confianca)
        razao_list.append(result.razao)
    
    return {
        'controllability': controllability_list,
        'controllability_descricao': descricao_list,
        'controllability_conf': conf_list,
        'controllability_razao': razao_list,
    }
