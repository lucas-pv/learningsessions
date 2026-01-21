#!/usr/bin/env python3
"""Validate Dimension 3 (Controlabilidade) implementation."""

import os
import sys
import pandas as pd

sys.path.insert(0, '/Users/lucaspereira/multi_agent_finance')

from src.agents.agent_2_7_controllability import enrich_controllability


def main():
    print("\n" + "="*80)
    print("📊 DIMENSÃO 3: CONTROLABILIDADE (G1-G3)")
    print("="*80 + "\n")
    
    # Load recurrence data
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_recorrencia.csv'
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    print(f"📂 Loading transactions from: {csv_path}")
    df = pd.read_csv(csv_path)
    df['posted_at'] = pd.to_datetime(df['posted_at'])
    print(f"✅ Loaded {len(df)} transactions\n")
    
    # Apply Agent 2.7 (Controllability Classification)
    print("🔍 Applying Agent 2.7: Controllability Classification...")
    df_enriched = enrich_controllability(df)
    print()
    
    # Detailed analysis
    print("\n" + "-"*80)
    print("📊 DISTRIBUIÇÃO POR CONTROLABILIDADE")
    print("-"*80)
    
    for control in ['G1', 'G2', 'G3']:
        subset = df_enriched[df_enriched['controllability'] == control]
        if len(subset) > 0:
            amount_total = subset['amount'].sum()
            desc_map = {
                'G1': 'Não controlável',
                'G2': 'Parcialmente controlável',
                'G3': 'Totalmente controlável'
            }
            print(f"\n{control} - {desc_map[control]}:")
            print(f"  • Transações: {len(subset)} ({len(subset)/len(df_enriched)*100:.1f}%)")
            print(f"  • Valor total: R$ {amount_total:,.2f}")
            print(f"  • Confiança média: {subset['controllability_conf'].mean():.2f}")
            print(f"  • Exemplos:")
            
            for _, row in subset.head(3).iterrows():
                print(f"      - {row['posted_at'].date()} | {row['memo'][:30]:30s} | "
                      f"R$ {row['amount']:8.2f} ({row['categoria'][:15]:15s})")
    
    # Controllability by category
    print("\n" + "-"*80)
    print("📋 CONTROLABILIDADE POR CATEGORIA")
    print("-"*80 + "\n")
    
    for categoria in sorted(df_enriched['categoria'].unique()):
        subset = df_enriched[df_enriched['categoria'] == categoria]
        dist = subset['controllability'].value_counts()
        
        print(f"{categoria}:")
        for control in ['G1', 'G2', 'G3']:
            if control in dist.index:
                count = dist[control]
                pct = (count / len(subset)) * 100
                print(f"  • {control}: {count:2d} tx ({pct:5.1f}%)")
            else:
                print(f"  • {control}:  0 tx (0.0%)")
    
    # Controllability by recurrence
    print("\n" + "-"*80)
    print("🔄 CONTROLABILIDADE × RECORRÊNCIA")
    print("-"*80 + "\n")
    
    print("   |        G1       |        G2       |        G3       |")
    print("---|-----------------|-----------------|-----------------|")
    
    for recur in ['R1', 'R2', 'R3']:
        r_subset = df_enriched[df_enriched['recorrencia'] == recur]
        g1_count = len(r_subset[r_subset['controllability'] == 'G1'])
        g2_count = len(r_subset[r_subset['controllability'] == 'G2'])
        g3_count = len(r_subset[r_subset['controllability'] == 'G3'])
        
        print(f" {recur} | {g1_count:3d} ({g1_count/len(r_subset)*100:5.1f}%) | "
              f"{g2_count:3d} ({g2_count/len(r_subset)*100:5.1f}%) | "
              f"{g3_count:3d} ({g3_count/len(r_subset)*100:5.1f}%)")
    
    # Top non-controllable (G1)
    print("\n" + "-"*80)
    print("🚫 TOP 10 TRANSAÇÕES NÃO CONTROLÁVEIS (G1)")
    print("-"*80 + "\n")
    
    g1_df = df_enriched[df_enriched['controllability'] == 'G1']
    if len(g1_df) > 0:
        g1_sorted = g1_df.sort_values('amount', ascending=True).head(10)
        for idx, (_, row) in enumerate(g1_sorted.iterrows(), 1):
            print(f"{idx:2d}. {row['memo'][:35]:35s} | "
                  f"R$ {row['amount']:8.2f} | {row['recorrencia']} | {row['categoria']}")
    
    # Top discretionary (G3)
    print("\n" + "-"*80)
    print("🎯 TOP 10 TRANSAÇÕES DISCRETIONÁRIAS (G3)")
    print("-"*80 + "\n")
    
    g3_df = df_enriched[df_enriched['controllability'] == 'G3']
    if len(g3_df) > 0:
        g3_sorted = g3_df.sort_values('amount', ascending=False).head(10)
        for idx, (_, row) in enumerate(g3_sorted.iterrows(), 1):
            print(f"{idx:2d}. {row['memo'][:35]:35s} | "
                  f"R$ {row['amount']:8.2f} | {row['recorrencia']} | {row['categoria']}")
    
    # Overall summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL: DIMENSÃO 3 (CONTROLABILIDADE)")
    print("="*80)
    
    g1_count = len(df_enriched[df_enriched['controllability'] == 'G1'])
    g2_count = len(df_enriched[df_enriched['controllability'] == 'G2'])
    g3_count = len(df_enriched[df_enriched['controllability'] == 'G3'])
    
    g1_amount = df_enriched[df_enriched['controllability'] == 'G1']['amount'].sum()
    g2_amount = df_enriched[df_enriched['controllability'] == 'G2']['amount'].sum()
    g3_amount = df_enriched[df_enriched['controllability'] == 'G3']['amount'].sum()
    
    print(f"\n📊 Distribuição por quantidade:")
    print(f"  • G1 (Não controlável):     {g1_count:3d} tx ({g1_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • G2 (Parcialmente):        {g2_count:3d} tx ({g2_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • G3 (Totalmente):          {g3_count:3d} tx ({g3_count/len(df_enriched)*100:5.1f}%)")
    
    print(f"\n💰 Distribuição por valor:")
    print(f"  • G1: R$ {g1_amount:11.2f} ({g1_amount/(g1_amount+g2_amount+g3_amount)*100:5.1f}%)")
    print(f"  • G2: R$ {g2_amount:11.2f} ({g2_amount/(g1_amount+g2_amount+g3_amount)*100:5.1f}%)")
    print(f"  • G3: R$ {g3_amount:11.2f} ({g3_amount/(g1_amount+g2_amount+g3_amount)*100:5.1f}%)")
    
    print(f"\n✨ Estatísticas:")
    print(f"  • Total de transações: {len(df_enriched)}")
    print(f"  • Confiança média: {df_enriched['controllability_conf'].mean():.2f}")
    
    # Export to CSV
    output_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_controlabilidade.csv'
    df_enriched.to_csv(output_path, index=False)
    print(f"\n📁 Exportado para: {output_path}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
