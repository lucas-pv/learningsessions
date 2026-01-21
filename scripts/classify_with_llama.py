#!/usr/bin/env python3
"""
Script para classificar transações usando Llama 3 local (GenAI).

Este script substitui o classificador ML inicial por um LLM local:
- Carrega transações não classificadas do banco
- Usa Llama 3 para classificar (zero-shot)
- Atualiza banco com classificações GenAI
- Marca como "pendente de revisão" para validação no dashboard

Uso:
    python scripts/classify_with_llama.py [--all] [--model MODEL_NAME]
    
    --all: Re-classificar TODAS transações (mesmo já classificadas)
    --model: Nome do modelo (default: meta-llama/Llama-3.2-3B-Instruct)
"""

import sys
from pathlib import Path
import argparse

# Adicionar root ao path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

import pandas as pd
from src.storage.models import get_session, Transaction
from src.agents.agent_llama import LlamaClassifier
from datetime import datetime


def classify_with_llama(classify_all: bool = False, model_name: str = None):
    """
    Classifica transações usando Llama local.
    
    Args:
        classify_all: Se True, re-classifica tudo. Se False, apenas não-classificadas.
        model_name: Nome do modelo Llama
    """
    print("=" * 70)
    print("🦙 CLASSIFICAÇÃO COM LLAMA LOCAL (GenAI)")
    print("=" * 70)
    print()
    print("ℹ️  Registros já confirmados (✅) serão preservados")
    print()
    
    # 1. Carregar transações do banco
    print("📊 Carregando transações do banco...")
    db_url = "sqlite:///data/finance.db"
    session = get_session(db_url)
    
    if classify_all:
        # Todas as transações NÃO CONFIRMADAS
        transactions = session.query(Transaction).filter(
            Transaction.classification_confirmed != 1
        ).all()
        print(f"✅ {len(transactions)} transações carregadas (não confirmadas)")
    else:
        # Apenas não-classificadas ou "Outros" E não confirmadas
        transactions = session.query(Transaction).filter(
            (Transaction.classification_confirmed != 1) &
            (
                (Transaction.categoria == None) | 
                (Transaction.categoria == '') |
                (Transaction.categoria == 'Outros')
            )
        ).all()
        print(f"✅ {len(transactions)} transações não classificadas")
    
    if not transactions:
        print("ℹ️  Nenhuma transação para classificar")
        session.close()
        return 0
    
    print()
    
    # 2. Preparar DataFrame
    data = []
    for tx in transactions:
        data.append({
            'dedupe_key': tx.dedupe_key,
            'descricao_norm': (tx.description_raw or '').upper().strip(),
            'row_id': tx.id
        })
    
    df = pd.DataFrame(data)
    
    # 3. Carregar modelo Llama
    print("🦙 Carregando modelo Llama...")
    classifier = LlamaClassifier(model_name=model_name) if model_name else LlamaClassifier()
    classifier.load_model()
    print()
    
    # 4. Classificar com GenAI
    print(f"🔮 Classificando {len(df)} transações com GenAI...")
    print("-" * 70)
    
    results = classifier.classify_batch(df.to_dict('records'), show_progress=True)
    
    print("-" * 70)
    print()
    
    # 5. Atualizar banco de dados
    print("💾 Salvando classificações no banco...")
    
    updated_count = 0
    for result in results:
        dedupe_key = result['dedupe_key']
        
        tx = session.query(Transaction).filter(
            Transaction.dedupe_key == dedupe_key
        ).first()
        
        if tx:
            # Atualizar com classificações GenAI
            tx.categoria = result['categoria']
            tx.subcategoria = result.get('subcategoria', '')
            tx.natureza = result['natureza']
            tx.recorrencia = result['recorrencia']
            tx.essencialidade = result['essencialidade']
            tx.impacto_futuro = result['impacto_futuro']
            tx.grau_controle = result['grau_controle']
            
            # Marcar como NÃO confirmado (precisa de revisão)
            tx.classification_confirmed = 0
            tx.classification_confirmed_at = None
            
            updated_count += 1
            
            if updated_count % 50 == 0:
                print(f"   ✓ {updated_count} transações atualizadas...")
                session.commit()  # Commit parcial
    
    session.commit()
    session.close()
    
    print(f"✅ {updated_count} transações atualizadas no banco")
    print()
    
    # 6. Salvar CSV com resultados
    output_csv = Path(f"data/outputs/llama_classification_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv")
    
    df_export = pd.DataFrame(results)
    df_export.to_csv(output_csv, index=False, encoding='utf-8')
    print(f"📄 CSV exportado: {output_csv}")
    print()
    
    # 7. Estatísticas finais
    print("=" * 70)
    print("📊 ESTATÍSTICAS DA CLASSIFICAÇÃO")
    print("=" * 70)
    
    df_results = pd.DataFrame(results)
    
    for dimension in ['categoria', 'natureza', 'recorrencia', 'essencialidade', 
                      'impacto_futuro', 'grau_controle']:
        if dimension in df_results.columns:
            unique_values = df_results[dimension].nunique()
            most_common = df_results[dimension].value_counts().head(3)
            
            print(f"\n{dimension.upper()}:")
            print(f"  Classes preditas: {unique_values}")
            print(f"  Top 3:")
            for val, count in most_common.items():
                pct = (count / len(df_results)) * 100
                print(f"    • {val}: {count} ({pct:.1f}%)")
    
    print()
    print("=" * 70)
    print("✅ CLASSIFICAÇÃO LLAMA CONCLUÍDA!")
    print("=" * 70)
    print()
    print("📋 PRÓXIMO PASSO:")
    print("   Revise as classificações no dashboard:")
    print("   $ streamlit run apps/app_ml_review.py")
    print()
    
    return 0


def main():
    parser = argparse.ArgumentParser(
        description="Classifica transações usando Llama 3 local (GenAI)"
    )
    
    parser.add_argument(
        '--all',
        action='store_true',
        help='Re-classificar TODAS transações (default: apenas não-classificadas)'
    )
    
    parser.add_argument(
        '--model',
        type=str,
        default=None,
        help='Nome do modelo Llama (default: meta-llama/Llama-3.2-3B-Instruct)'
    )
    
    args = parser.parse_args()
    
    try:
        exit_code = classify_with_llama(
            classify_all=args.all,
            model_name=args.model
        )
        sys.exit(exit_code)
        
    except Exception as e:
        print(f"\n❌ Erro: {e}", file=sys.stderr)
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()
