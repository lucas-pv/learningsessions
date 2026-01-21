"""
Rule Extractor: Extrai regras automáticas dos registros confirmados.

Este módulo analisa transações confirmadas e sugere novas regras YAML
usando Llama para detectar padrões consistentes.
"""

import json
import yaml
from pathlib import Path
from typing import List, Dict, Optional
from collections import defaultdict, Counter

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from src.core.logging_config import create_logger

logger = create_logger("rule_extractor")


class RuleExtractor:
    """Extrai regras automáticas dos registros confirmados."""
    
    def __init__(self, model_name: str = "meta-llama/Llama-3.2-3B-Instruct"):
        """Inicializa extrator de regras."""
        self.model_name = model_name
        self.model = None
        self.tokenizer = None
        self.pipeline = None
    
    def load_model(self):
        """Carrega modelo Llama para análise de padrões."""
        if self.model is not None:
            return
        
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError("transformers não instalado")
        
        logger.info(f"📥 Carregando modelo {self.model_name} para extração de regras...")
        
        device = "cuda" if torch.cuda.is_available() else "cpu"
        torch_dtype = torch.float16 if device == "cuda" else torch.float32
        
        self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
        
        if self.tokenizer.pad_token is None:
            self.tokenizer.pad_token = self.tokenizer.eos_token
        
        self.model = AutoModelForCausalLM.from_pretrained(
            self.model_name,
            torch_dtype=torch_dtype,
            device_map="auto" if device == "cuda" else None,
            low_cpu_mem_usage=True
        )
        
        self.pipeline = pipeline(
            "text-generation",
            model=self.model,
            tokenizer=self.tokenizer,
            max_new_tokens=1024,
            temperature=0.1,
            do_sample=True
        )
        
        logger.info("✅ Modelo carregado")
    
    def analyze_confirmed_transactions(self, transactions: List[Dict], min_occurrences: int = 3) -> List[Dict]:
        """
        Analisa transações confirmadas e identifica padrões.
        
        Args:
            transactions: Lista de transações confirmadas
            min_occurrences: Mínimo de ocorrências para considerar padrão
            
        Returns:
            Lista de padrões identificados com sugestões de regras
        """
        if not transactions:
            logger.warning("⚠️ Nenhuma transação confirmada para analisar")
            return []
        
        logger.info(f"🔍 Analisando {len(transactions)} transações confirmadas...")
        
        # Agrupar por classificação
        patterns = defaultdict(list)
        
        for tx in transactions:
            key = (
                tx.get('categoria', ''),
                tx.get('subcategoria', ''),
                tx.get('natureza', ''),
                tx.get('recorrencia', ''),
                tx.get('essencialidade', ''),
                tx.get('impacto_futuro', ''),
                tx.get('grau_controle', '')
            )
            
            patterns[key].append({
                'descricao_norm': tx.get('descricao_norm', ''),
                'descricao_original': tx.get('descricao_original', ''),
                'feedback': tx.get('feedback', '')  # Incluir feedback para análise
            })
        
        # Filtrar padrões frequentes
        frequent_patterns = []
        for classification, txs in patterns.items():
            if len(txs) >= min_occurrences:
                frequent_patterns.append({
                    'classification': {
                        'categoria': classification[0],
                        'subcategoria': classification[1],
                        'natureza': classification[2],
                        'recorrencia': classification[3],
                        'essencialidade': classification[4],
                        'impacto_futuro': classification[5],
                        'grau_controle': classification[6]
                    },
                    'transactions': txs,
                    'count': len(txs)
                })
        
        logger.info(f"✅ {len(frequent_patterns)} padrões frequentes identificados")
        
        return frequent_patterns
    
    def extract_keyword_from_pattern(self, descriptions: List[str]) -> Optional[str]:
        """
        Extrai palavra-chave comum de um conjunto de descrições.
        
        Args:
            descriptions: Lista de descrições normalizadas
            
        Returns:
            Palavra-chave comum ou None
        """
        if not descriptions:
            return None
        
        # Tokenizar todas descrições
        all_tokens = []
        for desc in descriptions:
            tokens = desc.split()
            all_tokens.extend([t for t in tokens if len(t) > 3])  # Palavras > 3 chars
        
        # Contar frequência
        token_counts = Counter(all_tokens)
        
        # Pegar mais comum
        if token_counts:
            most_common = token_counts.most_common(1)[0]
            keyword, count = most_common
            
            # Verificar se aparece em pelo menos 70% das descrições
            if count >= len(descriptions) * 0.7:
                return keyword
        
        return None
    
    def generate_rule_suggestions(self, patterns: List[Dict]) -> List[Dict]:
        """
        Gera sugestões de regras YAML baseadas nos padrões.
        
        Args:
            patterns: Lista de padrões identificados
            
        Returns:
            Lista de sugestões de regras
        """
        suggestions = []
        
        for i, pattern in enumerate(patterns):
            # Extrair keyword comum
            descriptions = [tx['descricao_norm'] for tx in pattern['transactions']]
            keyword = self.extract_keyword_from_pattern(descriptions)
            
            if not keyword:
                continue
            
            # Gerar ID da regra
            categoria_slug = pattern['classification']['categoria'].replace('📈 ', '').replace('🏠 ', '').replace(' ', '_').lower()
            rule_id = f"{categoria_slug}_{keyword.lower()}"
            
            # Coletar feedbacks relevantes
            feedbacks = [tx.get('feedback', '') for tx in pattern['transactions'] if tx.get('feedback')]
            feedback_summary = '; '.join(feedbacks) if feedbacks else ''
            
            # Criar sugestão
            suggestion = {
                'id': rule_id,
                'match': {
                    'type': 'contains',
                    'value': keyword
                },
                'set': {
                    'categoria': pattern['classification']['categoria'],
                    'natureza': pattern['classification']['natureza'],
                    'recorrencia': pattern['classification']['recorrencia'],
                    'essencialidade': pattern['classification']['essencialidade'],
                    'impacto_futuro': pattern['classification']['impacto_futuro'],
                    'grau_controle': pattern['classification']['grau_controle'],
                    'conf': 0.90,
                    'reason': f"Padrão identificado: {keyword} ({pattern['count']} ocorrências)"
                },
                'evidence': {
                    'count': pattern['count'],
                    'examples': descriptions[:3],  # 3 primeiros exemplos
                    'feedback': feedback_summary if feedback_summary else 'Nenhum feedback fornecido'
                }
            }
            
            # Adicionar subcategoria se houver
            if pattern['classification']['subcategoria']:
                suggestion['set']['subcategoria'] = pattern['classification']['subcategoria']
            
            suggestions.append(suggestion)
        
        logger.info(f"✅ {len(suggestions)} sugestões de regras geradas")
        return suggestions
    
    def save_suggestions_to_yaml(self, suggestions: List[Dict], output_path: str = "data/kb/suggested_rules.yaml"):
        """
        Salva sugestões em arquivo YAML separado.
        
        Args:
            suggestions: Lista de sugestões
            output_path: Caminho do arquivo de saída
        """
        if not suggestions:
            logger.warning("⚠️ Nenhuma sugestão para salvar")
            return
        
        # Preparar estrutura YAML
        yaml_structure = {
            'metadata': {
                'version': '1.0',
                'description': 'Regras sugeridas automaticamente baseadas em transações confirmadas',
                'auto_generated': True
            },
            'suggested_rules': []
        }
        
        for suggestion in suggestions:
            rule = {
                'id': suggestion['id'],
                'match': suggestion['match'],
                'set': suggestion['set'],
                'metadata': {
                    'evidence_count': suggestion['evidence']['count'],
                    'examples': suggestion['evidence']['examples']
                }
            }
            yaml_structure['suggested_rules'].append(rule)
        
        # Salvar arquivo
        output_file = Path(output_path)
        output_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_file, 'w', encoding='utf-8') as f:
            yaml.dump(yaml_structure, f, allow_unicode=True, sort_keys=False, default_flow_style=False)
        
        logger.info(f"✅ Sugestões salvas em: {output_path}")
        print(f"\n📄 Sugestões de regras salvas em: {output_path}")
        print(f"   • {len(suggestions)} regras sugeridas")
        print(f"   • Revise e mova para rules.yaml para ativá-las")
