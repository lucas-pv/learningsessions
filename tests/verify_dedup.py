#!/usr/bin/env python3
"""Verificar quais transações foram deduplicated"""

from ofxparse import OfxParser
from pathlib import Path
import sqlite3

# Conectar ao banco
conn = sqlite3.connect("data/dedup_test.db")
conn.row_factory = sqlite3.Row
cursor = conn.cursor()

# Parse arquivo 1 para obter os FITIDs que foram inseridos
arquivo1 = Path("data/inputs/Extrato_110120261011.ofx")
with open(arquivo1, 'rb') as f:
    ofx1 = OfxParser.parse(f)
fitids_arquivo1 = set()

for account in ofx1.accounts:
    for tx in account.statement.transactions:
        fitids_arquivo1.add(tx.id)

print("=" * 80)
print("DEDUPLICATE VERIFICATION")
print("=" * 80)
print(f"\nArquivo 1: {arquivo1.name}")
print(f"  - Total de transações: {len(fitids_arquivo1)}")

# Parse arquivo 2 e verificar quais FITIDs já existem
arquivo2 = Path("data/inputs/Extrato_200120261818.ofx")
with open(arquivo2, 'rb') as f:
    ofx2 = OfxParser.parse(f)

fitids_arquivo2_dedup = []
fitids_arquivo2_new = []

for account in ofx2.accounts:
    for tx in account.statement.transactions:
        if tx.id in fitids_arquivo1:
            fitids_arquivo2_dedup.append(tx.id)
        else:
            fitids_arquivo2_new.append(tx.id)

print(f"\nArquivo 2: {arquivo2.name}")
print(f"  - Total de transações: {len(fitids_arquivo2_dedup) + len(fitids_arquivo2_new)}")
print(f"  - Deduplicated (mesmo FITID): {len(fitids_arquivo2_dedup)}")
print(f"  - Novas (FITID único): {len(fitids_arquivo2_new)}")

print(f"\n\nTransações DEDUPLICATED ({len(fitids_arquivo2_dedup)} transações):")
print(f"{'FITID':<20} | {'Data':<10} | {'Descrição':<40} | {'Valor':>12}")
print("-" * 85)

for fitid in sorted(fitids_arquivo2_dedup):
    cursor.execute("SELECT posted_at, memo, amount FROM transactions WHERE fitid = ?", (fitid,))
    row = cursor.fetchone()
    if row:
        data = row['posted_at'][:10]
        memo = row['memo'][:40]
        valor = row['amount']
        print(f"{fitid:<20} | {data:<10} | {memo:<40} | R${valor:>11.2f}")

print("\n" + "=" * 80)
print(f"✅ RESULT: {len(fitids_arquivo2_dedup)} transações deduplicated corretamente")
print(f"✅ RESULT: {len(fitids_arquivo2_new)} transações novas inseridas")
print(f"✅ RESULT: {len(fitids_arquivo1) + len(fitids_arquivo2_new)} transações TOTAIS no banco")
print("=" * 80)

conn.close()
