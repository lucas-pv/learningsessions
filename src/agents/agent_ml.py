"""
Agent ML: Machine Learning enhancement for classification.

This agent learns from user corrections to improve future classifications.
Uses a simple but effective approach:
1. Extracts features from transaction descriptions
2. Trains on user-corrected data
3. Provides ML-based predictions with confidence scores
"""

import pandas as pd
import numpy as np
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.naive_bayes import MultinomialNB
from sklearn.pipeline import Pipeline
import pickle
from pathlib import Path
from src.core.logging_config import create_logger

logger = create_logger("agent_ml")

MODEL_PATH = Path("data/models")
MODEL_PATH.mkdir(parents=True, exist_ok=True)


class MLClassifier:
    """Simple ML classifier for transaction categorization."""
    
    def __init__(self):
        self.categoria_model = None
        self.natureza_model = None
        self.essencialidade_model = None
        self.is_trained = False
        
    def train_from_corrections(self, df: pd.DataFrame):
        """
        Trains models from user-corrected transactions.
        
        Args:
            df: DataFrame with columns: descricao_norm, categoria, natureza, essencialidade
        """
        if len(df) < 10:
            logger.warning("Not enough data to train ML models (need at least 10 samples)")
            return False
        
        # Filter out "Outros" - we want to learn from specific categories
        df_train = df[df['categoria'] != 'Outros'].copy()
        
        if len(df_train) < 10:
            logger.warning("Not enough non-'Outros' data to train")
            return False
        
        logger.info(f"Training ML models with {len(df_train)} samples")
        
        # Train categoria model
        if df_train['categoria'].nunique() > 1:
            self.categoria_model = Pipeline([
                ('tfidf', TfidfVectorizer(max_features=100, ngram_range=(1, 2))),
                ('clf', MultinomialNB())
            ])
            self.categoria_model.fit(df_train['descricao_norm'], df_train['categoria'])
            logger.info(f"Categoria model trained on {df_train['categoria'].nunique()} classes")
        
        # Train natureza model
        if 'natureza' in df_train.columns and df_train['natureza'].nunique() > 1:
            self.natureza_model = Pipeline([
                ('tfidf', TfidfVectorizer(max_features=50, ngram_range=(1, 2))),
                ('clf', MultinomialNB())
            ])
            self.natureza_model.fit(df_train['descricao_norm'], df_train['natureza'])
            logger.info(f"Natureza model trained on {df_train['natureza'].nunique()} classes")
        
        # Train essencialidade model
        if 'essencialidade' in df_train.columns and df_train['essencialidade'].nunique() > 1:
            self.essencialidade_model = Pipeline([
                ('tfidf', TfidfVectorizer(max_features=50, ngram_range=(1, 2))),
                ('clf', MultinomialNB())
            ])
            self.essencialidade_model.fit(df_train['descricao_norm'], df_train['essencialidade'])
            logger.info(f"Essencialidade model trained on {df_train['essencialidade'].nunique()} classes")
        
        self.is_trained = True
        return True
    
    def predict(self, descriptions: pd.Series) -> dict:
        """
        Predicts categories for new transactions.
        
        Returns:
            dict with keys: categoria, categoria_ml_conf, natureza, essencialidade
        """
        result = {
            'categoria_ml': [],
            'categoria_ml_conf': [],
            'natureza_ml': [],
            'natureza_ml_conf': [],
            'essencialidade_ml': [],
            'essencialidade_ml_conf': []
        }
        
        if not self.is_trained:
            # Return empty predictions
            n = len(descriptions)
            result['categoria_ml'] = [''] * n
            result['categoria_ml_conf'] = [0.0] * n
            result['natureza_ml'] = [''] * n
            result['natureza_ml_conf'] = [0.0] * n
            result['essencialidade_ml'] = [''] * n
            result['essencialidade_ml_conf'] = [0.0] * n
            return result
        
        # Predict categoria
        if self.categoria_model:
            preds = self.categoria_model.predict(descriptions)
            probs = self.categoria_model.predict_proba(descriptions)
            confs = probs.max(axis=1)
            result['categoria_ml'] = preds.tolist()
            result['categoria_ml_conf'] = confs.tolist()
        else:
            result['categoria_ml'] = [''] * len(descriptions)
            result['categoria_ml_conf'] = [0.0] * len(descriptions)
        
        # Predict natureza
        if self.natureza_model:
            preds = self.natureza_model.predict(descriptions)
            probs = self.natureza_model.predict_proba(descriptions)
            confs = probs.max(axis=1)
            result['natureza_ml'] = preds.tolist()
            result['natureza_ml_conf'] = confs.tolist()
        else:
            result['natureza_ml'] = [''] * len(descriptions)
            result['natureza_ml_conf'] = [0.0] * len(descriptions)
        
        # Predict essencialidade
        if self.essencialidade_model:
            preds = self.essencialidade_model.predict(descriptions)
            probs = self.essencialidade_model.predict_proba(descriptions)
            confs = probs.max(axis=1)
            result['essencialidade_ml'] = preds.tolist()
            result['essencialidade_ml_conf'] = confs.tolist()
        else:
            result['essencialidade_ml'] = [''] * len(descriptions)
            result['essencialidade_ml_conf'] = [0.0] * len(descriptions)
        
        return result
    
    def save(self, filename: str = "ml_classifier.pkl"):
        """Saves trained models to disk."""
        if not self.is_trained:
            logger.warning("Cannot save untrained model")
            return False
        
        model_file = MODEL_PATH / filename
        with open(model_file, 'wb') as f:
            pickle.dump({
                'categoria': self.categoria_model,
                'natureza': self.natureza_model,
                'essencialidade': self.essencialidade_model
            }, f)
        
        logger.info(f"ML models saved to {model_file}")
        return True
    
    def load(self, filename: str = "ml_classifier.pkl"):
        """Loads trained models from disk."""
        model_file = MODEL_PATH / filename
        
        if not model_file.exists():
            logger.warning(f"Model file not found: {model_file}")
            return False
        
        with open(model_file, 'rb') as f:
            models = pickle.load(f)
        
        self.categoria_model = models.get('categoria')
        self.natureza_model = models.get('natureza')
        self.essencialidade_model = models.get('essencialidade')
        self.is_trained = True
        
        logger.info(f"ML models loaded from {model_file}")
        return True


