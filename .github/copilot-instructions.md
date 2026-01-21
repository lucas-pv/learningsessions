# Copilot Instructions for Multi-Agent Finance

## Quick Architecture

This is a **multi-agent financial transaction processing pipeline**:
1. **Import Phase**: OFX files → normalize → deduplicate → SQLite DB (with audit trail)
2. **Classification Phase**: Rule-based agents classify into categories/subcategories/metadata
3. **Export Phase**: Enriched transactions to CSV with decision reasoning

**Two Separate Pipelines:**
- **Import Pipeline** (`scripts/run_pipeline.py` + `src/importing/`): Handles OFX file discovery, parsing, deduplication, and persistence
- **Classification Pipeline** (`src/core/orchestrator.py` + `src/agents/`): DataFrame-based agents that process transactions (legacy; still works but import path now bypasses Agent 1)

### Core Layers

**Import Layer** (`src/importing/`)
- `scanner.py`: Path resolution (files, globs, directories, recursive scan)
- `normalizer.py`: OFX parsing with robust account/transaction extraction
- `dedupe.py`: Generates `dedupe_key` (SHA256 hash of account+FITID or account+date+amount+desc)
- `service.py`: Multi-file orchestration, batch creation, duplicate file detection

**Storage Layer** (`src/storage/`)
- `models.py`: SQLAlchemy ORM models (ImportBatch, SourceFile, Bank, Account, Transaction)
  - `dedupe_key` UNIQUE on Transaction; `sha256` UNIQUE on SourceFile
- `repo.py`: Repository pattern, transaction upsert with conflict handling

**Classification Layer** (`src/agents/` + `src/rules/`)
- **Agent 2**: Category classification (rule-based on `descricao_norm`)
- **Agent 3**: Subcategory classification (parent-scoped rules)
- **Agent 4**: Metadata enrichment (natureza, recorrencia, controle, destino, flags)
- **Agent 2.5-2.8**: Secondary classifiers (controlltower, recurrence, controllability, beneficiary)

### Data Flow

```
CLI: --input file.ofx --input-dir dir/ --on-duplicate skip --db sqlite:///data/finance.db
  ↓
PipelineConfig (scanner: glob + validate paths)
  ↓
ImportService.import_files() → per file:
  - parse_ofx_file() → ParsedOFX
  - dedupe_key generation
  - repo.upsert_transaction() (UNIQUE constraint)
  - mark SourceFile status (IMPORTED/SKIPPED/FAILED)
  ↓
DB: ImportBatch + SourceFile + Transaction records (audit trail)
```

### Key Files & Patterns

- **Database Models** (`src/storage/models.py`): `ImportBatch`, `SourceFile`, `Bank`, `Account`, `Transaction`
  - `dedupe_key` (VARCHAR, UNIQUE INDEX) on Transactions table
  - `sha256` (VARCHAR, UNIQUE INDEX) on SourceFile table for duplicate file detection
- **Deduplication Strategy**: 
  - Prefer: `hash(account_id + fitid)` if fitid stable
  - Fallback: `hash(account_id + posted_at + amount + normalized_description)`
- **Run ID**: Generated as `YYYYMMDD_HHMMSS_<uuid4_prefix>` (future: batch ID now used)
- **Logging**: Structured JSON to `data/logs/*.jsonl` + console

## Critical Workflows

### Multi-File OFX Import (Main Entry Point)

```bash
# Standard: import all .ofx files, skip if already imported
python -m scripts.run_pipeline --input data/inputs/*.ofx

# With explicit dedup strategy
python -m scripts.run_pipeline --input data/inputs/a.ofx --on-duplicate skip|reimport|fail

# Directory scan (recursive)
python -m scripts.run_pipeline --input-dir data/inputs --recursive

# Mixed: files + globs + directory
python -m scripts.run_pipeline --input file1.ofx "*.ofx" --input-dir ./ofx --recursive

# Custom database
python -m scripts.run_pipeline --input "*.ofx" --db postgresql://user:pass@localhost/finance
```

**Exit Codes**: 0 = success/skipped | 2 = file(s) failed

**On-Duplicate Strategies**:
- `skip` (default): If file SHA256 exists, mark SKIPPED; no re-parse
- `reimport`: Re-parse file; transactions deduplicated by `dedupe_key` (UPSERT)
- `fail`: Raise error if file SHA256 exists

### Legacy: Classification Pipeline (Deprecated for Import)

**Only used when Agent 1 was the entry point; now kept for backward compatibility**

