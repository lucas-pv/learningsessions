# 💰 Multi-Agent Finance - Documentação Completa

> **Sistema Híbrido de Classificação Financeira**  
> Regras YAML + GenAI (Llama) + Machine Learning + Auto-Actions

**Versão:** 5.0 | **Data:** 21/01/2026 | **Python:** 3.11+

---

## 📋 Índice

1. [Quick Start](#-quick-start)
2. [Arquitetura](#-arquitetura)
3. [Sistema Híbrido](#-sistema-híbrido-rule-first)
4. [Import Pipeline](#-import-pipeline)
5. [Classificação](#-classificação)
6. [Auto-Actions](#-auto-actions)
7. [Dashboards](#-dashboards)
8. [Categorias & Subcategorias](#-categorias--subcategorias)
9. [Regras YAML](#-regras-yaml)
10. [Workflows Completos](#-workflows-completos)

---

## 🚀 Quick Start

### Instalação

```bash
# Clone e instale
git clone <repo>
cd multi_agent_finance
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
pip install -r requirements.txt
```

### Uso Básico (3 Comandos)

```bash
# 1️⃣ Importar OFX → Database (automático: deduplica + persiste)
python -m scripts.run_pipeline --input data/inputs/*.ofx

# 2️⃣ Classificar com IA Híbrida (Regras + Llama)
python scripts/classify_with_llama.py

# 3️⃣ Revisar e Validar no Dashboard
streamlit run apps/app_ml_review.py
```

**Resultado:** Transações classificadas em 7 dimensões, prontas para análise!

---

## 🏗 Arquitetura

### Visão Geral

```
┌─────────────────────────────────────────────────────────┐
│                    IMPORT PIPELINE                       │
│  OFX Files → Parse → Normalize → Dedupe → SQLite DB     │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│              CLASSIFICATION PIPELINE                     │
│  1. Rules YAML (100% confidence, explicit)              │
│  2. Llama GenAI (zero-shot, 70-80% accuracy)            │
│  3. ML Models (trained on validations, 85-90%)          │
└─────────────────────────────────────────────────────────┘
                            ↓
┌─────────────────────────────────────────────────────────┐
│                 VALIDATION & LEARNING                    │
│  Dashboard → Confirm/Correct → Auto-Actions             │
│  • Auto-classify pending (after each confirmation)      │
│  • Auto-extract rules (every 10 confirmations)          │
└─────────────────────────────────────────────────────────┘
```

### Estrutura de Diretórios

```
multi_agent_finance/
├── src/
│   ├── importing/          # OFX parse, dedup, persistence
│   │   ├── scanner.py      # Path resolution (files/globs/dirs)
│   │   ├── normalizer.py   # OFX → ParsedOFX structure
│   │   ├── dedupe.py       # SHA256 dedupe key generation
│   │   └── service.py      # Multi-file orchestration
│   │
│   ├── storage/            # Database layer
│   │   ├── models.py       # SQLAlchemy ORM (Transaction, etc.)
│   │   └── repo.py         # Repository pattern (upsert)
│   │
│   ├── agents/             # Classification agents
│   │   ├── agent_llama.py  # Hybrid Rule-First + Llama
│   │   ├── agent_02_category.py
│   │   ├── agent_03_subcategory.py
│   │   ├── agent_04_metadata.py
│   │   └── rule_extractor.py  # Auto-extract rules
│   │
│   ├── rules/              # Rule engine
│   │   └── matcher.py      # contains/starts_with/regex
│   │
│   └── core/
│       ├── orchestrator.py # Legacy pipeline (still works)
│       ├── config.py
│       └── logging_config.py
│
├── scripts/
│   ├── run_pipeline.py     # Import OFX → DB (main entry)
│   ├── classify_with_llama.py  # Classify with hybrid
│   └── classify_with_ml.py     # Classify with ML
│
├── apps/
│   ├── app_ml_review.py    # Main dashboard (validation + auto-actions)
│   └── app_dashboard.py    # Analytics dashboard
│
├── data/
│   ├── inputs/             # Place your .ofx files here
│   ├── outputs/            # Generated CSVs
│   ├── kb/                 # Knowledge base
│   │   ├── rules.yaml              # Active rules (USED)
│   │   ├── subcategory_rules.yaml  # Active subcategories
│   │   └── suggested_rules.yaml    # Auto-generated (review)
│   ├── logs/               # Structured JSON logs
│   ├── models/             # Trained ML models
│   └── finance.db          # SQLite database
│
└── DOCUMENTATION.md        # ← You are here
```

---

## 🔀 Sistema Híbrido (Rule-First)

### Como Funciona

```
Transaction Description
        ↓
┌───────────────────────┐
│ 1. Check rules.yaml   │
│    (explicit matches) │
└───────────────────────┘
        ↓
   Match found?
   ├─ ✅ YES → Return rule classification (100% confidence)
   │            DONE ✅
   │
   └─ ❌ NO  → Continue to step 2
              ↓
      ┌───────────────────────┐
      │ 2. Call Llama LLM     │
      │    (zero-shot GenAI)  │
      └───────────────────────┘
              ↓
      ┌───────────────────────┐
      │ 3. User validates     │
      │    (dashboard)        │
      └───────────────────────┘
              ↓
      ┌───────────────────────┐
      │ 4. Auto-Actions       │
      │    • Re-classify      │
      │    • Extract rules    │
      └───────────────────────┘
```

### Quando Usar Cada Camada

| Layer | Use When | Confidence | Speed | Examples |
|-------|----------|-----------|-------|----------|
| **Rules** | Critical transactions, explicit patterns | 100% | Instant | "PRUDENTIAL SEG" → Investimentos/Seguro de Vida |
| **Llama** | Unknown patterns, edge cases | 70-80% | 2-5s/tx | "RESTAURANTE NOVO XYZ" → 🍽 Alimentação |
| **ML** | After training (100+ validations) | 85-90% | <100ms | Bulk classification (faster than Llama) |

---

## 📥 Import Pipeline

### Comando

```bash
# Single file
python -m scripts.run_pipeline --input data/inputs/extrato.ofx

# Multiple files (glob)
python -m scripts.run_pipeline --input data/inputs/*.ofx

# Directory scan (recursive)
python -m scripts.run_pipeline --input-dir data/inputs --recursive

# Custom database
python -m scripts.run_pipeline --input "*.ofx" --db postgresql://user:pass@localhost/finance
```

### Deduplication Strategy

**dedupe_key formula (prefer FITID):**
```python
dedupe_key = SHA256(account_id + ":" + fitid)  # If FITID available
# OR
dedupe_key = SHA256(account_id + ":" + date + ":" + amount + ":" + normalized_desc)
```

**On-Duplicate Strategies:**
- `skip` (default): If file SHA256 exists → skip, no re-parse
- `reimport`: Re-parse file; transactions deduplicated by `dedupe_key` (UPSERT)
- `fail`: Raise error if file SHA256 exists

### Database Models

**Tables:**
- `ImportBatch`: Batch metadata (timestamp, file count, status)
- `SourceFile`: File tracking (path, SHA256, status, tx_count, error_message)
- `Bank`: Bank info (code, name)
- `Account`: Account info (bank_id, account_number, type, currency)
- `Transaction`: Transaction records with:
  - `dedupe_key` (VARCHAR, UNIQUE INDEX)
  - Classification fields (categoria, subcategoria, natureza, etc.)
  - `classification_confirmed` (0/1) - User validation status

### Exit Codes

- `0`: Success or all files skipped
- `2`: One or more files failed

---

## 🤖 Classificação

### 7 Dimensões Simultâneas

Cada transação é classificada em **7 dimensões**:

1. **Categoria** (12 opções)
   - 🏠 Moradia, 🍽 Alimentação, 🚗 Transporte, 👨‍👩‍👧 Família, 🏥 Saúde, 🎓 Educação, 💳 Financeiro, 📈 Investimentos, 🧱 Dívidas, 💰 Entradas, 🎭 Lazer, Outros

2. **Subcategoria** (57+ opções)
   - Ex: Moradia → Aluguel, Condomínio, IPTU, Energia, Água, Gás, Internet, Telefone, Manutenção

3. **Natureza** (5 opções)
   - Despesa, Receita, Investimento, Transferência, Depósito

4. **Recorrência** (4 opções)
   - Fixa mensal, Variável previsível, Ocasional, Pontual

5. **Essencialidade** (4 opções)
   - Essencial, Importante, Dispensável, Luxo

6. **Impacto Futuro** (5 opções)
   - Constrói patrimônio, Mantém patrimônio, Neutro, Corrói patrimônio, Mantém

7. **Grau de Controle** (3 opções)
   - Total, Parcial, Nenhum

### Comandos de Classificação

```bash
# Híbrido (Regras + Llama) - RECOMENDADO
python scripts/classify_with_llama.py

# Machine Learning (após treinamento)
python scripts/classify_with_ml.py

# Legacy pipeline (Agent 1-4, CSV-based)
python -c "
from src.core.orchestrator import run_pipeline
run_pipeline('data/inputs/file.ofx', output_dir='data/outputs')
"
```

### Confidence Scores

- **Rules:** 100% (explicit match)
- **Llama:** 70-80% (zero-shot inference)
- **ML:** 85-90% (after training on 100+ validations)

---

## ⚡ Auto-Actions

### O Que São?

Após cada **confirmação de transação** no dashboard, o sistema pode automaticamente:

1. **Auto-classificar pendentes** (roda Llama em transações não confirmadas)
2. **Auto-extrair regras** (a cada 10 confirmações, analisa padrões e sugere regras)

### Configuração (Dashboard Sidebar)

```
⚡ AUTO-AÇÕES
├─ ✅ 🔄 Auto-classificar após confirmar (ON by default)
├─ ☐ 📝 Extrair regras automaticamente (OFF by default)
├─ 📊 Confirmações desde extração: 3/10
└─ 🔍 Extrair Regras Agora (manual button)
```

### Auto-Classify Workflow

```
User clicks "👍 Confirmar Classificação"
  ↓
Save confirmation (classification_confirmed = 1)
  ↓
IF auto_classify_after_confirm == True:
  ├─ Run: python scripts/classify_with_llama.py
  ├─ Classify pending (classification_confirmed != 1)
  ├─ Use Rule-First (rules.yaml → Llama)
  ├─ Timeout: 5 minutes
  └─ Show: "🤖 Pendentes reclassificados"
```

### Auto-Extract Rules Workflow

```
User confirms transactions (counter: 0 → 10)
  ↓
IF counter >= 10 AND auto_extract_rules == True:
  ├─ Load confirmed transactions (≥10 required)
  ├─ Group by classification (7 dimensions)
  ├─ Filter groups with ≥3 occurrences
  ├─ Extract common keyword (>3 chars, ≥70% frequency)
  ├─ Generate YAML rule suggestion
  ├─ Save to data/kb/suggested_rules.yaml
  ├─ Reset counter to 0
  └─ Show: "✅ X regras sugeridas salvas"
  ↓
User reviews suggested_rules.yaml
  ↓
User copies good rules to rules.yaml
  ↓
Next classification uses new rules automatically!
```

### Rule Extraction Algorithm

```python
1. Group confirmed transactions by (categoria, subcategoria, natureza, ...)
2. Filter groups: count >= 3 occurrences
3. Extract keyword:
   - Tokenize descriptions
   - Find token >3 chars appearing in ≥70% of group
4. Generate YAML:
   rule_id = f"{categoria_slug}_{keyword.lower()}"
   match = {type: "contains", value: keyword}
   set = {all 7 dimensions + conf: 0.90}
5. Save with evidence:
   metadata = {evidence_count: X, examples: [desc1, desc2, desc3]}
```

### Output Example (suggested_rules.yaml)

```yaml
metadata:
  version: "1.0"
  auto_generated: true

suggested_rules:
  - id: "transporte_uber"
    match: {type: "contains", value: "UBER"}
    set:
      categoria: "🚗 Transporte"
      subcategoria: "Uber"
      natureza: "Despesa"
      recorrencia: "Variável previsível"
      essencialidade: "Importante"
      impacto_futuro: "Corrói patrimônio"
      grau_controle: "Total"
      conf: 0.90
      reason: "Padrão identificado: UBER (12 ocorrências)"
    metadata:
      evidence_count: 12
      examples:
        - "UBER VIAGEM 123456"
        - "PAGTO UBER TRIP"
        - "UBER EATS DELIVERY"
```

---

## 📊 Dashboards

### 1. app_ml_review.py (Validação + Auto-Actions)

**Uso:**
```bash
streamlit run apps/app_ml_review.py
# Abre em: http://localhost:8501
```

**Funcionalidades:**
- ✅ Visualizar transações classificadas
- ✅ Filtrar: Pendentes / Confirmadas
- ✅ Confirmar classificação correta (👍)
- ✅ Corrigir classificação errada (✏️)
- ✅ **Adicionar feedback/observações** 💬 (novo!)
- ✅ Auto-classificar após confirmação (toggle)
- ✅ Auto-extrair regras (toggle + manual)
- ✅ Treinar ML models (botão "🚀 Re-treinar ML")
- ✅ Classificar em massa (Llama ou ML)

### Campo de Feedback 💬 (Novo v5.1)

**Para que serve:**
- Adicionar comentários/observações sobre classificações
- Ajudar na revisão e extração de regras
- Registrar casos difíceis ou ambíguos
- Persistido no banco de dados

**Exemplos de uso:**
- "Categoria correta mas subcategoria errada"
- "Difícil de classificar - pode ser 2 categorias"
- "Parece transferência mas é investimento"
- "Verificar se é recorrente ou pontual"

**Integração:**
- Feedback é incluído nas sugestões de regras
- Usado pelo rule_extractor para melhorar padrões
- Disponível em relatórios e análises

**Sidebar Sections:**
```
⚙️ CONFIGURAÇÕES
├─ Database / CSV source
└─ Data range

🤖 MODELOS ML
├─ Status (treinados / não treinados)
├─ Métricas (amostras, acurácia)
├─ Treinar / Re-treinar
└─ Classificar com ML

🦙 LLAMA (GenAI)
├─ Classificar com Llama
└─ Info: não precisa treinamento

⚡ AUTO-AÇÕES
├─ Auto-classificar (toggle)
├─ Auto-extrair (toggle)
├─ Contador (X/10)
└─ Extração manual (button)

📊 ESTATÍSTICAS
├─ Confirmações / Correções / Total
└─ Últimas 5 ações
```

### 2. app_dashboard.py (Analytics)

**Uso:**
```bash
streamlit run apps/app_dashboard.py
```

**Funcionalidades:**
- 📊 KPIs: Total transações, valor entrada/saída, confiança média
- 📈 Gráficos por categoria (quantidade + valor)
- 🥧 Distribuição por natureza, recorrência, essencialidade
- 🔍 Filtros: Data, categoria, subcategoria
- 📋 Tabela de transações (navegável)

---

## 📚 Categorias & Subcategorias

### 12 Categorias Principais

| Emoji | Categoria | Subcategorias | Exemplos |
|-------|-----------|---------------|----------|
| 🏠 | Moradia | 9 | Aluguel, Condomínio, IPTU, Energia, Água |
| 🍽 | Alimentação | 5 | Supermercado, Restaurante, Delivery, Padaria |
| 🚗 | Transporte | 7 | Combustível, Uber, Estacionamento, IPVA |
| 👨‍👩‍👧 | Família | 6 | Escola, Roupas, Brinquedos, Presentes |
| 🏥 | Saúde | 5 | Farmácia, Consulta, Exame, Plano de Saúde |
| 🎓 | Educação | 5 | Cursos, Livros, Material Escolar |
| 💳 | Financeiro | 4 | Tarifas, IOF, Anuidade, Seguros |
| 📈 | Investimentos | 6 | Ações, Renda Fixa, Fundos, Cripto, Previdência, **Seguro de Vida** |
| 🧱 | Dívidas | 4 | Empréstimo, Financiamento, Cartão, Cheque Especial |
| 💰 | Entradas | 3 | Salário, Reembolso, Recebimento Aluguel |
| 🎭 | Lazer | 5 | Cinema, Viagem, Streaming, Festas |
| ❓ | Outros | 0 | Não classificados |

### Subcategorias Completas (57)

```yaml
🏠 Moradia:
  - 1.0 Aluguel
  - 1.1 Condomínio
  - 1.2 IPTU
  - 1.3 Energia elétrica
  - 1.4 Água e esgoto
  - 1.5 Gás
  - 1.6 Internet/TV
  - 1.7 Telefone fixo
  - 1.8 Manutenção/Reforma

🍽 Alimentação:
  - 2.0 Supermercado
  - 2.1 Restaurante
  - 2.2 Delivery
  - 2.3 Padaria
  - 2.4 Bar/Cafeteria

🚗 Transporte:
  - 3.0 Combustível
  - 3.1 Uber/Taxi
  - 3.2 Estacionamento
  - 3.3 IPVA/Licenciamento
  - 3.4 Pedágio
  - 3.5 Manutenção veículo
  - 3.6 Transporte público

👨‍👩‍👧 Família/Filhos:
  - 4.0 Escola/Creche
  - 4.1 Roupas infantis
  - 4.2 Brinquedos
  - 4.3 Presentes
  - 4.4 Mesada
  - 4.5 Atividades extracurriculares

🏥 Saúde:
  - 5.0 Farmácia
  - 5.1 Consulta médica
  - 5.2 Exames
  - 5.3 Plano de saúde
  - 5.4 Dentista

🎓 Educação:
  - 6.0 Cursos
  - 6.1 Livros
  - 6.2 Material escolar
  - 6.3 Mensalidade faculdade
  - 6.4 Certificações

💳 Financeiro:
  - 9.0 Impostos
  - 9.1 IOF
  - 9.2 Tarifas bancárias
  - 9.3 Anuidade cartão
  - 9.4 Seguros
  - 9.5 PIX

📈 Investimentos:
  - 10.0 Ações
  - 10.1 Renda fixa
  - 10.2 Fundos
  - 10.3 Criptomoedas
  - 10.4 Previdência
  - 10.5 Seguro de Vida

🧱 Dívidas:
  - 11.0 Empréstimo
  - 11.1 Financiamento
  - 11.2 Cartão de crédito
  - 11.3 Cheque especial

💰 Entradas:
  - 12.1 Salário
  - 12.2 Reembolso
  - 12.3 Recebimento Aluguel

🎭 Lazer & Estilo:
  - 8.0 Cinema/Teatro
  - 8.1 Viagem/Hotel
  - 8.2 Streaming
  - 8.3 Festas/Eventos
  - 8.4 Academia
```

---

## 📝 Regras YAML

### Estrutura (data/kb/rules.yaml)

```yaml
metadata:
  version: "1.0"
  effective_date: "2024-01-15"

category_rules:
  - id: "rule_001"
    priority: 150               # NOVO: maior = mais importante (default: 100)
    match:
      type: "contains"        # ou: starts_with, regex
      value: "PRUDENTIAL SEG"  # keyword (case-insensitive)
    set:
      categoria: "📈 Investimentos"
      subcategoria: "Seguro de Vida"
      natureza: "Despesa"
      recorrencia: "Fixa mensal"
      essencialidade: "Essencial"
      impacto_futuro: "Constrói patrimônio"
      grau_controle: "Total"
      conf: 0.95
      reason: "Identificado: Seguro de Vida Prudential"
```

### Sistema de Prioridade ⭐

**Regras são aplicadas por PRIORIDADE** (maior = mais importante):

- `priority: 200` = Regras muito específicas (ex: "PRUDENTIAL SEG VIDA")
- `priority: 150` = Regras específicas (ex: regex patterns)
- `priority: 100` = Prioridade padrão (não especificada)
- `priority: 50` = Regras genéricas (ex: "PIX")

**Exemplo de Conflito Resolvido:**
```yaml
- id: "pix_investimento"
  priority: 150        # ← Esta prevalece
  match:
    type: "contains"
    value: "PIX CORRETORA"
  set:
    categoria: "📈 Investimentos"

- id: "pix_geral"
  priority: 100        # ← Não será aplicada se a acima der match
  match:
    type: "contains"
    value: "PIX"
  set:
    categoria: "💳 Financeiro"
```

### Vigilante de Regras 👁️

**Validação automática** detecta:
- ✅ Regras duplicadas
- ✅ Regras conflitantes (padrões sobrepostos)
- ✅ Prioridades inválidas

**Uso:**
```bash
# Validar regras
python scripts/validate_rules.py

# Modo watch (monitora arquivo)
python scripts/validate_rules.py --watch

# Sugerir prioridades automáticas
python scripts/validate_rules.py --auto-fix
```

**Pre-commit Hook** (opcional):
```bash
# .git/hooks/pre-commit
#!/bin/bash
python scripts/validate_rules.py || exit 1
```

### Tipos de Match

| Tipo | Descrição | Exemplo | Use Case |
|------|-----------|---------|----------|
| `contains` | Substring match | `"UBER"` | Palavras-chave simples |
| `contains` (OR) | Multiple patterns | `"UBER\|99"` | Múltiplas palavras (pipe `\|`) |
| `starts_with` | Prefix match | `"DEB AUTOR"` | Padrões específicos no início |
| `regex` | Regular expression | `"^IOF\\s+\\d+"` | Padrões complexos |

### Exemplo Real: PRUDENTIAL SEG

```yaml
# data/kb/rules.yaml
- id: "investimentos_seguro_vida"
  match: { type: "contains", value: "PRUDENTIAL SEG" }
  set:
    categoria: "📈 Investimentos"
    subcategoria: "Seguro de Vida"
    natureza: "Despesa"
    recorrencia: "Fixa mensal"
    essencialidade: "Essencial"
    impacto_futuro: "Constrói patrimônio"
    grau_controle: "Total"
    conf: 0.95
    reason: "Identificado: Seguro de Vida Prudential"

# data/kb/subcategory_rules.yaml
- id: invest_seguro_vida
  parent_categoria: "📈 Investimentos"
  match: { type: "contains", value: "PRUDENTIAL SEG" }
  set:
    subcategoria: "Seguro de Vida"
    conf: 0.95
    reason: "Subcategoria: Seguro de Vida"
```

### Como Adicionar Nova Regra

```bash
# 1. Editar rules.yaml
nano data/kb/rules.yaml

# 2. Adicionar regra (copiar template acima)

# 3. Salvar e re-classificar
python scripts/classify_with_llama.py

# 4. Verificar logs
tail -f data/logs/agent_llama.log
# Buscar por: "✅ REGRA MATCH: rule_id"
```

### Prioridade

Regras são aplicadas **na ordem do arquivo**. Primeira match ganha!

**Recomendação:**
1. Regras mais específicas no topo (ex: regex)
2. Regras intermediárias no meio (ex: starts_with)
3. Regras genéricas no fim (ex: contains)

---

## 🔄 Workflows Completos

### Workflow 1: Novo Usuário (Setup Inicial)

```bash
# 1. Instalar
git clone <repo>
cd multi_agent_finance
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

# 2. Preparar dados
mkdir -p data/inputs
cp ~/Downloads/*.ofx data/inputs/

# 3. Importar OFX
python -m scripts.run_pipeline --input data/inputs/*.ofx

# 4. Classificar com Llama (primeira vez)
python scripts/classify_with_llama.py
# Aguardar: ~2-5s por transação

# 5. Revisar no dashboard
streamlit run apps/app_ml_review.py
# Navegador abre em http://localhost:8501

# 6. Validar transações
# - Ver transação 1/N
# - Se correta: "👍 Confirmar"
# - Se errada: "✏️ Editar" → corrigir → salvar
# - Auto-classify roda automaticamente (se enabled)
# - Continuar até transação N

# 7. Após 10 confirmações: Revisar regras sugeridas
cat data/kb/suggested_rules.yaml
# Copiar boas regras para data/kb/rules.yaml

# 8. Re-classificar com novas regras
python scripts/classify_with_llama.py

# 9. Treinar ML (quando tiver 100+ validações)
# Dashboard → Sidebar → "🚀 Re-treinar ML"

# 10. Novo OFX (fluxo contínuo)
python -m scripts.run_pipeline --input data/inputs/novo.ofx
python scripts/classify_with_llama.py
# Loop: Validar → Auto-actions → Melhorar
```

### Workflow 2: Importação Regular (Mensal)

```bash
# 1. Baixar novo extrato OFX
# (do banco, mês atual)

# 2. Mover para inputs
mv ~/Downloads/extrato_*.ofx data/inputs/

# 3. Importar (deduplica automaticamente)
python -m scripts.run_pipeline --input data/inputs/extrato_*.ofx

# 4. Classificar (usa regras + Llama)
python scripts/classify_with_llama.py

# 5. Revisar apenas pendentes
streamlit run apps/app_ml_review.py
# Filtro: "⏳ Apenas Pendentes"

# 6. Confirmar/Corrigir rapidamente
# Auto-classify roda após cada confirmação

# 7. Se 10+ confirmações: Revisar suggested_rules.yaml
# Merge boas regras → rules.yaml

# 8. Dashboard analytics (opcional)
streamlit run apps/app_dashboard.py
```

### Workflow 3: Adicionar Regra Específica

```bash
# 1. Identificar padrão
# Exemplo: "NETFLIX" sempre = 🎭 Lazer / Streaming

# 2. Editar rules.yaml
nano data/kb/rules.yaml

# 3. Adicionar regra
- id: "lazer_netflix"
  match: { type: "contains", value: "NETFLIX" }
  set:
    categoria: "🎭 Lazer & Estilo"
    subcategoria: "Streaming"
    natureza: "Despesa"
    recorrencia: "Fixa mensal"
    essencialidade: "Dispensável"
    impacto_futuro: "Corrói patrimônio"
    grau_controle: "Total"
    conf: 0.95
    reason: "Identificado: Netflix streaming"

# 4. Re-classificar
python scripts/classify_with_llama.py

# 5. Verificar logs
tail -f data/logs/agent_llama.log | grep "NETFLIX"
# Deve aparecer: "✅ REGRA MATCH: lazer_netflix"
```

### Workflow 4: Treinar ML Models

```bash
# Pré-requisitos: 100+ transações validadas

# 1. Verificar confirmações
sqlite3 data/finance.db "SELECT COUNT(*) FROM transactions WHERE classification_confirmed = 1;"

# 2. Treinar via dashboard
streamlit run apps/app_ml_review.py
# Sidebar → "🚀 Re-treinar ML com Correções"

# 3. Aguardar treinamento (1-2 min)
# Métricas aparecem: Amostras, Acurácia

# 4. Classificar com ML (mais rápido que Llama)
# Sidebar → "🔮 Classificar com ML"

# 5. Revisar predições
# ML: ~90% accuracy, <100ms por transação
# Llama: ~75% accuracy, 2-5s por transação
```

### Workflow 5: Debugging

```bash
# Ver logs estruturados
tail -f data/logs/agent_llama.log
tail -f data/logs/orchestrator.jsonl

# Verificar transações específicas
sqlite3 data/finance.db "
SELECT 
  description_raw, 
  categoria, 
  subcategoria, 
  classification_confirmed 
FROM transactions 
WHERE description_raw LIKE '%PRUDENTIAL%';
"

# Testar regra específica
.venv/bin/python -c "
from src.agents.agent_llama import LlamaClassifier
classifier = LlamaClassifier()
result = classifier._apply_rules('DEB AUTOR PRUDENTIAL SEG VIDA')
print(result)
"

# Re-importar arquivo específico (force)
python -m scripts.run_pipeline \
  --input data/inputs/specific.ofx \
  --on-duplicate reimport

# Limpar database (CUIDADO!)
rm data/finance.db
python -m scripts.run_pipeline --input data/inputs/*.ofx
```

---

## 🎯 Métricas de Sucesso

### Semana 1
- ✅ 50 transações confirmadas
- ✅ Auto-classify funcionando (após cada confirmação)
- ✅ 1-2 extrações manuais de regras
- ✅ 5-10 regras ativas em rules.yaml

### Mês 1
- ✅ 200 transações confirmadas
- ✅ 20-30 regras ativas
- ✅ 30-50% de transações usando regras (não Llama)
- ✅ Primeiro treinamento ML

### Mês 3
- ✅ 500+ transações confirmadas
- ✅ 50+ regras ativas
- ✅ 50%+ transações usando regras
- ✅ ML com 85-90% acurácia
- ✅ Sistema maduro: 50% rules, 30% ML, 20% Llama

---

## 🐛 Troubleshooting

### Problema: Llama muito lento

**Sintoma:** Classificação demora >10s por transação

**Solução:**
```bash
# 1. Verificar GPU disponível
python -c "import torch; print(torch.cuda.is_available())"

# 2. Se False, considerar:
#    - Usar CPU (mais lento, mas funciona)
#    - Reduzir batch size
#    - Usar ML após treinar (muito mais rápido)

# 3. Treinar ML e substituir Llama:
streamlit run apps/app_ml_review.py
# Treinar ML → Classificar com ML
```

### Problema: Regras não matching

**Sintoma:** Transação esperada não usa regra

**Debug:**
```bash
# 1. Testar regra isoladamente
python -c "
from src.agents.agent_llama import LlamaClassifier
c = LlamaClassifier()
desc = 'SUA DESCRIÇÃO AQUI'
result = c._apply_rules(desc)
print('Match:', result)
"

# 2. Verificar normalização
print(desc.upper().strip())

# 3. Verificar rules.yaml (YAML válido?)
python -c "
import yaml
with open('data/kb/rules.yaml') as f:
    data = yaml.safe_load(f)
print(f'{len(data[\"category_rules\"])} regras carregadas')
"
```

### Problema: Auto-classify não funciona

**Sintoma:** Confirmação não roda Llama automaticamente

**Solução:**
```bash
# 1. Verificar checkbox no dashboard
# Sidebar → ⚡ AUTO-AÇÕES → ✅ Auto-classificar após confirmar

# 2. Verificar logs
tail -f data/logs/agent_llama.log

# 3. Timeout? Aumentar em app_ml_review.py:
# timeout=300 → timeout=600 (10 minutos)
```

### Problema: Suggested rules vazio

**Sintoma:** Extração não gera regras

**Causa:** Padrões insuficientes (precisa ≥3 ocorrências)

**Solução:**
```bash
# 1. Verificar confirmações
sqlite3 data/finance.db "
SELECT categoria, COUNT(*) as count
FROM transactions
WHERE classification_confirmed = 1
GROUP BY categoria
HAVING count >= 3;
"

# 2. Reduzir threshold (rule_extractor.py):
min_occurrences = 3  # → 2 (menos restritivo)
keyword_frequency = 0.7  # → 0.6 (60%)
```

---

## 📚 Referências Técnicas

### Database Schema

```sql
CREATE TABLE transactions (
    id INTEGER PRIMARY KEY,
    dedupe_key VARCHAR UNIQUE NOT NULL,  -- SHA256 hash
    account_id INTEGER,
    description_raw TEXT,
    amount DECIMAL,
    posted_at DATE,
    
    -- Classification (7 dimensions)
    categoria VARCHAR,
    subcategoria VARCHAR,
    natureza VARCHAR,
    recorrencia VARCHAR,
    essencialidade VARCHAR,
    impacto_futuro VARCHAR,
    grau_controle VARCHAR,
    
    -- Metadata
    classification_confirmed INTEGER DEFAULT 0,  -- 0=pending, 1=confirmed
    classification_reasoning TEXT,
    created_at TIMESTAMP,
    updated_at TIMESTAMP
);

CREATE INDEX idx_dedupe ON transactions(dedupe_key);
CREATE INDEX idx_confirmed ON transactions(classification_confirmed);
```

### API Endpoints (Não implementado ainda)

**Futuro:** REST API para integração externa

```
POST /api/v1/transactions/import
POST /api/v1/transactions/classify
GET  /api/v1/transactions?status=pending
PUT  /api/v1/transactions/:id/confirm
GET  /api/v1/rules
POST /api/v1/rules/suggest
```

---

## 🔮 Roadmap

### v5.1 (Próximo)
- [ ] Ensemble voting (Rules + ML + Llama consensus)
- [ ] Web dashboard (substituir Streamlit)
- [ ] Export para Excel/Google Sheets
- [ ] Notificações (email quando extração de regras completa)

### v5.2 (Futuro)
- [ ] Multi-usuário (auth + isolamento)
- [ ] REST API completa
- [ ] Mobile app (iOS/Android)
- [ ] Integração Open Banking (Brasil)

### v6.0 (Visão)
- [ ] Fine-tuning Llama com dados do usuário
- [ ] Graph database para relações (beneficiários, merchants)
- [ ] Previsão de despesas futuras (time series)
- [ ] Alertas inteligentes (anomalias, orçamento)

---

## 📄 License

MIT License - veja LICENSE file

---

## 🤝 Contribuindo

Pull requests são bem-vindos!

**Setup Dev:**
```bash
# Fork + clone
git clone <your-fork>
cd multi_agent_finance

# Install dev dependencies
pip install -r requirements.txt
pip install -r requirements-dev.txt  # pytest, black, etc.

# Run tests
pytest tests/

# Format code
black src/ apps/ scripts/
```

---

## 📞 Suporte

- **Issues:** GitHub Issues
- **Docs:** Este arquivo (DOCUMENTATION.md)
- **Logs:** `data/logs/*.jsonl` (structured JSON)

---

**Last Updated:** 21/01/2026  
**Version:** 5.0  
**Status:** ✅ Production Ready
