#!/usr/bin/env python3
"""Validate Dimension 2 (Recorrência) implementation."""

import os
import sys
import pandas as pd
from datetime import datetime

# Add project root to path
sys.path.insert(0, '/Users/lucaspereira/multi_agent_finance')

from src.agents.agent_2_6_recurrence import enrich_recurrence


def main():
    print("\n" + "="*80)
    print("📊 DIMENSÃO 2: RECORRÊNCIA (R1, R2, R3)")
    print("="*80 + "\n")
    
    # Load current classifications
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_controlltower.csv'
    if not os.path.exists(csv_path):
        csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_categorizadas.csv'
    
    print(f"📂 Loading transactions from: {csv_path}")
    df = pd.read_csv(csv_path)
    df['posted_at'] = pd.to_datetime(df['posted_at'])
    print(f"✅ Loaded {len(df)} transactions\n")
    
    # Apply Agent 2.6 (Recurrence Detection)
    print("🔍 Applying Agent 2.6: Recurrence Detection...")
    df_enriched = enrich_recurrence(df)
    print()
    
    # Detailed analysis
    print("\n" + "-"*80)
    print("📊 DISTRIBUIÇÃO POR RECORRÊNCIA")
    print("-"*80)
    
    for recur in ['R1', 'R2', 'R3']:
        subset = df_enriched[df_enriched['recorrencia'] == recur]
        if len(subset) > 0:
            amount_total = subset['amount'].sum()
            print(f"\n{recur}:")
            print(f"  • Transações: {len(subset)} ({len(subset)/len(df_enriched)*100:.1f}%)")
            print(f"  • Valor total: R$ {amount_total:,.2f}")
            print(f"  • Confiança média: {subset['recorrencia_conf'].mean():.2f}")
            print(f"  • Exemplos:")
            
            for _, row in subset.head(3).iterrows():
                print(f"      - {row['posted_at'].date()} | {row['memo'][:30]:30s} | "
                      f"R$ {row['amount']:8.2f} | {row['frequencia_estimada']:10s} "
                      f"({row['recorrencia_conf']:.2f})")
    
    # Recurrence by category
    print("\n" + "-"*80)
    print("📋 RECORRÊNCIA POR CATEGORIA")
    print("-"*80 + "\n")
    
    for categoria in sorted(df_enriched['categoria'].unique()):
        subset = df_enriched[df_enriched['categoria'] == categoria]
        dist = subset['recorrencia'].value_counts()
        
        print(f"{categoria}:")
        for recur in ['R1', 'R2', 'R3']:
            if recur in dist.index:
                count = dist[recur]
                pct = (count / len(subset)) * 100
                print(f"  • {recur}: {count:2d} tx ({pct:5.1f}%)")
            else:
                print(f"  • {recur}:  0 tx (0.0%)")
    
    # Top recurring transactions (R1)
    print("\n" + "-"*80)
    print("🔁 TOP 15 TRANSAÇÕES FIXAS RECORRENTES (R1)")
    print("-"*80 + "\n")
    
    r1_memos = df_enriched[df_enriched['recorrencia'] == 'R1'].groupby('memo').size().sort_values(ascending=False)
    
    for idx, (memo, count) in enumerate(r1_memos.head(15).items(), 1):
        subset = df_enriched[df_enriched['memo'] == memo]
        amount = subset['amount'].iloc[0]
        freq = subset['frequencia_estimada'].iloc[0]
        print(f"{idx:2d}. {memo:40s} | {count:2d}x | "
              f"R$ {amount:8.2f} | {freq:10s}")
    
    # Variable recurrent (R2)
    print("\n" + "-"*80)
    print("📈 TOP 10 TRANSAÇÕES VARIÁVEIS RECORRENTES (R2)")
    print("-"*80 + "\n")
    
    r2_memos = df_enriched[df_enriched['recorrencia'] == 'R2'].groupby('memo').size().sort_values(ascending=False)
    
    for idx, (memo, count) in enumerate(r2_memos.head(10).items(), 1):
        subset = df_enriched[df_enriched['memo'] == memo]
        amount_min = subset['amount'].min()
        amount_max = subset['amount'].max()
        freq = subset['frequencia_estimada'].iloc[0]
        print(f"{idx:2d}. {memo:40s} | {count:2d}x | "
              f"R$ {amount_min:8.2f} a {amount_max:8.2f} | {freq:10s}")
    
    # Overall summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL: DIMENSÃO 2 (RECORRÊNCIA)")
    print("="*80)
    
    r1_count = len(df_enriched[df_enriched['recorrencia'] == 'R1'])
    r2_count = len(df_enriched[df_enriched['recorrencia'] == 'R2'])
    r3_count = len(df_enriched[df_enriched['recorrencia'] == 'R3'])
    
    print(f"\n📊 Distribuição:")
    print(f"  • R1 (Fixa recorrente):     {r1_count:3d} tx ({r1_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • R2 (Variável recorrente): {r2_count:3d} tx ({r2_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • R3 (Pontual):             {r3_count:3d} tx ({r3_count/len(df_enriched)*100:5.1f}%)")
    
    print(f"\n✨ Estatísticas:")
    print(f"  • Total de transações: {len(df_enriched)}")
    print(f"  • Frequências encontradas: {df_enriched['frequencia_estimada'].nunique()}")
    print(f"  • Confiança média: {df_enriched['recorrencia_conf'].mean():.2f}")
    
    
    # Export to CSV
    output_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_recorrencia.csv'
    df_enriched.to_csv(output_path, index=False)
    print(f"\n📁 Exportado para: {output_path}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
