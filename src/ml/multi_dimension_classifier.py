"""
Multi-Dimension ML Classifier

Sistema completo de ML para classificação de transações em 7 dimensões:
1. Categoria
2. Subcategoria
3. Natureza
4. Recorrência
5. Essencialidade
6. Impacto Futuro
7. Grau de Controle
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.ensemble import RandomForestClassifier
from sklearn.pipeline import Pipeline
from sklearn.model_selection import train_test_split
import pickle
import json
from pathlib import Path
from datetime import datetime
from typing import Dict, Tuple, Optional

from src.core.logging_config import create_logger

logger = create_logger("ml_classifier")

MODEL_DIR = Path("data/models")
MODEL_DIR.mkdir(parents=True, exist_ok=True)

METRICS_FILE = MODEL_DIR / "training_metrics.json"


class MultiDimensionClassifier:
    """Classificador ML para todas as 7 dimensões de transações."""
    
    DIMENSIONS = [
        'categoria',
        'subcategoria', 
        'natureza',
        'recorrencia',
        'essencialidade',
        'impacto_futuro',
        'grau_controle',
    ]
    
    def __init__(self):
        self.models = {}
        self.metrics = {}
        self.is_trained = False
        self.training_date = None
        self.training_samples = 0
        
    def _create_model(self, dimension: str) -> Pipeline:
        """Cria modelo específico para cada dimensão."""
        
        # Modelos mais simples para dimensões com poucas classes
        simple_dimensions = ['natureza', 'impacto_futuro', 'grau_controle']
        
        if dimension in simple_dimensions:
            return Pipeline([
                ('tfidf', TfidfVectorizer(max_features=50, ngram_range=(1, 2))),
                ('clf', MultinomialNB(alpha=0.1))
            ])
        else:
            # Modelos mais complexos para categoria, subcategoria, etc.
            return Pipeline([
                ('tfidf', TfidfVectorizer(max_features=200, ngram_range=(1, 3))),
                ('clf', RandomForestClassifier(n_estimators=100, max_depth=10, random_state=42))
            ])
    
    def train(self, df: pd.DataFrame, test_size: float = 0.2) -> Dict[str, float]:
        """
        Treina modelos para todas as dimensões.
        
        Args:
            df: DataFrame com colunas: descricao_norm, categoria, subcategoria, etc.
            test_size: Proporção de dados para teste
            
        Returns:
            Dict com métricas de acurácia por dimensão
        """
        logger.info(f"🤖 Iniciando treinamento ML com {len(df)} transações")
        
        if len(df) < 20:
            logger.warning("⚠️ Dados insuficientes para treinar (mínimo 20 transações)")
            return {}
        
        # Remover transações sem classificação
        df_clean = df.copy()
        
        metrics = {}
        trained_count = 0
        
        for dimension in self.DIMENSIONS:
            if dimension not in df_clean.columns:
                logger.warning(f"⚠️ Dimensão '{dimension}' não encontrada no dataset")
                continue
            
            # Filtrar dados válidos para esta dimensão
            df_dim = df_clean[
                (df_clean[dimension].notna()) & 
                (df_clean[dimension] != '') &
                (df_clean[dimension] != 'Outros')
            ].copy()
            
            if len(df_dim) < 10:
                logger.warning(f"⚠️ {dimension}: apenas {len(df_dim)} amostras (mínimo 10)")
                continue
            
            unique_classes = df_dim[dimension].nunique()
            if unique_classes < 2:
                logger.warning(f"⚠️ {dimension}: apenas {unique_classes} classe(s) únicas")
                continue
            
            try:
                # Split train/test
                X = df_dim['descricao_norm']
                y = df_dim[dimension]
                
                if len(df_dim) >= 20:
                    try:
                        # Tentar com stratify primeiro
                        X_train, X_test, y_train, y_test = train_test_split(
                            X, y, test_size=test_size, random_state=42, stratify=y
                        )
                    except ValueError:
                        # Se stratify falhar (classes com poucas amostras), fazer sem stratify
                        logger.warning(f"⚠️ {dimension}: stratify falhou, usando split normal")
                        X_train, X_test, y_train, y_test = train_test_split(
                            X, y, test_size=test_size, random_state=42
                        )
                else:
                    # Poucos dados: usar tudo para treino
                    X_train, X_test, y_train, y_test = X, X, y, y
                
                # Criar e treinar modelo
                model = self._create_model(dimension)
                model.fit(X_train, y_train)
                
                # Avaliar
                accuracy = model.score(X_test, y_test)
                
                self.models[dimension] = model
                metrics[dimension] = {
                    'accuracy': float(accuracy),
                    'n_classes': int(unique_classes),
                    'n_train': len(X_train),
                    'n_test': len(X_test)
                }
                
                trained_count += 1
                logger.info(f"✅ {dimension}: {accuracy:.2%} acurácia ({unique_classes} classes, {len(X_train)} treino)")
                
            except Exception as e:
                logger.error(f"❌ Erro ao treinar {dimension}: {str(e)}")
                continue
        
        if trained_count > 0:
            self.is_trained = True
            self.training_date = datetime.now().isoformat()
            self.training_samples = len(df_clean)
            self.metrics = metrics
            
            logger.info(f"🎉 Treinamento completo: {trained_count}/{len(self.DIMENSIONS)} modelos treinados")
            
            # Salvar métricas
            self._save_metrics()
        else:
            logger.error("❌ Nenhum modelo foi treinado com sucesso")
        
        return metrics
    
    def predict(self, df: pd.DataFrame) -> pd.DataFrame:
        """
        Prediz todas as dimensões para transações novas.
        
        Args:
            df: DataFrame com coluna 'descricao_norm'
            
        Returns:
            DataFrame com colunas: dimension_ml, dimension_ml_conf para cada dimensão
        """
        if not self.is_trained:
            logger.warning("⚠️ Modelos não treinados. Execute train() primeiro.")
            return df
        
        result = df.copy()
        
        for dimension in self.DIMENSIONS:
            if dimension not in self.models:
                # Modelo não treinado para esta dimensão
                result[f'{dimension}_ml'] = ''
                result[f'{dimension}_ml_conf'] = 0.0
                continue
            
            try:
                model = self.models[dimension]
                
                # Predições
                predictions = model.predict(df['descricao_norm'])
                
                # Probabilidades (confidence)
                if hasattr(model.named_steps['clf'], 'predict_proba'):
                    probas = model.named_steps['clf'].predict_proba(
                        model.named_steps['tfidf'].transform(df['descricao_norm'])
                    )
                    confidences = probas.max(axis=1)
                else:
                    confidences = np.ones(len(predictions))
                
                result[f'{dimension}_ml'] = predictions
                result[f'{dimension}_ml_conf'] = confidences
                
            except Exception as e:
                logger.error(f"❌ Erro ao predizer {dimension}: {str(e)}")
                result[f'{dimension}_ml'] = ''
                result[f'{dimension}_ml_conf'] = 0.0
        
        return result
    
    def save(self, filename: str = "multi_dimension_classifier.pkl"):
        """Salva todos os modelos em disco."""
        if not self.is_trained:
            logger.warning("⚠️ Nenhum modelo treinado para salvar")
            return False
        
        model_file = MODEL_DIR / filename
        
        try:
            with open(model_file, 'wb') as f:
                pickle.dump({
                    'models': self.models,
                    'metrics': self.metrics,
                    'training_date': self.training_date,
                    'training_samples': self.training_samples
                }, f)
            
            logger.info(f"💾 Modelos salvos em {model_file}")
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao salvar modelos: {str(e)}")
            return False
    
    def load(self, filename: str = "multi_dimension_classifier.pkl") -> bool:
        """Carrega modelos salvos."""
        model_file = MODEL_DIR / filename
        
        if not model_file.exists():
            logger.warning(f"⚠️ Arquivo de modelo não encontrado: {model_file}")
            return False
        
        try:
            with open(model_file, 'rb') as f:
                data = pickle.load(f)
            
            self.models = data['models']
            self.metrics = data.get('metrics', {})
            self.training_date = data.get('training_date')
            self.training_samples = data.get('training_samples', 0)
            self.is_trained = len(self.models) > 0
            
            logger.info(f"✅ {len(self.models)} modelos carregados de {model_file}")
            logger.info(f"📅 Treinado em: {self.training_date}")
            logger.info(f"📊 Amostras de treino: {self.training_samples}")
            
            return True
            
        except Exception as e:
            logger.error(f"❌ Erro ao carregar modelos: {str(e)}")
            return False
    
    def _save_metrics(self):
        """Salva métricas de treinamento em JSON."""
        try:
            metrics_data = {
                'training_date': self.training_date,
                'training_samples': self.training_samples,
                'dimensions': self.metrics
            }
            
            with open(METRICS_FILE, 'w') as f:
                json.dump(metrics_data, f, indent=2, ensure_ascii=False)
            
            logger.info(f"📊 Métricas salvas em {METRICS_FILE}")
            
        except Exception as e:
            logger.error(f"❌ Erro ao salvar métricas: {str(e)}")
    
    def get_summary(self) -> Dict:
        """Retorna resumo do estado dos modelos."""
        return {
            'is_trained': self.is_trained,
            'training_date': self.training_date,
            'training_samples': self.training_samples,
            'dimensions_trained': list(self.models.keys()),
            'metrics': self.metrics
        }


def train_from_database(db_url: str = "sqlite:///data/finance.db") -> MultiDimensionClassifier:
    """
    Treina classificador usando todas as transações do banco.
    
    Args:
        db_url: URL do banco de dados
        
    Returns:
        Classificador treinado
    """
    from src.storage.models import get_session, Transaction
    
    logger.info("📂 Carregando transações do banco para treinamento...")
    
    session = get_session(db_url)
    transactions = session.query(Transaction).all()
    session.close()
    
    # Converter para DataFrame
    data = []
    for tx in transactions:
        data.append({
            'descricao_norm': (tx.description_raw or '').upper().strip(),
            'categoria': tx.categoria or '',
            'subcategoria': tx.subcategoria or '',
            'natureza': tx.natureza or '',
            'recorrencia': tx.recorrencia or '',
            'essencialidade': tx.essencialidade or '',
            'impacto_futuro': tx.impacto_futuro or '',
            'grau_controle': tx.grau_controle or '',
        })
    
    df = pd.DataFrame(data)
    logger.info(f"📊 {len(df)} transações carregadas")
    
    # Treinar
    classifier = MultiDimensionClassifier()
    metrics = classifier.train(df, test_size=0.2)
    
    # Salvar
    if classifier.is_trained:
        classifier.save()
        logger.info("✅ Treinamento e salvamento concluídos!")
    
    return classifier
