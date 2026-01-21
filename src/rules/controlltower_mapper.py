"""ControlTower taxonomy mapping for transaction classification."""

import re
from dataclasses import dataclass
from typing import Optional
import logging

logger = logging.getLogger(__name__)


@dataclass
class ControlTowerClass:
    """Classification result with ControlTower dimensions."""
    categoria_simples: str
    controlltower: str
    subcategoria: str
    subcategoria_descricao: str
    definicao: str
    conf: float = 0.85


# Mapeamento base entre categoria simples e ControlTower
CATEGORY_MAPPING = {
    "Receitas": {
        "controlltower": "C1",
        "subcategoria": "C1.3",
        "subcategoria_descricao": "Outras Rendas",
        "definicao": "Entradas financeiras não recorrentes ou não classificadas"
    },
    "Contas Fixas": {
        "controlltower": "C2",
        "subcategoria": "C2.2",
        "subcategoria_descricao": "Telecom/Energia",
        "definicao": "Custos necessários para manter a vida operacional"
    },
    "Lazer": {
        "controlltower": "C3",
        "subcategoria": "C3.5",
        "subcategoria_descricao": "Lazer e Entretenimento",
        "definicao": "Custos de estilo de vida e escolha"
    },
    "Taxas Bancárias": {
        "controlltower": "C4",
        "subcategoria": "C4.1",
        "subcategoria_descricao": "Taxas e Tarifas Bancárias",
        "definicao": "Custos financeiros e obrigações"
    },
    "Seguros": {
        "controlltower": "C4",
        "subcategoria": "C4.4",
        "subcategoria_descricao": "Seguros",
        "definicao": "Custos financeiros e obrigações"
    },
    "Cartão de Crédito": {
        "controlltower": "C4",
        "subcategoria": "C4.2",
        "subcategoria_descricao": "Juros e Encargos de Crédito",
        "definicao": "Custos financeiros e obrigações"
    },
    "Pagamentos": {
        "controlltower": "C4",
        "subcategoria": "C4.3",
        "subcategoria_descricao": "Pagamentos e Liquidações",
        "definicao": "Custos financeiros e obrigações"
    },
    "Impostos": {
        "controlltower": "C4",
        "subcategoria": "C4.6",
        "subcategoria_descricao": "Impostos e Taxas Governamentais",
        "definicao": "Custos financeiros e obrigações"
    },
    "Transferências": {
        "controlltower": "C1",
        "subcategoria": "C1.3",
        "subcategoria_descricao": "Outras Rendas (PIX/TED)",
        "definicao": "Entradas financeiras não recorrentes"
    }
}

# Refinement rules: melhorar subcategoria conforme memo
REFINEMENT_RULES = [
    ("VIVO", "C2.2", "Telecom"),
    ("ELETROPAULO|ENERGIA", "C2.3", "Energia"),
    ("SPOTIFY|NETFLIX|GLOBO|DISNEY", "C3.5", "Streaming e Entretenimento"),
    ("PRUDENTIAL", "C4.4", "Seguros"),
    ("PAG TIT|INT PAG", "C4.3", "Pagamento de Títulos"),
    ("PERS INFINIT", "C4.2", "Fatura de Cartão de Crédito"),
    ("IOF|JUROS LIMITE", "C4.1", "Taxas e Juros Bancários"),
    ("DEP|DEPOSITO", "C1.3", "Depósitos (Receita)"),
    ("MULTA|LICENCIAMENTO", "C4.6", "Impostos e Taxas"),
    ("CONSORCIO", "C5.1", "Consórcio (Investimento)"),
]


def map_to_controlltower(
    categoria_simples: str,
    memo: str,
    conf: float = 0.85
) -> ControlTowerClass:
    """
    Map a simple category to ControlTower taxonomy.
    
    Args:
        categoria_simples: Current simple category (e.g., "Transferências")
        memo: Original transaction description
        conf: Confidence score
        
    Returns:
        ControlTowerClass with mapped category and subcategory
    """
    
    # Obter mapeamento base
    if categoria_simples not in CATEGORY_MAPPING:
        logger.warning(f"Unknown category: {categoria_simples}, using Outros")
        return ControlTowerClass(
            categoria_simples=categoria_simples,
            controlltower="C9",
            subcategoria="C9",
            subcategoria_descricao="Não classificado",
            definicao="Zona temporária de exceção",
            conf=0.5
        )
    
    base_mapping = CATEGORY_MAPPING[categoria_simples]
    
    # Tentar refinar com base no memo
    memo_upper = str(memo).upper()
    subcategoria = base_mapping["subcategoria"]
    subcategoria_descricao = base_mapping["subcategoria_descricao"]
    
    for pattern, sub_code, sub_desc in REFINEMENT_RULES:
        if re.search(pattern, memo_upper):
            subcategoria = sub_code
            subcategoria_descricao = sub_desc
            # Aumentar confiança se foi refinado por memo
            conf = min(0.95, conf + 0.05)
            break
    
    return ControlTowerClass(
        categoria_simples=categoria_simples,
        controlltower=base_mapping["controlltower"],
        subcategoria=subcategoria,
        subcategoria_descricao=subcategoria_descricao,
        definicao=base_mapping["definicao"],
        conf=conf
    )


def get_controlltower_summary(categoria_simples: str) -> dict:
    """Get ControlTower dimension summary for a category."""
    if categoria_simples not in CATEGORY_MAPPING:
        return {}
    return CATEGORY_MAPPING[categoria_simples]
