from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Optional


@dataclass
class TransactionRow:
    """Schema for validated transaction data flowing between agents."""
    run_id: str
    row_id: str
    data: str  # ISO format: YYYY-MM-DD
    descricao_original: str
    descricao_norm: str
    valor: float
    categoria: Optional[str] = None
    categoria_conf: Optional[float] = None
    categoria_reason: Optional[str] = None
    subcategoria: Optional[str] = None
    subcategoria_conf: Optional[float] = None
    subcategoria_reason: Optional[str] = None
    natureza: Optional[str] = None
    recorrencia: Optional[str] = None
    controle: Optional[str] = None
    destino: Optional[str] = None
    meta_conf: Optional[float] = None
    flags: Optional[str] = None
    
    # Novas dimensões da taxonomia
    essencialidade: Optional[str] = None
    impacto_futuro: Optional[str] = None
    grau_controle: Optional[str] = None

    @staticmethod
    def required_fields_for_stage(stage: int) -> list[str]:
        """Return required fields that must be populated at each stage."""
        if stage == 1:  # After Agent 1 (parse)
            return ["run_id", "row_id", "data", "descricao_original", "descricao_norm", "valor"]
        elif stage == 2:  # After Agent 2 (category)
            return ["run_id", "row_id", "data", "descricao_original", "descricao_norm", "valor",
                    "categoria", "categoria_conf", "categoria_reason"]
        elif stage == 3:  # After Agent 3 (subcategory)
            return ["run_id", "row_id", "data", "descricao_original", "descricao_norm", "valor",
                    "categoria", "categoria_conf", "categoria_reason",
                    "subcategoria", "subcategoria_conf", "subcategoria_reason"]
        elif stage == 4:  # After Agent 4 (metadata) - final
            return [f for f in TransactionRow.__dataclass_fields__.keys()]
        return []

    @staticmethod
    def validate_dataframe(df, stage: int) -> bool:
        """Validate that a DataFrame has all required fields for a given stage."""
        required = TransactionRow.required_fields_for_stage(stage)
        missing = set(required) - set(df.columns)
        if missing:
            raise ValueError(f"Stage {stage}: Missing required columns {missing}")
        
        # Check for nulls in critical columns
        critical = ["run_id", "row_id", "descricao_norm", "valor"]
        for col in critical:
            if col in df.columns and df[col].isna().any():
                raise ValueError(f"Stage {stage}: Column '{col}' has null values")
        return True
