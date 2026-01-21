from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd

from src.agents.agent_01_ofx_parse import parse_ofx_to_base_table
from src.agents.agent_02_category import classify_category
from src.agents.agent_03_natureza import classify_natureza
from src.agents.agent_04_recorrencia import classify_recorrencia
from src.agents.agent_05_essencialidade import classify_essencialidade
from src.agents.agent_06_impacto_futuro import classify_impacto_futuro
from src.agents.agent_07_grau_controle import classify_grau_controle
from src.agents.agent_03_subcategory import add_subcategory_defaults
from src.agents.agent_04_metadata import add_metadata_defaults
from src.agents.agent_ml import enrich_with_ml
from src.core.schema import TransactionRow
from src.core.logging_config import create_logger
from src.rules.rule_engine import get_rules_metadata


@dataclass
class RunOutput:
    run_id: str
    output_csv_path: str
    rows: int
    rules_version: str


def run_pipeline(ofx_path: str, output_dir: str = "data/outputs") -> RunOutput:
    run_id = datetime.utcnow().strftime("%Y%m%d_%H%M%S") + "_" + str(uuid4())[:8]
    
    logger = create_logger("orchestrator")
    logger.info("Pipeline started", run_id=run_id, ofx_path=ofx_path)

    out_dir = Path(output_dir)
    out_dir.mkdir(parents=True, exist_ok=True)

    # Get rules metadata for auditing
    rules_meta = get_rules_metadata("data/kb/rules.yaml")
    logger.info(f"Loaded rules version {rules_meta.version}", run_id=run_id, 
                effective_date=rules_meta.effective_date)

    # AG1: Parse OFX
    logger.info("Agent 01: Starting OFX parsing", run_id=run_id)
    base = parse_ofx_to_base_table(ofx_path, run_id).df
    
    if base.empty:
        logger.error("Agent 01: No transactions found in OFX", run_id=run_id)
        raise RuntimeError("Nenhuma transação encontrada no OFX (base vazia).")
    
    try:
        TransactionRow.validate_dataframe(base, stage=1)
        logger.info(f"Agent 01: Validation passed ({len(base)} rows)", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 01: Validation failed - {str(e)}", run_id=run_id)
        raise

    # AG2: Classify Category & Subcategory
    logger.info("Agent 02: Starting category classification", run_id=run_id)
    step2 = classify_category(base)
    
    try:
        TransactionRow.validate_dataframe(step2, stage=2)
        logger.info(f"Agent 02: Validation passed", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 02: Validation failed - {str(e)}", run_id=run_id)
        raise

    # AG3: Classify Natureza
    logger.info("Agent 03: Starting natureza classification", run_id=run_id)
    step3 = classify_natureza(step2)
    logger.info(f"Agent 03: Natureza classification completed", run_id=run_id)

    # AG4: Classify Recorrência
    logger.info("Agent 04: Starting recorrencia classification", run_id=run_id)
    step4 = classify_recorrencia(step3)
    logger.info(f"Agent 04: Recorrencia classification completed", run_id=run_id)

    # AG5: Classify Essencialidade
    logger.info("Agent 05: Starting essencialidade classification", run_id=run_id)
    step5 = classify_essencialidade(step4)
    logger.info(f"Agent 05: Essencialidade classification completed", run_id=run_id)

    # AG6: Classify Impacto Futuro
    logger.info("Agent 06: Starting impacto_futuro classification", run_id=run_id)
    step6 = classify_impacto_futuro(step5)
    logger.info(f"Agent 06: Impacto futuro classification completed", run_id=run_id)

    # AG7: Classify Grau de Controle
    logger.info("Agent 07: Starting grau_controle classification", run_id=run_id)
    step7 = classify_grau_controle(step6)
    logger.info(f"Agent 07: Grau de controle classification completed", run_id=run_id)

    # AG3-legacy: Add Subcategory defaults (if needed)
    logger.info("Agent 03-legacy: Adding subcategory defaults", run_id=run_id)
    step_sub = add_subcategory_defaults(step7)
    logger.info(f"Agent 03-legacy: Subcategory defaults added", run_id=run_id)

    # AG4-legacy: Add Metadata
    logger.info("Agent 04-legacy: Starting metadata enrichment", run_id=run_id)
    final_df = add_metadata_defaults(step_sub)
    logger.info(f"Agent 04-legacy: Metadata enrichment completed", run_id=run_id)

    # Agent ML: Add ML predictions
    logger.info("Agent ML: Starting ML enhancement", run_id=run_id)
    final_df = enrich_with_ml(final_df)
    logger.info(f"Agent ML: ML enhancement completed", run_id=run_id)

    # Save output
    # Colunas ordenadas para exportação (com 7 dimensões principais + ML)
    export_cols = [
        "run_id", "row_id", "data", "descricao_original", "descricao_norm", "valor",
        "categoria", "categoria_conf", "categoria_reason",
        "categoria_ml", "categoria_ml_conf",  # ML predictions
        "subcategoria", "subcategoria_conf", "subcategoria_reason",
        "natureza", "natureza_conf", "natureza_reason",
        "natureza_ml", "natureza_ml_conf",  # ML predictions
        "recorrencia", "recorrencia_conf", "recorrencia_reason",
        "essencialidade", "essencialidade_conf", "essencialidade_reason",
        "essencialidade_ml", "essencialidade_ml_conf",  # ML predictions
        "impacto_futuro", "impacto_futuro_conf", "impacto_futuro_reason",
        "grau_controle", "grau_controle_conf", "grau_controle_reason",
        "controle", "destino", "meta_conf", "flags"
    ]
    
    # Manter apenas colunas que existem no DataFrame
    export_cols = [c for c in export_cols if c in final_df.columns]
    output_path = out_dir / f"transactions_{run_id}.csv"
    final_df[export_cols].to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"Pipeline completed successfully", run_id=run_id, 
                output_path=str(output_path), rows=len(final_df),
                rules_version=rules_meta.version)

    return RunOutput(run_id=run_id, output_csv_path=str(output_path), 
                     rows=len(final_df), rules_version=rules_meta.version)
