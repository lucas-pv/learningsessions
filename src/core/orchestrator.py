from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from pathlib import Path
from uuid import uuid4

import pandas as pd

from src.agents.agent_01_ofx_parse import parse_ofx_to_base_table
from src.agents.agent_02_category import classify_category
from src.agents.agent_03_subcategory import add_subcategory_defaults
from src.agents.agent_04_metadata import add_metadata_defaults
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
    logger.info("Agent 1: Starting OFX parsing", run_id=run_id)
    base = parse_ofx_to_base_table(ofx_path, run_id).df
    
    if base.empty:
        logger.error("Agent 1: No transactions found in OFX", run_id=run_id)
        raise RuntimeError("Nenhuma transação encontrada no OFX (base vazia).")
    
    try:
        TransactionRow.validate_dataframe(base, stage=1)
        logger.info(f"Agent 1: Validation passed ({len(base)} rows)", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 1: Validation failed - {str(e)}", run_id=run_id)
        raise

    # AG2: Classify Category
    logger.info("Agent 2: Starting category classification", run_id=run_id)
    step2 = classify_category(base)
    
    try:
        TransactionRow.validate_dataframe(step2, stage=2)
        logger.info(f"Agent 2: Validation passed", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 2: Validation failed - {str(e)}", run_id=run_id)
        raise

    # AG3: Add Subcategory
    logger.info("Agent 3: Starting subcategory classification", run_id=run_id)
    step3 = add_subcategory_defaults(step2)
    
    try:
        TransactionRow.validate_dataframe(step3, stage=3)
        logger.info(f"Agent 3: Validation passed", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 3: Validation failed - {str(e)}", run_id=run_id)
        raise

    # AG4: Add Metadata
    logger.info("Agent 4: Starting metadata enrichment", run_id=run_id)
    final_df = add_metadata_defaults(step3)
    
    try:
        TransactionRow.validate_dataframe(final_df, stage=4)
        logger.info(f"Agent 4: Validation passed", run_id=run_id)
    except ValueError as e:
        logger.error(f"Agent 4: Validation failed - {str(e)}", run_id=run_id)
        raise

    # Save output
    output_path = out_dir / f"transactions_{run_id}.csv"
    final_df.to_csv(output_path, index=False, encoding="utf-8")
    
    logger.info(f"Pipeline completed successfully", run_id=run_id, 
                output_path=str(output_path), rows=len(final_df),
                rules_version=rules_meta.version)

    return RunOutput(run_id=run_id, output_csv_path=str(output_path), 
                     rows=len(final_df), rules_version=rules_meta.version)
