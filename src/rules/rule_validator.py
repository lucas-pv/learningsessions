"""Rule Validator - Vigilante de Regras YAML.

Detecta e reporta:
- Regras duplicadas
- Regras conflitantes
- Valida prioridades para resolver conflitos

Uso:
    from src.rules.rule_validator import RuleValidator
    
    validator = RuleValidator("data/kb/rules.yaml")
    issues = validator.validate()
    
    if issues["errors"]:
        for error in issues["errors"]:
            print(f"❌ {error}")
    if issues["warnings"]:
        for warning in issues["warnings"]:
            print(f"⚠️  {warning}")
"""

import re
from typing import Dict, List, Any, Tuple
from pathlib import Path
import yaml


class RuleValidator:
    """Valida arquivo de regras YAML."""
    
    def __init__(self, rules_path: str | Path):
        """Initialize validator.
        
        Args:
            rules_path: Caminho para arquivo rules.yaml
        """
        self.rules_path = Path(rules_path)
        self.rules: List[Dict[str, Any]] = []
        self._load_rules()
    
    def _load_rules(self) -> None:
        """Carrega regras do arquivo YAML."""
        if not self.rules_path.exists():
            raise FileNotFoundError(f"Rules file not found: {self.rules_path}")
        
        with open(self.rules_path, "r", encoding="utf-8") as f:
            data = yaml.safe_load(f)
            self.rules = data.get("category_rules", [])
    
    def validate(self) -> Dict[str, List[str]]:
        """Executa todas as validações.
        
        Returns:
            Dict com 'errors' (críticos) e 'warnings' (não bloqueantes)
        """
        issues = {
            "errors": [],
            "warnings": []
        }
        
        # 1. Detectar duplicatas
        duplicates = self._find_duplicates()
        if duplicates:
            for dup in duplicates:
                issues["errors"].append(f"Regra duplicada: {dup}")
        
        # 2. Detectar conflitos
        conflicts = self._find_conflicts()
        if conflicts:
            for conflict in conflicts:
                # Se ambas têm prioridade definida, é warning
                # Se alguma não tem, é erro
                rule1, rule2 = conflict
                p1 = rule1.get("priority")
                p2 = rule2.get("priority")
                
                if p1 is None or p2 is None:
                    issues["errors"].append(
                        f"Conflito sem prioridade: regras '{rule1['id']}' e '{rule2['id']}' "
                        f"- ambas fazem match em padrões similares. Defina 'priority' para resolver."
                    )
                elif p1 == p2:
                    issues["warnings"].append(
                        f"Conflito com mesma prioridade: regras '{rule1['id']}' e '{rule2['id']}' "
                        f"(priority={p1}). Considere alterar uma delas."
                    )
                else:
                    # Tem prioridades diferentes - OK, mas reporta como info
                    higher = rule1 if p1 > p2 else rule2
                    issues["warnings"].append(
                        f"Conflito resolvido por prioridade: '{rule1['id']}' vs '{rule2['id']}' "
                        f"-> '{higher['id']}' prevalece (priority={higher['priority']})"
                    )
        
        # 3. Validar prioridades
        priority_issues = self._validate_priorities()
        issues["warnings"].extend(priority_issues)
        
        return issues
    
    def _find_duplicates(self) -> List[str]:
        """Detecta regras com padrões idênticos.
        
        Returns:
            Lista de IDs de regras duplicadas
        """
        seen: Dict[Tuple, List[str]] = {}
        duplicates = []
        
        for rule in self.rules:
            # Criar chave única baseada no padrão de match
            match = rule.get("match", {})
            key = (
                match.get("type", ""),
                match.get("value", "").lower().strip()
            )
            
            rule_id = rule.get("id", "UNKNOWN")
            if key in seen:
                duplicates.append(f"{rule_id} (duplica {', '.join(seen[key])})")
            else:
                seen[key] = []
            
            seen[key].append(rule_id)
        
        return duplicates
    
    def _find_conflicts(self) -> List[Tuple[Dict, Dict]]:
        """Detecta regras com padrões conflitantes.
        
        Conflitos podem ocorrer quando:
        - Uma regra "contains" é substring de outra
        - Uma regra "starts_with" conflita com "contains" da mesma palavra
        - Regex patterns que fazem match nos mesmos textos
        
        Returns:
            Lista de tuplas (regra1, regra2) conflitantes
        """
        conflicts = []
        
        for i, rule1 in enumerate(self.rules):
            for rule2 in self.rules[i+1:]:
                if self._rules_conflict(rule1, rule2):
                    conflicts.append((rule1, rule2))
        
        return conflicts
    
    def _rules_conflict(self, rule1: Dict, rule2: Dict) -> bool:
        """Verifica se duas regras conflitam.
        
        Args:
            rule1: Primeira regra
            rule2: Segunda regra
            
        Returns:
            True se há conflito potencial
        """
        match1 = rule1.get("match", {})
        match2 = rule2.get("match", {})
        
        type1 = match1.get("type", "")
        type2 = match2.get("type", "")
        value1 = match1.get("value", "").lower().strip()
        value2 = match2.get("value", "").lower().strip()
        
        # Mesmos valores = conflito
        if value1 == value2 and rule1.get("id") != rule2.get("id"):
            return True
        
        # Contains: verifica se um é substring do outro
        if type1 == "contains" and type2 == "contains":
            if value1 in value2 or value2 in value1:
                return True
        
        # Starts_with vs contains
        if type1 == "starts_with" and type2 == "contains":
            if value2 in value1 or value1.startswith(value2):
                return True
        
        if type2 == "starts_with" and type1 == "contains":
            if value1 in value2 or value2.startswith(value1):
                return True
        
        # Regex conflicts são complexos - reporta warning se ambos são regex
        if type1 == "regex" and type2 == "regex":
            # Heurística: se os padrões compartilham palavras-chave, pode ter conflito
            words1 = set(re.findall(r'\w+', value1.lower()))
            words2 = set(re.findall(r'\w+', value2.lower()))
            if words1 & words2:  # Interseção não vazia
                return True
        
        return False
    
    def _validate_priorities(self) -> List[str]:
        """Valida valores de prioridade.
        
        Returns:
            Lista de warnings sobre prioridades
        """
        warnings = []
        
        for rule in self.rules:
            priority = rule.get("priority")
            rule_id = rule.get("id", "UNKNOWN")
            
            # Prioridade não definida
            if priority is None:
                # Apenas warning - default será aplicado
                continue
            
            # Validar tipo e range
            if not isinstance(priority, (int, float)):
                warnings.append(
                    f"Regra '{rule_id}': priority deve ser número (encontrado: {type(priority).__name__})"
                )
            elif priority < 0 or priority > 1000:
                warnings.append(
                    f"Regra '{rule_id}': priority fora do range recomendado (0-1000): {priority}"
                )
        
        return warnings
    
    def auto_fix_priorities(self) -> Dict[str, int]:
        """Sugere prioridades para resolver conflitos.
        
        Estratégia:
        - Padrões mais específicos = maior prioridade
        - Regex < starts_with < contains
        - Strings maiores = mais específicas
        
        Returns:
            Dict com sugestões {rule_id: priority}
        """
        suggestions = {}
        
        for rule in self.rules:
            rule_id = rule.get("id", "UNKNOWN")
            
            # Se já tem prioridade, pula
            if rule.get("priority") is not None:
                continue
            
            match = rule.get("match", {})
            match_type = match.get("type", "contains")
            value = match.get("value", "")
            
            # Calcular prioridade baseada em especificidade
            base_priority = 100
            
            # Tipo de match
            if match_type == "regex":
                base_priority += 50  # Regex é mais específico
            elif match_type == "starts_with":
                base_priority += 30
            else:  # contains
                base_priority += 10
            
            # Comprimento da string (mais longo = mais específico)
            length_bonus = min(len(value) * 2, 50)  # Max +50
            
            suggestions[rule_id] = base_priority + length_bonus
        
        return suggestions


