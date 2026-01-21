#!/usr/bin/env python3
"""Script de Vigilância de Regras YAML.

Valida arquivo de regras e detecta problemas:
- Regras duplicadas
- Regras conflitantes
- Prioridades inválidas

Pode ser usado:
1. Manualmente: python scripts/validate_rules.py
2. Pre-commit hook: adicionar em .git/hooks/pre-commit
3. CI/CD: rodar em pipeline

Uso:
    python scripts/validate_rules.py [caminho_para_rules.yaml]
    
    # Se nenhum caminho fornecido, usa: data/kb/rules.yaml
    
Códigos de saída:
    0 - Validação passou
    1 - Erros críticos encontrados
"""

import sys
from pathlib import Path

# Adiciona src ao path para importar módulos
sys.path.insert(0, str(Path(__file__).parent.parent))

from src.rules.rule_validator import validate_rules_file, RuleValidator


def watch_mode():
    """Modo watch: monitora arquivo e revalida quando mudado."""
    import time
    from pathlib import Path
    
    rules_path = Path("data/kb/rules.yaml")
    
    print("👁️  Modo Watch ativado")
    print(f"📁 Monitorando: {rules_path}")
    print("   Ctrl+C para sair\n")
    
    last_mtime = rules_path.stat().st_mtime if rules_path.exists() else 0
    
    try:
        while True:
            if not rules_path.exists():
                print("⚠️  Arquivo não encontrado, aguardando...")
                time.sleep(2)
                continue
            
            current_mtime = rules_path.stat().st_mtime
            
            if current_mtime != last_mtime:
                print(f"\n🔄 Arquivo modificado - revalidando...")
                validate_rules_file(rules_path)
                last_mtime = current_mtime
            
            time.sleep(1)
    
    except KeyboardInterrupt:
        print("\n👋 Watch mode encerrado")


def auto_fix_mode(rules_path: Path):
    """Modo auto-fix: sugere prioridades para resolver conflitos."""
    from src.rules.rule_validator import RuleValidator
    import yaml
    
    print(f"\n🔧 Modo Auto-Fix")
    print(f"📁 Arquivo: {rules_path}\n")
    
    validator = RuleValidator(rules_path)
    issues = validator.validate()
    
    # Se não tem conflitos, nada a fazer
    if not issues["errors"]:
        print("✅ Nenhum conflito para resolver!")
        return
    
    print("🤖 Analisando conflitos e sugerindo prioridades...\n")
    
    suggestions = validator.auto_fix_priorities()
    
    if not suggestions:
        print("⚠️  Nenhuma sugestão gerada")
        return
    
    print("💡 Sugestões de prioridade:\n")
    for rule_id, priority in sorted(suggestions.items(), key=lambda x: x[1], reverse=True):
        print(f"   {rule_id}: priority: {priority}")
    
    print("\n📝 Para aplicar, adicione 'priority: N' em cada regra no YAML")
    print("   Exemplo:")
    print("   - id: rule_001")
    print("     priority: 150  # ← adicione esta linha")
    print("     match:")
    print("       type: contains")
    print("       value: PIX")


def main():
    """Main entry point."""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="Valida arquivo de regras YAML"
    )
    parser.add_argument(
        "rules_file",
        nargs="?",
        default="data/kb/rules.yaml",
        help="Caminho para arquivo de regras (default: data/kb/rules.yaml)"
    )
    parser.add_argument(
        "--watch",
        action="store_true",
        help="Modo watch: monitora arquivo e revalida ao detectar mudanças"
    )
    parser.add_argument(
        "--auto-fix",
        action="store_true",
        help="Sugere prioridades para resolver conflitos"
    )
    
    args = parser.parse_args()
    rules_path = Path(args.rules_file)
    
    # Modo watch
    if args.watch:
        watch_mode()
        return
    
    # Modo auto-fix
    if args.auto_fix:
        auto_fix_mode(rules_path)
        return
    
    # Validação padrão
    success = validate_rules_file(rules_path)
    
    if success:
        print("\n✅ Arquivo de regras validado com sucesso!")
        sys.exit(0)
    else:
        print("\n❌ Validação falhou - corrija os erros acima")
        sys.exit(1)


if __name__ == "__main__":
    main()