def enrich_with_ml(df: pd.DataFrame, training_file: str = None) -> pd.DataFrame:
    """
    Enriches transactions with ML predictions.
    
    Args:
        df: DataFrame with descricao_norm column
        training_file: Optional CSV file with user corrections for training
        
    Returns:
        DataFrame with ML prediction columns added
    """
    classifier = MLClassifier()
    
    # Try to load pre-trained model
    if classifier.load():
        logger.info("Using pre-trained ML model")
    elif training_file and Path(training_file).exists():
        # Train from file
        training_data = pd.read_csv(training_file)
        if classifier.train_from_corrections(training_data):
            classifier.save()
            logger.info("Trained and saved new ML model")
        else:
            logger.warning("ML training failed, skipping ML predictions")
    else:
        logger.info("No ML model available, skipping ML predictions")
        return df
    
    # Make predictions
    if classifier.is_trained:
        predictions = classifier.predict(df['descricao_norm'])
        
        # Add predictions to dataframe
        for key, values in predictions.items():
            df[key] = values
        
        logger.info(f"Added ML predictions to {len(df)} transactions")
    
    return df


if __name__ == '__main__':
    # Example usage
    print("ML Classifier Agent")
    print("="*70)
    print("\nTo use this agent:")
    print("1. Export corrected transactions from dashboard")
    print("2. Train: python -m src.agents.agent_ml train corrections.csv")
    print("3. Predict: Automatically applied in pipeline if model exists")
