#!/usr/bin/env python3
"""Generate Dimension 2 (Recorrência) report."""

import os
import pandas as pd

def main():
    print("\n" + "="*80)
    print("✅ INTEGRAÇÃO COMPLETA: CATEGORIA SIMPLES + RECORRÊNCIA (R)")
    print("="*80 + "\n")
    
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_recorrencia.csv'
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    
    # 1. Distribution by recurrence
    print("📊 DIMENSÃO: RECORRÊNCIA (R1-R3)")
    print("-" * 80)
    
    for recur in ['R1', 'R2', 'R3']:
        subset = df[df['recorrencia'] == recur]
        if len(subset) > 0:
            total_value = subset['amount'].sum()
            conf = subset['recorrencia_conf'].mean()
            
            desc_map = {
                'R1': 'Fixa recorrente',
                'R2': 'Variável recorrente',
                'R3': 'Pontual'
            }
            
            print(f"  {recur}:  {len(subset):3d} tx ({len(subset)/len(df)*100:5.1f}%) | "
                  f"R$ {total_value:11.2f} | {desc_map[recur]:20s} | conf: {conf:.2f}")
    
    # 2. Distribution by category and recurrence
    print("\n📋 DISTRIBUIÇÃO: CATEGORIA × RECORRÊNCIA")
    print("-" * 80)
    
    categories = sorted(df['categoria'].unique())
    for cat in categories:
        subset = df[df['categoria'] == cat]
        dist = subset['recorrencia'].value_counts()
        
        r1 = dist.get('R1', 0)
        r2 = dist.get('R2', 0)
        r3 = dist.get('R3', 0)
        total = len(subset)
        
        print(f"  {cat:20s}: R1={r1:2d} R2={r2:2d} R3={r3:2d} | Total: {total:3d}")
    
    # 3. Frequency distribution
    print("\n📅 DISTRIBUIÇÃO: FREQUÊNCIAS ESTIMADAS")
    print("-" * 80)
    
    freq_dist = df['frequencia_estimada'].value_counts().sort_values(ascending=False)
    for freq, count in freq_dist.items():
        pct = (count / len(df)) * 100
        print(f"  {freq:12s}: {count:3d} tx ({pct:5.1f}%)")
    
    # 4. Top recurring patterns
    print("\n🔄 TOP PADRÕES RECORRENTES")
    print("-" * 80)
    
    # Top R1
    r1_df = df[df['recorrencia'] == 'R1']
    r1_memos = r1_df.groupby('memo').size().sort_values(ascending=False)
    
    if len(r1_memos) > 0:
        print(f"\n  R1 (Fixas):")
        for idx, (memo, count) in enumerate(r1_memos.head(5).items(), 1):
            row = r1_df[r1_df['memo'] == memo].iloc[0]
            print(f"    {idx}. {memo:35s} | {count}x | R$ {row['amount']:8.2f}")
    
    # Top R2
    r2_df = df[df['recorrencia'] == 'R2']
    r2_memos = r2_df.groupby('memo').size().sort_values(ascending=False)
    
    if len(r2_memos) > 0:
        print(f"\n  R2 (Variáveis):")
        for idx, (memo, count) in enumerate(r2_memos.head(5).items(), 1):
            rows = r2_df[r2_df['memo'] == memo]
            print(f"    {idx}. {memo:35s} | {count}x | R$ {rows['amount'].min():8.2f} a {rows['amount'].max():8.2f}")
    
    # 5. Summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL")
    print("="*80)
    
    r1_count = len(df[df['recorrencia'] == 'R1'])
    r2_count = len(df[df['recorrencia'] == 'R2'])
    r3_count = len(df[df['recorrencia'] == 'R3'])
    
    print(f"\n  • Total: {len(df)} transações")
    print(f"  • Recorrências detectadas: 3 tipos (R1, R2, R3)")
    print(f"    - R1: {r1_count} tx ({r1_count/len(df)*100:.1f}%)")
    print(f"    - R2: {r2_count} tx ({r2_count/len(df)*100:.1f}%)")
    print(f"    - R3: {r3_count} tx ({r3_count/len(df)*100:.1f}%)")
    print(f"  • Frequências encontradas: {df['frequencia_estimada'].nunique()}")
    print(f"  • Confiança média: {df['recorrencia_conf'].mean():.2f}")
    print()


if __name__ == "__main__":
    main()
