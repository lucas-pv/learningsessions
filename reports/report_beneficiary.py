#!/usr/bin/env python3
"""Generate Dimension 4 (Beneficiário) report."""

import os
import pandas as pd

def main():
    print("\n" + "="*80)
    print("✅ INTEGRAÇÃO COMPLETA: CATEGORIA + RECORRÊNCIA + CONTROLABILIDADE + BENEFICIÁRIO")
    print("="*80 + "\n")
    
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_beneficiario.csv'
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    df = pd.read_csv(csv_path)
    
    # 1. Distribution by beneficiary
    print("📊 DIMENSÃO: BENEFICIÁRIO (B1-B4)")
    print("-" * 80)
    
    for benef in ['B1', 'B2', 'B3', 'B4']:
        subset = df[df['beneficiario'] == benef]
        if len(subset) > 0 or benef in ['B1', 'B2', 'B3', 'B4']:
            count = len(subset)
            pct = (count / len(df)) * 100 if len(df) > 0 else 0
            total_value = subset['amount'].sum() if len(subset) > 0 else 0
            conf = subset['beneficiario_conf'].mean() if len(subset) > 0 else 0
            
            desc_map = {
                'B1': 'Você (pessoal)',
                'B2': 'Crianças (dependentes)',
                'B3': 'Família (parentes)',
                'B4': 'Terceiros (externos)'
            }
            
            if count > 0:
                print(f"  {benef}:  {count:3d} tx ({pct:5.1f}%) | R$ {total_value:11.2f} | {desc_map[benef]:25s} | conf: {conf:.2f}")
    
    # 2. Top transactions by beneficiary
    print("\n📋 TRANSAÇÕES POR BENEFICIÁRIO")
    print("-" * 80)
    
    print(f"\nB1 - VOCÊ (Pessoal): {len(df[df['beneficiario']=='B1'])} tx")
    print(f"  Maior saída: ", end="")
    b1_saidas = df[(df['beneficiario']=='B1') & (df['amount'] < 0)].nsmallest(1, 'amount')
    if len(b1_saidas) > 0:
        row = b1_saidas.iloc[0]
        print(f"{row['memo'][:35]:35s} | R$ {row['amount']:8.2f}")
    else:
        print("N/A")
    
    print(f"  Maior entrada: ", end="")
    b1_entradas = df[(df['beneficiario']=='B1') & (df['amount'] > 0)].nlargest(1, 'amount')
    if len(b1_entradas) > 0:
        row = b1_entradas.iloc[0]
        print(f"{row['memo'][:35]:35s} | R$ {row['amount']:8.2f}")
    else:
        print("N/A")
    
    print(f"\nB3 - FAMÍLIA: {len(df[df['beneficiario']=='B3'])} tx")
    print(f"  Total: R$ {df[df['beneficiario']=='B3']['amount'].sum():.2f}")
    print(f"  Exemplos:")
    for _, row in df[df['beneficiario']=='B3'].nlargest(3, 'amount').iterrows():
        print(f"    • {row['memo'][:35]:35s} | R$ {row['amount']:8.2f}")
    
    print(f"\nB4 - TERCEIROS: {len(df[df['beneficiario']=='B4'])} tx")
    print(f"  Total: R$ {df[df['beneficiario']=='B4']['amount'].sum():.2f}")
    print(f"  Exemplos:")
    for _, row in df[df['beneficiario']=='B4'].nsmallest(3, 'amount').iterrows():
        print(f"    • {row['memo'][:35]:35s} | R$ {row['amount']:8.2f}")
    
    # 3. Summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL")
    print("="*80)
    
    b1_count = len(df[df['beneficiario'] == 'B1'])
    b2_count = len(df[df['beneficiario'] == 'B2'])
    b3_count = len(df[df['beneficiario'] == 'B3'])
    b4_count = len(df[df['beneficiario'] == 'B4'])
    
    b1_value = df[df['beneficiario'] == 'B1']['amount'].sum()
    b2_value = df[df['beneficiario'] == 'B2']['amount'].sum()
    b3_value = df[df['beneficiario'] == 'B3']['amount'].sum()
    b4_value = df[df['beneficiario'] == 'B4']['amount'].sum()
    
    print(f"\n  • Total: {len(df)} transações")
    print(f"  • Beneficiários encontrados: {df['beneficiario'].nunique()}")
    print(f"    - B1: {b1_count} tx ({b1_count/len(df)*100:.1f}%) | R$ {b1_value:11.2f}")
    print(f"    - B2: {b2_count} tx ({b2_count/len(df)*100:.1f}%) | R$ {b2_value:11.2f}")
    print(f"    - B3: {b3_count} tx ({b3_count/len(df)*100:.1f}%) | R$ {b3_value:11.2f}")
    print(f"    - B4: {b4_count} tx ({b4_count/len(df)*100:.1f}%) | R$ {b4_value:11.2f}")
    print(f"  • Confiança média: {df['beneficiario_conf'].mean():.2f}")
    print(f"  • Confiança alta (>= 0.80): {len(df[df['beneficiario_conf'] >= 0.80])} tx")
    
    print()


if __name__ == "__main__":
    main()
