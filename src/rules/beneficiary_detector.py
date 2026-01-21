"""Detect transaction beneficiary patterns."""

from dataclasses import dataclass
from typing import Optional
import logging
import re

logger = logging.getLogger(__name__)


@dataclass
class BeneficiaryClassification:
    """Classification result for transaction beneficiary."""
    beneficiario: str  # B1, B2, B3, B4
    beneficiario_descricao: str
    confianca: float
    razao: str


# Explicit mappings based on user confirmation
EXPLICIT_BENEFICIARY_MAPPING = {
    # B1: Você (benefício pessoal)
    'LUCAS P': {'beneficiario': 'B1', 'descricao': 'Você', 'conf': 0.95},
    'JOAO PE': {'beneficiario': 'B1', 'descricao': 'Você', 'conf': 0.95},  # Recebimento
    'SECR  D': {'beneficiario': 'B1', 'descricao': 'Você', 'conf': 0.95},  # Secretária paga pra você
    
    # B3: Família (Thais - pensão para mãe das filhas)
    'THAIS A': {'beneficiario': 'B3', 'descricao': 'Família (Thais - pensão)', 'conf': 0.95},
    'ThaAs A': {'beneficiario': 'B3', 'descricao': 'Família (Thais - pensão)', 'conf': 0.95},  # Typo
    
    # B4: Terceiros (serviços e comércios)
    'ANA CRI': {'beneficiario': 'B4', 'descricao': 'Terceiro (Ana Cristina - limpeza)', 'conf': 0.95},
    'INSTITUTO D': {'beneficiario': 'B4', 'descricao': 'Terceiro (terapia - serviço)', 'conf': 0.95},  # MUDADO: É B4 não B1
    'CONECTCAR': {'beneficiario': 'B4', 'descricao': 'Terceiro (serviço automotivo)', 'conf': 0.90},
    'JUCAR A': {'beneficiario': 'B4', 'descricao': 'Terceiro (serviço automotivo)', 'conf': 0.90},
    'Bruna Arauj': {'beneficiario': 'B4', 'descricao': 'Terceiro (serviço)', 'conf': 0.95},  # MUDADO: Conf aumentada para 0.95
}

# Category-based heuristics for unclassified patterns
CATEGORY_BENEFICIARY_MAPPING = {
    'Receitas': {'beneficiario': 'B1', 'base_conf': 0.90},
    'Contas Fixas': {'beneficiario': 'B4', 'base_conf': 0.90},  # MUDADO: São B4 (utilities/fornecedores)
    'Lazer': {'beneficiario': 'B1', 'base_conf': 0.85},
    'Seguros': {'beneficiario': 'B4', 'base_conf': 0.90},  # MUDADO: Seguros são fornecedores
    'Taxas Bancárias': {'beneficiario': 'B4', 'base_conf': 0.90},  # MUDADO: Taxas são de terceiros
    'Impostos': {'beneficiario': 'B4', 'base_conf': 0.90},  # MUDADO: Impostos são obrigações B4
    'Cartão de Crédito': {'beneficiario': 'B4', 'base_conf': 0.90},  # MUDADO: Cartão é B4
}

# Regex patterns for heuristic classification
BENEFICIARY_PATTERNS = [
    # Comércios óbvios → B4
    {
        'pattern': 'GRAN COFFEE|MODA MUNDIA|OUTLET|ODP|CAFE|RESTAURANT|LOJA|SHOP',
        'beneficiario': 'B4',
        'descricao': 'Terceiro (comércio)',
        'conf': 0.85
    },
    
    # Serviços profissionais → B4 (NOVO)
    {
        'pattern': 'TERAPIA|TERAPEUTA|PSICÓLOGO|BARBEIRO|CABELO|SALÃO|MECÂNICO|MANUTENÇÃO|AUTO|ENCANADOR|ELETRICISTA|CONSTRUÇÃO|LIMPEZA|SERVICES|SERVICE|PROFISSIONAL',
        'beneficiario': 'B4',
        'descricao': 'Terceiro (serviço profissional)',
        'conf': 0.90
    },
    
    # Pensão/Mesada para filhas → B2 (NOVO)
    {
        'pattern': 'FILHA|FILHO|MESADA|PENSÃO.*FILH|CRIANÇA',
        'beneficiario': 'B2',
        'descricao': 'Crianças/Filhas',
        'conf': 0.90
    },
    
    # Nomes CONHECIDOS como FORNECEDORES (não família) → B4 (MUDADO)
    # Removido o padrão genérico de nomes porque gera falsos positivos
    # Mas RENATO, RONALDO, CLAUDIA viram fornecedores não familia
]