def validate_rules_file(rules_path: str | Path) -> bool:
    """Valida arquivo de regras e imprime resultados.
    
    Args:
        rules_path: Caminho para rules.yaml
        
    Returns:
        True se passou sem erros críticos
    """
    try:
        validator = RuleValidator(rules_path)
        issues = validator.validate()
        
        print(f"\n🔍 Validando regras: {rules_path}")
        print(f"📊 Total de regras: {len(validator.rules)}\n")
        
        # Erros críticos
        if issues["errors"]:
            print("❌ ERROS CRÍTICOS:")
            for error in issues["errors"]:
                print(f"   • {error}")
            print()
        
        # Warnings
        if issues["warnings"]:
            print("⚠️  AVISOS:")
            for warning in issues["warnings"]:
                print(f"   • {warning}")
            print()
        
        # Sucesso
        if not issues["errors"] and not issues["warnings"]:
            print("✅ Nenhum problema encontrado!")
            return True
        
        if not issues["errors"]:
            print("✅ Validação passou (apenas warnings)")
            return True
        
        print("❌ Validação falhou - corrija os erros antes de continuar")
        return False
        
    except Exception as e:
        print(f"❌ Erro ao validar regras: {e}")
        return False


if __name__ == "__main__":
    # Teste standalone
    import sys
    
    rules_file = sys.argv[1] if len(sys.argv) > 1 else "data/kb/rules.yaml"
    success = validate_rules_file(rules_file)
    sys.exit(0 if success else 1)
