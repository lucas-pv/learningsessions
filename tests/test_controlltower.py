#!/usr/bin/env python3
"""Test and visualize ControlTower taxonomy integration."""

import pandas as pd
import sqlite3
from src.rules.controlltower_mapper import map_to_controlltower
from pathlib import Path

# Conectar ao banco
conn = sqlite3.connect("data/dedup_test.db")
query = """
SELECT 
    t.id,
    t.fitid,
    t.posted_at,
    t.amount,
    t.type,
    t.memo
FROM transactions t
ORDER BY t.posted_at
"""

df = pd.read_sql(query, conn)
conn.close()

# Ler CSV de categorizações atual
df_cat = pd.read_csv("data/outputs/transacoes_categorizadas.csv")
df = df.merge(df_cat[['id', 'categoria', 'confianca']], on='id', how='left')

print("\n" + "=" * 140)
print("🎯 ENRIQUECIMENTO COM CONTROLTOWER - TESTE")
print("=" * 140)

# Aplicar mapeamento
controlltower_list = []
subcategoria_list = []
subcategoria_desc_list = []
conf_list = []

for _, row in df.iterrows():
    categoria = row['categoria']
    memo = row['memo']
    conf = row['confianca']
    
    ct = map_to_controlltower(categoria, memo, conf)
    controlltower_list.append(ct.controlltower)
    subcategoria_list.append(ct.subcategoria)
    subcategoria_desc_list.append(ct.subcategoria_descricao)
    conf_list.append(ct.conf)

df['controlltower'] = controlltower_list
df['subcategoria_ct'] = subcategoria_list
df['subcategoria_desc'] = subcategoria_desc_list
df['ct_conf'] = conf_list

# Resumo por ControlTower
print(f"\n📊 DISTRIBUIÇÃO POR DIMENSÃO CONTROLLTOWER:\n")

ct_dist = df['controlltower'].value_counts().sort_index()
for ct, count in ct_dist.items():
    pct = (count / len(df)) * 100
    cat_exemplo = df[df['controlltower'] == ct]['categoria'].iloc[0]
    print(f"  {ct}: {count:3d} tx ({pct:5.1f}%) - Exemplo: {cat_exemplo}")

print(f"\n📋 DISTRIBUIÇÃO POR SUBCATEGORIA:\n")

sub_dist = df['subcategoria_ct'].value_counts().sort_values(ascending=False)
for sub, count in sub_dist.head(10).items():
    pct = (count / len(df)) * 100
    desc = df[df['subcategoria_ct'] == sub]['subcategoria_desc'].iloc[0]
    print(f"  {sub}: {count:3d} tx ({pct:5.1f}%) - {desc}")

# Mostrar exemplo de enriquecimento
print(f"\n✨ EXEMPLO DE ENRIQUECIMENTO:\n")
print("-" * 140)
print(f"{'Data':<12} {'Memo':<40} {'Categoria Simples':<20} | {'ControlTower':<5} {'Subcategoria':<15} {'Descrição':<30}")
print("-" * 140)

for _, row in df.head(15).iterrows():
    data = str(row['posted_at'])[:10]
    memo = str(row['memo'])[:40]
    cat = str(row['categoria'])[:20]
    ct = row['controlltower']
    sub = row['subcategoria_ct']
    desc = str(row['subcategoria_desc'])[:30]
    
    print(f"{data:<12} {memo:<40} {cat:<20} | {ct:<5} {sub:<15} {desc:<30}")

# Exportar resultado
output_file = "data/outputs/transacoes_controlltower.csv"
df_export = df[['id', 'fitid', 'posted_at', 'memo', 'amount', 'type', 'categoria', 
                 'confianca', 'controlltower', 'subcategoria_ct', 'subcategoria_desc', 'ct_conf']]
df_export.to_csv(output_file, index=False, encoding='utf-8')

print(f"\n✅ Exportado para: {output_file}")
print("=" * 140 + "\n")
