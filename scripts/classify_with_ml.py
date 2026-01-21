#!/usr/bin/env python3
"""
Script para classificar transações usando APENAS modelos ML.

Este script substitui o pipeline baseado em regras por ML puro:
- Carrega modelos ML treinados
- Classifica todas as transações do banco
- Atualiza o banco com as predições ML
"""

import sys
from pathlib import Path

# Adicionar root ao path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
from src.storage.models import get_session, Transaction
from src.ml.multi_dimension_classifier import MultiDimensionClassifier
from datetime import datetime


def classify_with_ml():
    """Classifica todas as transações usando modelos ML."""
    
    print("=" * 70)
    print("🤖 CLASSIFICAÇÃO ML - Sistema Puro de Machine Learning")
    print("=" * 70)
    print()
    
    # 1. Carregar modelos ML
    print("📂 Carregando modelos ML...")
    classifier = MultiDimensionClassifier()
    
    if not classifier.load():
        print("❌ Modelos ML não encontrados!")
        print("💡 Execute primeiro: python scripts/train_ml_models.py")
        return 1
    
    print(f"✅ {len(classifier.models)} modelos carregados")
    print(f"📅 Treinados em: {classifier.training_date}")
    print()
    
    # 2. Carregar transações do banco
    print("📊 Carregando transações do banco...")
    db_url = "sqlite:///data/finance.db"
    session = get_session(db_url)
    transactions = session.query(Transaction).all()
    
    if not transactions:
        print("❌ Nenhuma transação encontrada no banco")
        session.close()
        return 1
    
    print(f"✅ {len(transactions)} transações carregadas")
    print()
    
    # 3. Preparar DataFrame
    data = []
    for tx in transactions:
        data.append({
            'dedupe_key': tx.dedupe_key,
            'descricao_norm': (tx.description_raw or '').upper().strip(),
            'row_id': tx.id
        })
    
    df = pd.DataFrame(data)
    
    # 4. Predizer com ML
    print("🔮 Executando predições ML para 9 dimensões...")
    print("-" * 70)
    
    df_predicted = classifier.predict(df)
    
    # Mostrar confiança média por dimensão
    for dimension in classifier.DIMENSIONS:
        if dimension in classifier.models:
            conf_col = f'{dimension}_ml_conf'
            if conf_col in df_predicted.columns:
                avg_conf = df_predicted[conf_col].mean()
                print(f"   {dimension:20s} confiança média: {avg_conf:.1%}")
    
    print("-" * 70)
    print()
    
    # 5. Atualizar banco de dados
    print("💾 Salvando predições no banco de dados...")
    
    updated_count = 0
    for idx, row in df_predicted.iterrows():
        dedupe_key = row['dedupe_key']
        
        tx = session.query(Transaction).filter(
            Transaction.dedupe_key == dedupe_key
        ).first()
        
        if tx:
            # Atualizar com predições ML
            for dimension in classifier.DIMENSIONS:
                ml_col = f'{dimension}_ml'
                if ml_col in row and pd.notna(row[ml_col]) and row[ml_col] != '':
                    setattr(tx, dimension, row[ml_col])
            
            updated_count += 1
            
            if updated_count % 50 == 0:
                print(f"   ✓ {updated_count} transações atualizadas...")
    
    session.commit()
    session.close()
    
    print(f"✅ {updated_count} transações atualizadas no banco")
    print()
    
    # 6. Salvar CSV com resultados
    output_csv = Path(f"data/outputs/ml_pure_classification_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    
    # Preparar CSV com todas as colunas
    df_export = df_predicted.copy()
    
    # Adicionar colunas de confiança
    for dimension in classifier.DIMENSIONS:
        ml_col = f'{dimension}_ml'
        conf_col = f'{dimension}_ml_conf'
        
        if ml_col in df_export.columns:
            df_export[dimension] = df_export[ml_col]
        
        if conf_col in df_export.columns:
            df_export[f'{dimension}_conf'] = df_export[conf_col]
    
    df_export.to_csv(output_csv, index=False, encoding='utf-8')
    print(f"📄 CSV exportado: {output_csv}")
    print()
    
    # 7. Estatísticas finais
    print("=" * 70)
    print("📊 ESTATÍSTICAS DA CLASSIFICAÇÃO")
    print("=" * 70)
    
    for dimension in classifier.DIMENSIONS:
        if dimension in classifier.models:
            ml_col = f'{dimension}_ml'
            if ml_col in df_predicted.columns:
                unique_values = df_predicted[ml_col].nunique()
                most_common = df_predicted[ml_col].value_counts().head(3)
                
                print(f"\n{dimension.upper()}:")
                print(f"  Classes preditas: {unique_values}")
                print(f"  Top 3:")
                for val, count in most_common.items():
                    pct = count / len(df_predicted) * 100
                    print(f"    • {val}: {count} ({pct:.1f}%)")
    
    print()
    print("=" * 70)
    print("✅ CLASSIFICAÇÃO ML CONCLUÍDA!")
    print("=" * 70)
    
    return 0


if __name__ == "__main__":
    try:
        sys.exit(classify_with_ml())
    except Exception as e:
        print()
        print("=" * 70)
        print("❌ ERRO NA CLASSIFICAÇÃO")
        print("=" * 70)
        print(f"Erro: {str(e)}")
        print()
        
        import traceback
        traceback.print_exc()
        
        sys.exit(1)
