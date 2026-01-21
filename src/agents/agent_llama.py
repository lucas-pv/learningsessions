"""
Agent Llama: Classificador usando Llama 3 local (gratuito, privado)

Este agente usa um modelo LLM rodando localmente para classificar
transações financeiras em 7 dimensões sem necessidade de dados de treino.

Vantagens:
- Zero-shot: Funciona sem exemplos prévios
- Gratuito: Roda localmente, sem custos de API
- Privado: Dados não saem da máquina
- Explicável: Retorna reasoning para cada classificação
"""

import json
import re
import yaml
from typing import Dict, Optional, List
from pathlib import Path

try:
    from transformers import AutoTokenizer, AutoModelForCausalLM, pipeline
    import torch
    TRANSFORMERS_AVAILABLE = True
except ImportError:
    TRANSFORMERS_AVAILABLE = False

from src.core.logging_config import create_logger

logger = create_logger("agent_llama")


class LlamaClassifier:
    """Classificador de transações usando Llama 3 local."""
    
    # Taxonomia de classificação (usada no prompt)
    TAXONOMY = {
        'categoria': [
            '🏠 Moradia', '🍽 Alimentação', '🚗 Transporte', '🏥 Saúde',
            '📚 Educação', '🎭 Lazer & Estilo de Vida', '👔 Vestuário',
            '👶 Cuidados Pessoais', '💳 Financeiro', '📈 Investimentos',
            '🎁 Presentes & Doações', '⚙️ Serviços & Utilidades'
        ],
        'natureza': ['Despesa', 'Receita', 'Investimento', 'Transferência', 'Depósito'],
        'recorrencia': ['Fixa mensal', 'Variável previsível', 'Ocasional', 'Pontual'],
        'essencialidade': ['Essencial', 'Importante', 'Dispensável', 'Luxo'],
        'impacto_futuro': ['Constrói patrimônio', 'Mantém patrimônio', 'Mantém', 'Corrói patrimônio', 'Neutro'],
        'grau_controle': ['Total', 'Parcial', 'Nenhum']
    }
    
    def __init__(self, model_name: str = "meta-llama/Llama-3.2-3B-Instruct"):
        """
        Inicializa o classificador Llama.
        
        Args:
            model_name: Nome do modelo no HuggingFace
                       - Llama-3.2-3B-Instruct (recomendado, ~6GB VRAM)
                       - Llama-3.2-1B-Instruct (leve, ~3GB VRAM)
        """
        if not TRANSFORMERS_AVAILABLE:
            raise ImportError(
                "transformers não instalado. Execute: "
                "pip install transformers torch accelerate"
            )
        
        self.model_name = model_name
        self.model = None
        self.tokenizer = None
        self.pipeline = None
        
        # Carregar regras YAML (Rule-First)
        self.rules = self._load_rules()
        self.subcategory_rules = self._load_subcategory_rules()
        
        if self.rules:
            logger.info(f"✅ {len(self.rules)} regras carregadas de rules.yaml")
        if self.subcategory_rules:
            logger.info(f"✅ {len(self.subcategory_rules)} regras de subcategoria carregadas")
        
    def load_model(self):
        """Carrega o modelo Llama (download na primeira vez)."""
        if self.model is not None:
            return
        
        logger.info(f"📥 Carregando modelo {self.model_name}...")
        logger.info("⏳ Primeira execução pode demorar (download do modelo)")
        
        # Detectar se tem GPU disponível
        device = "cuda" if torch.cuda.is_available() else "cpu"
        torch_dtype = torch.float16 if device == "cuda" else torch.float32
        
        logger.info(f"🖥️  Device: {device}")
        
        try:
            # Carregar tokenizer
            self.tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            
            # Carregar modelo
            self.model = AutoModelForCausalLM.from_pretrained(
                self.model_name,
                torch_dtype=torch_dtype,
                device_map="auto" if device == "cuda" else None,
                low_cpu_mem_usage=True
            )
            
            if device == "cpu":
                self.model = self.model.to(device)
            
            # Criar pipeline
            self.pipeline = pipeline(
                "text-generation",
                model=self.model,
                tokenizer=self.tokenizer,
                max_new_tokens=512,
                temperature=0.1,
                do_sample=True,
                top_p=0.9
            )
            
            logger.info("✅ Modelo carregado com sucesso!")
            
        except Exception as e:
            logger.error(f"❌ Erro ao carregar modelo: {e}")
            raise
    
    def _build_prompt(self, descricao: str) -> str:
        """Constrói o prompt para o modelo."""
        
        prompt = f"""Você é um especialista em classificação de transações financeiras pessoais.

Classifique a seguinte transação brasileira em 7 dimensões:

Transação: "{descricao}"

Taxonomia:

1. CATEGORIA (escolha uma):
{', '.join(self.TAXONOMY['categoria'])}

2. NATUREZA (escolha uma):
{', '.join(self.TAXONOMY['natureza'])}

3. RECORRÊNCIA (escolha uma):
{', '.join(self.TAXONOMY['recorrencia'])}

4. ESSENCIALIDADE (escolha uma):
{', '.join(self.TAXONOMY['essencialidade'])}

5. IMPACTO FUTURO (escolha uma):
{', '.join(self.TAXONOMY['impacto_futuro'])}

6. GRAU DE CONTROLE (escolha uma):
{', '.join(self.TAXONOMY['grau_controle'])}

Retorne APENAS um JSON válido (sem markdown, sem explicações extras):
{{
  "categoria": "escolha da lista acima",
  "subcategoria": "subtipo específico (ex: Uber, Netflix, etc.)",
  "natureza": "escolha da lista",
  "recorrencia": "escolha da lista",
  "essencialidade": "escolha da lista",
  "impacto_futuro": "escolha da lista",
  "grau_controle": "escolha da lista",
  "reasoning": "1-2 frases explicando a classificação"
}}"""
        
        return prompt
    
    def _extract_json_from_response(self, response: str) -> Optional[Dict]:
        """Extrai JSON da resposta do modelo."""
        try:
            # Tentar encontrar JSON no response
            # Remover markdown code blocks se existirem
            response = re.sub(r'```json\s*', '', response)
            response = re.sub(r'```\s*', '', response)
            
            # Encontrar primeiro { até último }
            start = response.find('{')
            end = response.rfind('}')
            
            if start != -1 and end != -1:
                json_str = response[start:end+1]
                return json.loads(json_str)
            
            return None
            
        except json.JSONDecodeError as e:
            logger.warning(f"⚠️ Erro ao parsear JSON: {e}")
            logger.debug(f"Response: {response[:200]}")
            return None
    
    def _load_rules(self) -> List[Dict]:
        """Carrega regras de classificação do YAML."""
        rules_path = Path("data/kb/rules.yaml")
        if not rules_path.exists():
            logger.warning("⚠️ rules.yaml não encontrado")
            return []
        
        try:
            with open(rules_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            rules = data.get('category_rules', [])
            logger.info(f"📜 Carregadas {len(rules)} regras de classificação")
            return rules
        except Exception as e:
            logger.error(f"❌ Erro ao carregar rules.yaml: {e}")
            return []
    
    def _load_subcategory_rules(self) -> List[Dict]:
        """Carrega regras de subcategoria do YAML."""
        rules_path = Path("data/kb/subcategory_rules.yaml")
        if not rules_path.exists():
            return []
        
        try:
            with open(rules_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f)
            
            rules = data.get('subcategory_rules', [])
            return rules
        except Exception as e:
            logger.error(f"❌ Erro ao carregar subcategory_rules.yaml: {e}")
            return []
    
    def _match_rule(self, descricao: str, rule: Dict) -> bool:
        """Verifica se uma regra faz match com a descrição."""
        match_config = rule.get('match', {})
        match_type = match_config.get('type', 'contains')
        match_value = match_config.get('value', '')
        
        # Normalizar descrição (uppercase, sem acentos)
        desc_norm = descricao.upper().strip()
        
        if match_type == 'contains':
            # Suporta OR com pipe |
            patterns = match_value.upper().split('|')
            return any(pattern.strip() in desc_norm for pattern in patterns)
        
        elif match_type == 'starts_with':
            return desc_norm.startswith(match_value.upper())
        
        elif match_type == 'regex':
            try:
                pattern = re.compile(match_value, re.IGNORECASE)
                return bool(pattern.search(descricao))
            except re.error:
                logger.warning(f"⚠️ Regex inválido: {match_value}")
                return False
        
        return False
    
    def _apply_rules(self, descricao: str) -> Optional[Dict]:
        """Aplica regras YAML à descrição. Retorna classificação se houver match."""
        if not self.rules:
            return None
        
        # Tentar match nas regras principais
        for rule in self.rules:
            if self._match_rule(descricao, rule):
                classification = rule.get('set', {})
                
                # Garantir que tem todos os campos necessários
                result = {
                    'categoria': classification.get('categoria', 'Outros'),
                    'subcategoria': classification.get('subcategoria', ''),
                    'natureza': classification.get('natureza', 'Despesa'),
                    'recorrencia': classification.get('recorrencia', 'Ocasional'),
                    'essencialidade': classification.get('essencialidade', 'Importante'),
                    'impacto_futuro': classification.get('impacto_futuro', 'Mantém'),
                    'grau_controle': classification.get('grau_controle', 'Parcial'),
                    'reasoning': classification.get('reason', f"Regra: {rule.get('id', 'unknown')}")
                }
                
                # Tentar aplicar regra de subcategoria se categoria match
                if self.subcategory_rules and result['categoria']:
                    for subcat_rule in self.subcategory_rules:
                        parent = subcat_rule.get('parent_categoria', '')
                        if parent == result['categoria'] and self._match_rule(descricao, subcat_rule):
                            subcat_set = subcat_rule.get('set', {})
                            if 'subcategoria' in subcat_set:
                                result['subcategoria'] = subcat_set['subcategoria']
                                result['reasoning'] += f" + Subcategoria: {subcat_rule.get('id', '')}"
                            break
                
                logger.info(f"✅ REGRA MATCH: {rule.get('id')} -> {result['categoria']}")
                return result
        
        return None
    
    def classify_transaction(self, descricao: str) -> Dict:
        """
        Classifica uma única transação usando abordagem híbrida:
        1. Tenta match em regras YAML (Rule-First)
        2. Se não houver match, usa Llama (zero-shot)
        
        Args:
            descricao: Descrição da transação
            
        Returns:
            Dict com as 7 dimensões + reasoning
        """
        # PASSO 1: Tentar aplicar regras YAML (prioridade)
        rule_result = self._apply_rules(descricao)
        if rule_result:
            return rule_result
        
        # PASSO 2: Se não há regra, usar Llama
        if self.model is None:
            self.load_model()
        
        # Construir prompt
        prompt = self._build_prompt(descricao)
        
        # Gerar resposta
        try:
            response = self.pipeline(
                prompt,
                max_new_tokens=512,
                num_return_sequences=1,
                pad_token_id=self.tokenizer.eos_token_id
            )
            
            generated_text = response[0]['generated_text']
            
            # Extrair apenas a parte gerada (remover prompt)
            generated_only = generated_text[len(prompt):].strip()
            
            # Extrair JSON
            result = self._extract_json_from_response(generated_only)
            
            if result:
                # Validar campos obrigatórios
                required_fields = ['categoria', 'natureza', 'recorrencia', 
                                 'essencialidade', 'impacto_futuro', 'grau_controle']
                
                if all(field in result for field in required_fields):
                    # Adicionar subcategoria default se não existir
                    if 'subcategoria' not in result or not result['subcategoria']:
                        result['subcategoria'] = ''
                    
                    # Adicionar reasoning default se não existir
                    if 'reasoning' not in result:
                        result['reasoning'] = 'Classificação baseada no contexto da descrição'
                    
                    return result
            
            # Se falhou, retornar classificação padrão
            logger.warning(f"⚠️ Falha ao classificar: {descricao[:50]}...")
            return self._default_classification(descricao)
            
        except Exception as e:
            logger.error(f"❌ Erro ao classificar transação: {e}")
            return self._default_classification(descricao)
    
    def _default_classification(self, descricao: str) -> Dict:
        """Retorna classificação padrão quando GenAI falha."""
        return {
            'categoria': 'Outros',
            'subcategoria': '',
            'natureza': 'Despesa',
            'recorrencia': 'Ocasional',
            'essencialidade': 'Importante',
            'impacto_futuro': 'Mantém',
            'grau_controle': 'Parcial',
            'reasoning': 'Classificação padrão (erro na GenAI)'
        }
    
    def classify_batch(self, transactions: list, show_progress: bool = True) -> list:
        """
        Classifica múltiplas transações.
        
        Args:
            transactions: Lista de dicts com campo 'descricao_norm'
            show_progress: Mostrar progresso
            
        Returns:
            Lista de dicts com classificações
        """
        results = []
        total = len(transactions)
        
        for i, tx in enumerate(transactions):
            if show_progress and (i % 10 == 0 or i == total - 1):
                print(f"   Classificando {i+1}/{total}...")
            
            classification = self.classify_transaction(tx['descricao_norm'])
            
            # Merge com dados originais
            result = {**tx, **classification}
            results.append(result)
        
        return results


def test_llama_classifier():
    """Testa o classificador com exemplos."""
    print("=" * 70)
    print("🧪 TESTE DO CLASSIFICADOR LLAMA")
    print("=" * 70)
    print()
    
    classifier = LlamaClassifier()
    
    test_transactions = [
        "PIX TRANSF UBER",
        "PAGTO NETFLIX.COM",
        "COMPRA SUPERMERCADO EXTRA",
        "TED ALUGUEL APARTAMENTO",
        "PIX QRS ACADEMIA SMART FIT"
    ]
    
    for desc in test_transactions:
        print(f"📝 Transação: {desc}")
        result = classifier.classify_transaction(desc)
        print(f"   Categoria: {result['categoria']}")
        print(f"   Natureza: {result['natureza']}")
        print(f"   Reasoning: {result['reasoning']}")
        print()


if __name__ == "__main__":
    test_llama_classifier()
