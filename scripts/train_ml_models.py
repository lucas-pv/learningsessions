#!/usr/bin/env python3
"""
Script para treinar modelos ML usando todas as transações do banco.

Este script:
1. Carrega todas as transações classificadas do banco
2. Treina 9 modelos ML (um para cada dimensão)
3. Salva os modelos treinados em data/models/
4. Gera relatório de métricas

Uso:
    python scripts/train_ml_models.py
"""

import sys
from pathlib import Path

# Adicionar root ao path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from src.ml.multi_dimension_classifier import train_from_database


def main():
    print("=" * 70)
    print("🤖 TREINAMENTO DE MODELOS ML - Multi-Dimension Classifier")
    print("=" * 70)
    print()
    print("📋 Este script irá:")
    print("   1. Carregar todas as transações do banco de dados")
    print("   2. Treinar 7 modelos ML (categoria, subcategoria, natureza, etc.)")
    print("   3. Avaliar acurácia de cada modelo")
    print("   4. Salvar modelos em data/models/")
    print()
    print("=" * 70)
    print()
    
    try:
        # Treinar modelos
        classifier = train_from_database()
        
        # Mostrar resumo
        summary = classifier.get_summary()
        
        print()
        print("=" * 70)
        print("📊 RESUMO DO TREINAMENTO")
        print("=" * 70)
        print(f"✅ Modelos treinados: {len(summary['dimensions_trained'])}/{len(classifier.DIMENSIONS)}")
        print(f"📅 Data: {summary['training_date']}")
        print(f"📈 Amostras: {summary['training_samples']}")
        print()
        
        if summary['metrics']:
            print("🎯 ACURÁCIA POR DIMENSÃO:")
            print("-" * 70)
            for dim, metrics in summary['metrics'].items():
                acc = metrics['accuracy']
                n_classes = metrics['n_classes']
                n_train = metrics['n_train']
                
                # Emoji baseado na acurácia
                if acc >= 0.90:
                    emoji = "🟢"
                elif acc >= 0.75:
                    emoji = "🟡"
                else:
                    emoji = "🔴"
                
                print(f"{emoji} {dim:20s} {acc:6.1%}  ({n_classes} classes, {n_train} treino)")
            print("-" * 70)
        
        print()
        print("💾 Modelos salvos em: data/models/multi_dimension_classifier.pkl")
        print("📊 Métricas salvas em: data/models/training_metrics.json")
        print()
        print("=" * 70)
        print("✅ TREINAMENTO CONCLUÍDO COM SUCESSO!")
        print("=" * 70)
        
        return 0
        
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERRO NO TREINAMENTO")
        print("=" * 70)
        print(f"Erro: {str(e)}")
        print()
        
        import traceback
        traceback.print_exc()
        
        return 1


if __name__ == "__main__":
    sys.exit(main())