def classify_beneficiary(
    amount: float,
    memo: str,
    categoria: str,
    conf_base: float = 0.80
) -> BeneficiaryClassification:
    """
    Classify transaction beneficiary.
    
    Args:
        amount: Transaction amount
        memo: Transaction memo
        categoria: Simple category
        conf_base: Base confidence score
        
    Returns:
        BeneficiaryClassification with B1, B2, B3, or B4
    """
    
    memo_upper = str(memo).upper()
    
    # Rule 1: Amount > 0 → Always B1 (you are receiving)
    if amount > 0:
        return BeneficiaryClassification(
            beneficiario='B1',
            beneficiario_descricao='Você (entrada)',
            confianca=0.95,
            razao='Valor positivo - você é beneficiário'
        )
    
    # Rule 2: Check explicit mappings
    for pattern, mapping in EXPLICIT_BENEFICIARY_MAPPING.items():
        if pattern in memo_upper:
            return BeneficiaryClassification(
                beneficiario=mapping['beneficiario'],
                beneficiario_descricao=mapping['descricao'],
                confianca=mapping['conf'],
                razao=f'Padrão confirmado: {pattern}'
            )
    
    # Rule 3: Check category-based mapping
    if categoria in CATEGORY_BENEFICIARY_MAPPING:
        cat_mapping = CATEGORY_BENEFICIARY_MAPPING[categoria]
        return BeneficiaryClassification(
            beneficiario=cat_mapping['beneficiario'],
            beneficiario_descricao=f'Você ({categoria})',
            confianca=cat_mapping['base_conf'],
            razao=f'Categoria: {categoria}'
        )
    
    # Rule 4: Check heuristic patterns
    for rule in BENEFICIARY_PATTERNS:
        if re.search(rule['pattern'], memo_upper):
            return BeneficiaryClassification(
                beneficiario=rule['beneficiario'],
                beneficiario_descricao=rule['descricao'],
                confianca=rule['conf'],
                razao=f'Padrão heurístico: {rule["pattern"]}'
            )
    
    # Default: B1 (assume your transaction)
    return BeneficiaryClassification(
        beneficiario='B1',
        beneficiario_descricao='Você (padrão)',
        confianca=0.70,
        razao='Classificação padrão (revisão recomendada)'
    )


def classify_all_beneficiary(df) -> dict:
    """
    Classify beneficiary for all transactions.
    
    Args:
        df: DataFrame with 'amount', 'memo', 'categoria' columns
        
    Returns:
        Dict with beneficiary classifications
    """
    
    beneficiario_list = []
    descricao_list = []
    conf_list = []
    razao_list = []
    
    for _, row in df.iterrows():
        amount = row.get('amount', 0)
        memo = row.get('memo', '')
        categoria = row.get('categoria', 'Outros')
        
        result = classify_beneficiary(amount, memo, categoria)
        
        beneficiario_list.append(result.beneficiario)
        descricao_list.append(result.beneficiario_descricao)
        conf_list.append(result.confianca)
        razao_list.append(result.razao)
    
    return {
        'beneficiario': beneficiario_list,
        'beneficiario_descricao': descricao_list,
        'beneficiario_conf': conf_list,
        'beneficiario_razao': razao_list,
    }
