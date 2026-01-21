#!/usr/bin/env python3
"""Generate Dimension 3 (Controlabilidade) report."""

import os
import pandas as pd

def main():
    print("\n" + "="*80)
    print("✅ INTEGRAÇÃO COMPLETA: CATEGORIA + RECORRÊNCIA + CONTROLABILIDADE")
    print("="*80 + "\n")
    
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_controlabilidade.csv'
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    
    # 1. Distribution by controllability
    print("📊 DIMENSÃO: CONTROLABILIDADE (G1-G3)")
    print("-" * 80)
    
    for control in ['G1', 'G2', 'G3']:
        subset = df[df['controllability'] == control]
        if len(subset) > 0:
            total_value = subset['amount'].sum()
            conf = subset['controllability_conf'].mean()
            
            desc_map = {
                'G1': 'Não controlável',
                'G2': 'Parcialmente controlável',
                'G3': 'Totalmente controlável'
            }
            
            print(f"  {control}:  {len(subset):3d} tx ({len(subset)/len(df)*100:5.1f}%) | "
                  f"R$ {total_value:11.2f} | {desc_map[control]:25s} | conf: {conf:.2f}")
    
    # 2. Distribution by category and controllability
    print("\n📋 DISTRIBUIÇÃO: CATEGORIA × CONTROLABILIDADE")
    print("-" * 80)
    
    categories = sorted(df['categoria'].unique())
    for cat in categories:
        subset = df[df['categoria'] == cat]
        dist = subset['controllability'].value_counts()
        
        g1 = dist.get('G1', 0)
        g2 = dist.get('G2', 0)
        g3 = dist.get('G3', 0)
        total = len(subset)
        
        print(f"  {cat:20s}: G1={g1:2d} G2={g2:2d} G3={g3:2d} | Total: {total:3d}")
    
    # 3. Controllability by recurrence
    print("\n🔄 DISTRIBUIÇÃO: RECORRÊNCIA × CONTROLABILIDADE")
    print("-" * 80)
    
    print(f"   |        G1       |        G2       |        G3       |")
    print(f"---|-----------------|-----------------|-----------------|")
    
    for recur in ['R1', 'R2', 'R3']:
        r_subset = df[df['recorrencia'] == recur]
        g1 = len(r_subset[r_subset['controllability'] == 'G1'])
        g2 = len(r_subset[r_subset['controllability'] == 'G2'])
        g3 = len(r_subset[r_subset['controllability'] == 'G3'])
        total = len(r_subset)
        
        print(f" {recur} | {g1:3d} ({g1/total*100:5.1f}%) | "
              f"{g2:3d} ({g2/total*100:5.1f}%) | "
              f"{g3:3d} ({g3/total*100:5.1f}%)")
    
    # 4. Value impact
    print("\n💰 IMPACTO FINANCEIRO POR CONTROLABILIDADE")
    print("-" * 80)
    
    for control in ['G1', 'G2', 'G3']:
        subset = df[df['controllability'] == control]
        total_value = subset['amount'].sum()
        avg_value = subset['amount'].mean()
        
        print(f"  {control}: R$ {total_value:11.2f} | Média: R$ {avg_value:8.2f}")
    
    # 5. Top items by control level
    print("\n🎯 TOP OPORTUNIDADES DE CONTROLE")
    print("-" * 80)
    
    # G1: Unavoidable costs
    g1_df = df[df['controllability'] == 'G1']
    if len(g1_df) > 0:
        print(f"\n  G1 - CUSTOS INEVITÁVEIS (R$ {g1_df['amount'].sum():.2f}):")
        for _, row in g1_df.nlargest(3, 'amount', keep='all').iterrows():
            print(f"    • {row['memo'][:40]:40s} | R$ {row['amount']:8.2f}")
    
    # G2: Optimization opportunities
    g2_df = df[df['controllability'] == 'G2']
    if len(g2_df) > 0:
        print(f"\n  G2 - OPORTUNIDADES DE OTIMIZAÇÃO (R$ {g2_df['amount'].sum():.2f}):")
        for _, row in g2_df.nlargest(3, 'amount', keep='all').iterrows():
            print(f"    • {row['memo'][:40]:40s} | R$ {row['amount']:8.2f} | {row['recorrencia']}")
    
    # G3: Discretionary spending
    g3_df = df[df['controllability'] == 'G3']
    if len(g3_df) > 0:
        print(f"\n  G3 - DESPESAS DISCRICIONÁRIAS (R$ {g3_df['amount'].sum():.2f}):")
        for _, row in g3_df.nsmallest(3, 'amount', keep='all').iterrows():
            print(f"    • {row['memo'][:40]:40s} | R$ {row['amount']:8.2f} | {row['recorrencia']}")
    
    # 6. Summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL")
    print("="*80)
    
    g1_count = len(df[df['controllability'] == 'G1'])
    g2_count = len(df[df['controllability'] == 'G2'])
    g3_count = len(df[df['controllability'] == 'G3'])
    
    g1_value = df[df['controllability'] == 'G1']['amount'].sum()
    g2_value = df[df['controllability'] == 'G2']['amount'].sum()
    g3_value = df[df['controllability'] == 'G3']['amount'].sum()
    
    print(f"\n  • Total: {len(df)} transações")
    print(f"  • Controlabilidades: 3 tipos (G1, G2, G3)")
    print(f"    - G1: {g1_count} tx ({g1_count/len(df)*100:.1f}%) | R$ {g1_value:11.2f}")
    print(f"    - G2: {g2_count} tx ({g2_count/len(df)*100:.1f}%) | R$ {g2_value:11.2f}")
    print(f"    - G3: {g3_count} tx ({g3_count/len(df)*100:.1f}%) | R$ {g3_value:11.2f}")
    print(f"  • Confiança média: {df['controllability_conf'].mean():.2f}")
    
    print(f"\n📈 Insights:")
    print(f"  • Spend controlável (G2+G3): {(g2_count+g3_count)/len(df)*100:.1f}% das tx")
    print(f"  • Spend controlável (G3 puro): {g3_count/len(df)*100:.1f}% das tx")
    print(f"  • Oportunidade de redução: R$ {g2_value + g3_value:.2f}")
    print()


if __name__ == "__main__":
    main()
