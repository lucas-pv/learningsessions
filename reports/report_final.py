#!/usr/bin/env python3
"""Relatório final de categorização"""

import pandas as pd

# Ler CSV de transações categorizadas
df = pd.read_csv("data/outputs/transacoes_categorizadas.csv")

print("\n" + "=" * 100)
print("✅ RELATÓRIO FINAL DE CATEGORIZAÇÃO")
print("=" * 100)

# Resumo por categoria
print(f"\n📊 DISTRIBUIÇÃO DE CATEGORIAS ({len(df)} transações):\n")

categoria_counts = df['categoria'].value_counts()
categoria_values = df.groupby('categoria')['amount'].sum()

for cat in categoria_counts.index:
    qtd = categoria_counts[cat]
    valor = categoria_values[cat]
    pct = (qtd / len(df)) * 100
    print(f"  {cat:<30} | {qtd:3d} tx | R${valor:>12.2f} | {pct:5.1f}%")

# Confiança
confianca_media = df['confianca'].mean()
confianca_min = df['confianca'].min()
confianca_max = df['confianca'].max()

print(f"\n📈 CONFIANÇA DE CLASSIFICAÇÃO:")
print(f"   Média: {confianca_media:.2f}")
print(f"   Mínima: {confianca_min:.2f}")
print(f"   Máxima: {confianca_max:.2f}")

# Maiores despesas por categoria
print(f"\n💰 TOP 3 MAIORES DESPESAS POR CATEGORIA:\n")

for cat in categoria_counts.index[:5]:
    cat_df = df[df['categoria'] == cat].nlargest(3, 'amount')
    print(f"  {cat}:")
    for _, row in cat_df.iterrows():
        print(f"    • R${row['amount']:>10.2f} | {row['memo'][:45]}")
    print()

print("=" * 100)
print(f"✅ Classificação 100% completa!")
print(f"✅ CSV exportado: data/outputs/transacoes_categorizadas.csv")
print("=" * 100 + "\n")