```python
from src.core.orchestrator import run_pipeline
result = run_pipeline("path/to/file.ofx", output_dir="data/outputs")
# Returns: RunOutput(run_id, output_csv_path, rows, rules_version)
```

This pipeline is self-contained: OFX parse → Agent 2-4 classify → CSV export (does NOT use DB).

## Key Conventions & Patterns

### Transaction Deduplication (`dedupe_key`)

**Formula (prefer FITID-based)**:
```
dedupe_key = SHA256(account_id + ":" + fitid)  if fitid is non-empty
```

**Formula (fallback when FITID absent)**:
```
dedupe_key = SHA256(account_id + ":" + posted_at.isoformat() + ":" + amount + ":" + normalized_description)
```

**Normalization**: Uppercase, collapse spaces, remove token repetition (e.g., "PIX PIX" → "PIX")

**Enforcement**: Database UNIQUE constraint on `dedupe_key`; ON CONFLICT DO NOTHING on re-import

### SourceFile Tracking

- **SHA256 Hash**: Computed per OFX file; UNIQUE constraint prevents re-parsing
- **Status**: IMPORTED | SKIPPED | FAILED
- **tx_count**: Transactions inserted from this file
- **error_message**: Stack trace if FAILED

### Account & Bank Modeling

- **Bank**: Code (e.g., "237" for Bradesco) + name (unique on code)
- **Account**: Unique on (bank_id, account_number); includes type (CHECKING/CREDITCARD/SAVINGS/OTHER) and currency (default BRL)
- **Multi-bank**: Each (bank_id, account_number) pair gets own Account record

### OFX Parsing Robustness

- Handles variable OFX structures: `ofx.accounts[]` or `ofx.account` (both)
- **Bank code extraction**: From routing_number OR institution.code
- **Account type mapping**: CHECKING/DEPOSIT → CHECKING; CREDITCARD → CREDITCARD; else → OTHER
- **Transaction date**: Handles datetime; converted to date + min time (00:00:00)

### Classification via Rules

**Rule Format** (YAML):
```yaml
metadata:
  version: "1.0"
  effective_date: "2024-01-15"
category_rules:
  - id: "rule_001"
    match:
      type: "contains"  # or: starts_with, regex
      value: "PIX"
    set:
      categoria: "Transferências"
      conf: 0.95
      reason: "PIX detected in description"
```

**Matching**: `contains`, `starts_with`, `regex` (case-insensitive); applied to `descricao_norm`

**Agent 2-4 Pipeline**:
1. Load rules from `data/kb/rules.yaml` (categories) + `subcategory_rules.yaml` (subcategories, parent-scoped)
2. For each transaction, apply first matching rule or default
3. Confidence scores (0-1) + reason strings logged for audit
4. Output columns: categoria, categoria_conf, categoria_reason, etc.

## Extension Points

### Adding Import Enhancements

1. **Path scanning**: Modify `src/importing/scanner.py:resolve_input_paths()` to add patterns
2. **OFX parsing**: Extend `src/importing/normalizer.py:parse_ofx_file()` or helper `_extract_*()` methods
3. **Deduplication key**: Change logic in `src/importing/dedupe.py:generate_dedupe_key()`
4. **Transaction fields**: Update `src/storage/models.py:Transaction` + add migration
5. **Post-import hooks**: After `ImportService.import_files()`, run classification agents or custom export

### Adding Classification Agents (Post-Import)

1. Create `agent_NN_<name>.py` in `src/agents/` following pattern of Agent 2-4
2. Query DB: 
   ```python
   from src.storage.models import get_session, Transaction
   session = get_session(config.db_url)
   txs = session.query(Transaction).all()
   ```
3. Update Transaction columns via ORM or raw SQL
4. Log decisions to `data/logs/agent_NN.jsonl` (structured JSON)

### Adding/Updating Rules

1. Add rule to `data/kb/rules.yaml` under `category_rules` array
2. Add subcategories to `data/kb/subcategory_rules.yaml` with `parent_categoria` scope
3. Rule object format: `id`, `match` (type + value), `set` (output field + conf + reason)
4. Bump `metadata.version` and `effective_date` when rules change
5. Version change triggers re-processing in Agent 2-4 pipeline

### Error Handling Patterns

- **Parsing errors**: Logged with stack trace; file marked FAILED; pipeline continues
- **Validation errors**: Raised before DB operations with clear messages
- **Duplicate files**: If SHA256 exists and `--on-duplicate=skip`, marked SKIPPED (no re-parse)
- **Transaction conflicts**: `dedupe_key` UNIQUE constraint prevents duplicates (idempotent)


