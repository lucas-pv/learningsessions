#!/usr/bin/env python3
"""Validate Dimension 4 (Beneficiário) implementation."""

import os
import sys
import pandas as pd

sys.path.insert(0, '/Users/lucaspereira/multi_agent_finance')

from src.agents.agent_2_8_beneficiary import enrich_beneficiary


def main():
    print("\n" + "="*80)
    print("👥 DIMENSÃO 4: BENEFICIÁRIO (B1-B4)")
    print("="*80 + "\n")
    
    # Load controllability data
    csv_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_controlabilidade.csv'
    if not os.path.exists(csv_path):
        print(f"❌ File not found: {csv_path}")
        return
    
    print(f"📂 Loading transactions from: {csv_path}")
    df = pd.read_csv(csv_path)
    df['posted_at'] = pd.to_datetime(df['posted_at'])
    print(f"✅ Loaded {len(df)} transactions\n")
    
    # Apply Agent 2.8 (Beneficiary Classification)
    print("🔍 Applying Agent 2.8: Beneficiary Classification...")
    df_enriched = enrich_beneficiary(df)
    print()
    
    # Detailed analysis
    print("\n" + "-"*80)
    print("📊 DISTRIBUIÇÃO POR BENEFICIÁRIO")
    print("-"*80)
    
    for benef in ['B1', 'B2', 'B3', 'B4']:
        subset = df_enriched[df_enriched['beneficiario'] == benef]
        if len(subset) > 0:
            amount_total = subset['amount'].sum()
            desc_map = {
                'B1': 'Você (pessoal)',
                'B2': 'Crianças (dependentes)',
                'B3': 'Família (parentes)',
                'B4': 'Terceiros (externos)'
            }
            print(f"\n{benef} - {desc_map.get(benef, 'Desconhecido')}:")
            print(f"  • Transações: {len(subset)} ({len(subset)/len(df_enriched)*100:.1f}%)")
            print(f"  • Valor total: R$ {amount_total:,.2f}")
            print(f"  • Confiança média: {subset['beneficiario_conf'].mean():.2f}")
            print(f"  • Exemplos:")
            
            for _, row in subset.head(3).iterrows():
                print(f"      - {row['posted_at'].date()} | {row['memo'][:30]:30s} | "
                      f"R$ {row['amount']:8.2f} ({row['beneficiario_descricao'][:20]:20s})")
    
    # Beneficiary by category
    print("\n" + "-"*80)
    print("📋 BENEFICIÁRIO POR CATEGORIA")
    print("-"*80 + "\n")
    
    for categoria in sorted(df_enriched['categoria'].unique()):
        subset = df_enriched[df_enriched['categoria'] == categoria]
        dist = subset['beneficiario'].value_counts()
        
        print(f"{categoria}:")
        for benef in ['B1', 'B2', 'B3', 'B4']:
            if benef in dist.index:
                count = dist[benef]
                pct = (count / len(subset)) * 100
                print(f"  • {benef}: {count:2d} tx ({pct:5.1f}%)")
            else:
                print(f"  • {benef}:  0 tx (0.0%)")
    
    # Low confidence items (need review)
    print("\n" + "-"*80)
    print("⚠️  TRANSAÇÕES COM BAIXA CONFIANÇA (< 0.80) - REVISAR")
    print("-"*80 + "\n")
    
    low_conf = df_enriched[df_enriched['beneficiario_conf'] < 0.80].sort_values('beneficiario_conf')
    if len(low_conf) > 0:
        print(f"Total de transações com baixa confiança: {len(low_conf)}\n")
        for idx, (_, row) in enumerate(low_conf.iterrows(), 1):
            if idx <= 20:  # Show top 20
                print(f"{idx:2d}. {row['posted_at'].date()} | {row['memo'][:35]:35s} | "
                      f"{row['beneficiario']:2s} | R$ {row['amount']:8.2f} | "
                      f"conf: {row['beneficiario_conf']:.2f}")
    else:
        print("✅ Nenhuma transação com baixa confiança!")
    
    # Overall summary
    print("\n" + "="*80)
    print("✅ RESUMO FINAL: DIMENSÃO 4 (BENEFICIÁRIO)")
    print("="*80)
    
    b1_count = len(df_enriched[df_enriched['beneficiario'] == 'B1'])
    b2_count = len(df_enriched[df_enriched['beneficiario'] == 'B2'])
    b3_count = len(df_enriched[df_enriched['beneficiario'] == 'B3'])
    b4_count = len(df_enriched[df_enriched['beneficiario'] == 'B4'])
    
    b1_value = df_enriched[df_enriched['beneficiario'] == 'B1']['amount'].sum()
    b2_value = df_enriched[df_enriched['beneficiario'] == 'B2']['amount'].sum()
    b3_value = df_enriched[df_enriched['beneficiario'] == 'B3']['amount'].sum()
    b4_value = df_enriched[df_enriched['beneficiario'] == 'B4']['amount'].sum()
    
    print(f"\n📊 Distribuição por quantidade:")
    print(f"  • B1 (Você):             {b1_count:3d} tx ({b1_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • B2 (Crianças):         {b2_count:3d} tx ({b2_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • B3 (Família):          {b3_count:3d} tx ({b3_count/len(df_enriched)*100:5.1f}%)")
    print(f"  • B4 (Terceiros):        {b4_count:3d} tx ({b4_count/len(df_enriched)*100:5.1f}%)")
    
    print(f"\n💰 Distribuição por valor:")
    print(f"  • B1: R$ {b1_value:11.2f}")
    print(f"  • B2: R$ {b2_value:11.2f}")
    print(f"  • B3: R$ {b3_value:11.2f}")
    print(f"  • B4: R$ {b4_value:11.2f}")
    
    print(f"\n✨ Estatísticas:")
    print(f"  • Total de transações: {len(df_enriched)}")
    print(f"  • Confiança média: {df_enriched['beneficiario_conf'].mean():.2f}")
    print(f"  • Transações com conf >= 0.80: {len(df_enriched[df_enriched['beneficiario_conf'] >= 0.80])} ({len(df_enriched[df_enriched['beneficiario_conf'] >= 0.80])/len(df_enriched)*100:.1f}%)")
    
    # Export to CSV
    output_path = '/Users/lucaspereira/multi_agent_finance/data/outputs/transacoes_beneficiario.csv'
    df_enriched.to_csv(output_path, index=False)
    print(f"\n📁 Exportado para: {output_path}")
    
    print("\n" + "="*80 + "\n")


if __name__ == "__main__":
    main()
