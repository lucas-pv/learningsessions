#!/usr/bin/env python3
"""Executar classificação de categorias em todas as transações"""

import pandas as pd
import sqlite3
from src.rules.rule_engine import load_rules, decide_category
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
    t.memo,
    a.account_number,
    b.code as bank_code
FROM transactions t
JOIN accounts a ON t.account_id = a.id
JOIN banks b ON a.bank_id = b.id
ORDER BY t.posted_at
"""

df = pd.read_sql(query, conn)
conn.close()

# Normalizar descrição (como faz o Agent 1)
def normalize_memo(memo):
    """Simular normalização de Agent 1"""
    if not memo:
        return ""
    # Uppercase, espaços, remover acentos simples
    return str(memo).upper().strip()

df['descricao_norm'] = df['memo'].apply(normalize_memo)

# Carregar rules
RULES_PATH = "data/kb/rules.yaml"
rules = load_rules(RULES_PATH)

# Classificar cada transação
categorias = []
confiancas = []
razoes = []

print("=" * 120)
print("CATEGORIZANDO TRANSAÇÕES")
print("=" * 120)

for idx, row in df.iterrows():
    desc_norm = row['descricao_norm']
    decision = decide_category(desc_norm, rules)
    
    if decision:
        categorias.append(decision.value)
        confiancas.append(decision.conf)
        razoes.append(decision.reason)
    else:
        categorias.append("Outros")
        confiancas.append(0.0)
        razoes.append("Sem correspondência em rules")

df['categoria'] = categorias
df['confianca'] = confiancas
df['razao'] = razoes

# Exibir resultados
print(f"\n📊 Total de transações: {len(df)}")
print(f"📋 Categorias encontradas:")

categoria_counts = df['categoria'].value_counts()
for cat, count in categoria_counts.items():
    pct = (count / len(df)) * 100
    print(f"   {cat:<30} : {count:3d} transações ({pct:5.1f}%)")

# Exibir detalhes por categoria
print("\n" + "=" * 120)
print("DETALHES POR CATEGORIA")
print("=" * 120)

for categoria in sorted(df['categoria'].unique()):
    df_cat = df[df['categoria'] == categoria].sort_values('posted_at')
    print(f"\n📌 {categoria} ({len(df_cat)} transações)")
    print("-" * 120)
    print(f"{'Data':<12} {'FITID':<15} {'Memo':<45} {'Valor':>12} {'Confiança':>10} {'Razão':<30}")
    print("-" * 120)
    
    for _, row in df_cat.iterrows():
        print(f"{str(row['posted_at'])[:10]:<12} {row['fitid']:<15} {str(row['memo'])[:45]:<45} "
              f"R${row['amount']:>11.2f} {row['confianca']:>10.2f} {str(row['razao'])[:30]:<30}")

# Exportar para CSV
output_file = "data/outputs/transacoes_categorizadas.csv"
df_export = df[['id', 'fitid', 'posted_at', 'memo', 'amount', 'type', 'categoria', 'confianca', 'razao']]
df_export.to_csv(output_file, index=False, encoding='utf-8')

print(f"\n\n✅ Exportado para: {output_file}")
print("=" * 120)

# Resumo
print("\n" + "=" * 120)
print("RESUMO DE CLASSIFICAÇÃO")
print("=" * 120)

confianca_media = df['confianca'].mean()
transacoes_sem_match = len(df[df['categoria'] == 'Outros'])
transacoes_com_match = len(df[df['categoria'] != 'Outros'])

print(f"\n✅ Transações com correspondência em rules: {transacoes_com_match} ({(transacoes_com_match/len(df)*100):.1f}%)")
print(f"⚠️  Transações SEM correspondência (Outros): {transacoes_sem_match} ({(transacoes_sem_match/len(df)*100):.1f}%)")
print(f"📊 Confiança média de classificação: {confianca_media:.2f}")

print("\n" + "=" * 120)
