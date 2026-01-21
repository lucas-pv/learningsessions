# 💰 Multi-Agent Finance

**Sistema Híbrido de Classificação Financeira com IA**  
Regras YAML + GenAI (Llama) + Machine Learning + Auto-Actions

[![Versão](https://img.shields.io/badge/version-5.0-blue.svg)](https://github.com)
[![Python](https://img.shields.io/badge/python-3.11+-green.svg)](https://python.org)
[![License](https://img.shields.io/badge/license-MIT-orange.svg)](LICENSE)

---

## 🚀 Quick Start (3 Comandos)

```bash
# 1️⃣ Importar OFX → Database
python -m scripts.run_pipeline --input data/inputs/*.ofx

# 2️⃣ Classificar com IA Híbrida (Regras + Llama)
python scripts/classify_with_llama.py

# 3️⃣ Revisar e Validar no Dashboard
streamlit run apps/app_ml_review.py
```

**📖 Documentação Completa:** [DOCUMENTATION.md](DOCUMENTATION.md)

---

## ✨ Características

### 🔀 Sistema Híbrido (Rule-First)
```
Transaction → 1. Regras YAML (100% confiança)
              2. Llama GenAI (70-80% acurácia)
              3. ML Models (85-90% após treino)
              4. Validação Humana (dashboard)
```

### ⚡ Auto-Actions
- ✅ **Auto-classificar** após cada confirmação (roda Llama em pendentes)
- ✅ **Auto-extrair regras** a cada 10 confirmações (sugere padrões)
- ✅ Sistema **auto-melhora** continuamente

### 📊 7 Dimensões Simultâneas
1. **Categoria** (12 opções): 🏠 Moradia, 🍽 Alimentação, 🚗 Transporte, 📈 Investimentos...
2. **Subcategoria** (57+ opções): Aluguel, Restaurante, Uber, Seguro de Vida...
3. **Natureza** (5): Despesa, Receita, Investimento, Transferência, Depósito
4. **Recorrência** (4): Fixa mensal, Variável previsível, Ocasional, Pontual
5. **Essencialidade** (4): Essencial, Importante, Dispensável, Luxo
6. **Impacto Futuro** (5): Constrói/Mantém/Corrói patrimônio
7. **Grau de Controle** (3): Total, Parcial, Nenhum

---

## 📁 Estrutura do Projeto

```
multi_agent_finance/
├── 📄 README.md                    ← Você está aqui
├── 📄 DOCUMENTATION.md             ← 📖 DOCUMENTAÇÃO COMPLETA
│
├── 📂 data/
│   ├── inputs/                     ← Seus arquivos OFX aqui
│   ├── outputs/                    ← CSVs classificados
│   ├── kb/
│   │   ├── rules.yaml              ← Regras ativas (USADO)
│   │   ├── subcategory_rules.yaml  ← Subcategorias
│   │   └── suggested_rules.yaml    ← Auto-gerado (revisar)
│   ├── models/                     ← ML models treinados
│   ├── logs/                       ← Logs estruturados (JSON)
│   └── finance.db                  ← Database SQLite
│
├── 📂 src/
│   ├── importing/                  ← OFX parse + deduplicação
│   ├── storage/                    ← Database ORM (SQLAlchemy)
│   ├── agents/                     ← Classifiers (Llama, ML, Rules)
│   ├── rules/                      ← Rule engine (matcher)
│   └── core/                       ← Orchestrator + config
│
├── 📂 scripts/
│   ├── run_pipeline.py             ← Import OFX → DB (main)
│   ├── classify_with_llama.py      ← Classify: Rules + Llama
│   └── classify_with_ml.py         ← Classify: ML models
│
├── 📂 apps/
│   ├── app_ml_review.py            ← 🎯 Dashboard principal (validação)
│   └── app_dashboard.py            ← 📊 Dashboard analytics
│
└── 📂 tests/                       ← Testes automatizados
```

---

## 📚 Documentação

- **[📚 Índice Completo](docs/INDEX.md)** ⭐ - Navegação de toda a documentação
- **[⚡ Quick Start](docs/QUICK_START.md)** - Guia rápido de uso
- **[🏗️ Arquitetura](docs/ARCHITECTURE.md)** - Arquitetura técnica completa
- **[🗺️ Taxonomia](docs/TAXONOMY_MAP.md)** - Mapa das 11 categorias + 54 subcategorias

---

## 🎯 Principais Features

### 🔄 Ciclo de Melhoria Contínua
```
Import OFX → Classify (Rules + Llama) → Validate → Auto-Actions
    ↑                                                    ↓
    └───────────── Extract New Rules ←──────────────────┘
```

### 🎯 Métricas de Sistema

| Métrica | Valor |
|---------|-------|
| Categorias | 12 principais |
| Subcategorias | 57+ detalhadas |
| Dimensões | 7 simultâneas |
| Rules | Dinâmico (auto-extração) |
| Llama Accuracy | 70-80% (zero-shot) |
| ML Accuracy | 85-90% (após treino) |
| Rules Confidence | 100% (explicit) |

---

## 🛠️ Instalação

```bash
# 1. Clone
git clone <repo>
cd multi_agent_finance

# 2. Virtual env
python -m venv .venv
source .venv/bin/activate  # macOS/Linux
# .venv\Scripts\activate   # Windows

# 3. Dependências
pip install -r requirements.txt

# 4. Preparar diretórios
mkdir -p data/inputs data/outputs

# 5. Adicionar OFX
cp ~/Downloads/*.ofx data/inputs/

# 6. Pronto!
```

---

## 📖 Documentação

| Documento | Descrição |
|-----------|-----------|
| **[DOCUMENTATION.md](DOCUMENTATION.md)** | 📖 **Documentação completa** (leia primeiro!) |
| [.github/copilot-instructions.md](.github/copilot-instructions.md) | Guia para desenvolvedores/IA |

---

## 🚨 Troubleshooting Rápido

**Problema:** Llama muito lento  
**Solução:** Treine ML e use ML classifier (100x mais rápido)

**Problema:** Muitas transações em "Outros"  
**Solução:** Adicione regras em `data/kb/rules.yaml` ou ative auto-extract

**Problema:** Regra não matching  
**Solução:** Veja [DOCUMENTATION.md → Debugging](DOCUMENTATION.md#-workflows-completos)

---

## 🤝 Contribuindo

Pull requests são bem-vindos! Veja [DOCUMENTATION.md](DOCUMENTATION.md) para detalhes técnicos.

---

## 📄 Licença

MIT License

---

## 📞 Suporte

- 🐛 **Issues:** GitHub Issues
- 📖 **Docs:** [DOCUMENTATION.md](DOCUMENTATION.md)
- 📂 **Logs:** `data/logs/*.jsonl`

---

**Versão:** 5.0 | **Status:** ✅ Production Ready | **Updated:** 21/01/2026

⭐ **Se este projeto foi útil, considere dar uma estrela!**
