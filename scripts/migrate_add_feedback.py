#!/usr/bin/env python3
"""
Migração: Adiciona coluna 'feedback' na tabela transactions.

Execução:
    python scripts/migrate_add_feedback.py
"""

import sys
from pathlib import Path

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

from sqlalchemy import create_engine, text
from src.storage.models import Base


def migrate_add_feedback(db_url: str = "sqlite:///data/finance.db"):
    """Adiciona coluna feedback à tabela transactions."""
    
    print("\n🔧 Migração: Adicionar campo 'feedback'")
    print(f"📁 Database: {db_url}\n")
    
    engine = create_engine(db_url, echo=False)
    
    try:
        # Verificar se coluna já existe
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA table_info(transactions)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'feedback' in columns:
                print("✅ Coluna 'feedback' já existe - migração não necessária")
                return True
        
        # Adicionar coluna
        print("➕ Adicionando coluna 'feedback'...")
        with engine.connect() as conn:
            conn.execute(text(
                "ALTER TABLE transactions ADD COLUMN feedback TEXT"
            ))
            conn.commit()
        
        print("✅ Coluna 'feedback' adicionada com sucesso!")
        
        # Verificar novamente
        with engine.connect() as conn:
            result = conn.execute(text("PRAGMA table_info(transactions)"))
            columns = [row[1] for row in result.fetchall()]
            
            if 'feedback' in columns:
                print("✅ Verificação: coluna presente")
                return True
            else:
                print("❌ Erro: coluna não foi adicionada")
                return False
    
    except Exception as e:
        print(f"❌ Erro na migração: {e}")
        return False


if __name__ == "__main__":
    import argparse
    
    parser = argparse.ArgumentParser(description="Migração: adicionar campo feedback")
    parser.add_argument(
        "--db",
        default="sqlite:///data/finance.db",
        help="Database URL (default: sqlite:///data/finance.db)"
    )
    
    args = parser.parse_args()
    
    success = migrate_add_feedback(args.db)
    sys.exit(0 if success else 1)
