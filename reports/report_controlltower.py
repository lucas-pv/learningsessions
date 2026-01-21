#!/usr/bin/env python3
"""Relatório final de integração ControlTower"""

import pandas as pd

df = pd.read_csv("data/outputs/transacoes_controlltower.csv")

print("\n" + "=" * 120)
print("✅ INTEGRAÇÃO COMPLETA: CATEGORIA SIMPLES + CONTROLTOWER")
print("=" * 120)

# Análise da nova dimensão
print(f"\n📊 DIMENSÃO: CATEGORIA CONTROLLTOWER (C1-C5, C9)\n")

ct_mapping = {
    'C1': 'Renda',
    'C2': 'Essencial',
    'C3': 'Discricionário',
    'C4': 'Financeiro',
    'C5': 'Investimento',
    'C9': 'Não classificado'
}

for ct_code in sorted(df['controlltower'].unique()):
    count = len(df[df['controlltower'] == ct_code])
    valor = df[df['controlltower'] == ct_code]['amount'].sum()
    pct = (count / len(df)) * 100
    desc = ct_mapping.get(ct_code, '?')
    print(f"  {ct_code}: {count:3d} tx ({pct:5.1f}%) | R${valor:>12.2f} | {desc}")

print(f"\n📋 DISTRIBUIÇÃO: SUBCATEGORIAS (C.x)\n")

sub_dist = df.groupby('subcategoria_ct').agg({
    'id': 'count',
    'amount': 'sum'
}).reset_index()
sub_dist = sub_dist.sort_values('id', ascending=False)

for _, row in sub_dist.head(10).iterrows():
    sub = row['subcategoria_ct']
    desc = df[df['subcategoria_ct'] == sub]['subcategoria_desc'].iloc[0]
    count = row['id']
    valor = row['amount']
    pct = (count / len(df)) * 100
    print(f"  {sub}: {count:3d} tx ({pct:5.1f}%) | R${valor:>12.2f} | {desc}")

print(f"\n✅ RESUMO FINAL:\n")
print(f"  • Total de transações: {len(df)}")
print(f"  • Categorias ControlTower: {df['controlltower'].nunique()} (C1-C5, C9)")
print(f"  • Subcategorias mapeadas: {df['subcategoria_ct'].nunique()}")
print(f"  • Confiança média: {df['ct_conf'].mean():.2f}")
print(f"  • Arquivo: data/outputs/transacoes_controlltower.csv")

print("\n" + "=" * 120 + "\n")
