# 📊 Dashboard Architecture

## Layout Visual

```
┌─────────────────────────────────────────────────────────────────────────────┐
│ 📊 ControlTower Dashboard - 4 Dimensões                    [x] [-] [o]       │
├──────────────────────┬──────────────────────────────────────────────────────┤
│                      │                                                       │
│ 🎯 FILTROS          │  ┌────────────────────────────────────────────────┐   │
│                      │  │ 📝: 83 tx │ 💰: R$ 17K | 🎯: 0.84 | 📊: Entrada │   │
│ 📅 Data:            │  └────────────────────────────────────────────────┘   │
│ [start] - [end]     │                                                       │
│                      │  📂 DIMENSÃO 1: CATEGORIA                             │
│ 🏷️ Categoria:      │  ┌──────────────┐        ┌──────────────────┐        │
│ ☑ Contas Fixas     │  │ Qtd por Cat. │        │ Valor por Cat.   │        │
│ ☑ Receitas         │  │ (barras)     │        │ (entrada/saída)  │        │
│ ☑ Lazer            │  └──────────────┘        └──────────────────┘        │
│ ☑ ...              │                                                       │
│                      │  🔄 DIMENSÃO 2: RECORRÊNCIA                           │
│ 🔄 Recorrência:    │  ┌──────────┐  ┌──────────┐  ┌──────────┐            │
│ ☑ R1 (Único)       │  │ Pizza    │  │ Freq.    │  │ Conf.    │            │
│ ☑ R2 (Periódico)   │  │ R1/R2/R3 │  │ Est.     │  │ Média    │            │
│ ☑ R3 (Variável)    │  └──────────┘  └──────────┘  └──────────┘            │
│                      │                                                       │
│ 🎛️ Controlab.:     │  🎛️ DIMENSÃO 3: CONTROLABILIDADE                      │
│ ☑ G1 (Não Ctrl)    │  ┌──────────┐        ┌──────────────────┐           │
│ ☑ G2 (Parcial)     │  │ Pizza    │        │ Valor por Ctrl.  │           │
│ ☑ G3 (Total)       │  │ G1/G2/G3 │        │ (barras)         │           │
│                      │  └──────────┘        └──────────────────┘           │
│ 👤 Beneficiário:    │                                                       │
│ ☑ B1 (Você)        │  👤 DIMENSÃO 4: BENEFICIÁRIO                          │
│ ☑ B3 (Família)     │  ┌──────────┐        ┌──────────────────┐           │
│ ☑ B4 (Terceiros)   │  │ Pizza    │        │ Valor por Benef. │           │
│                      │  │ B1/B3/B4 │        │ (barras)         │           │
│ 📤 Tipo:            │  └──────────┘        └──────────────────┘           │
│ ☑ Débito            │                                                       │
│ ☑ Crédito           │  🔗 ANÁLISE CRUZADA                                  │
│                      │  ┌──────────────────┐  ┌──────────────────┐        │
│                      │  │ Cat. vs Benef.   │  │ Ctrl. vs Rec.    │        │
│                      │  │ (heatmap valores)│  │ (heatmap qtd)    │        │
│                      │  └──────────────────┘  └──────────────────┘        │
└──────────────────────┴──────────────────────────────────────────────────────┘

┌─────────────────────────────────────────────────────────────────────────────┐
│ 📋 TABELA DE TRANSAÇÕES                                                     │
├─────────────────────────────────────────────────────────────────────────────┤
│ Selecionar colunas: ☑ Data ☑ Descrição ☑ Valor ☑ Categoria ...           │
├─────────────────────────────────────────────────────────────────────────────┤
│ Data      │ Descrição           │ Valor      │ Cat.        │ Rec. │ ...   │
├───────────┼─────────────────────┼────────────┼─────────────┼──────┼──────┤
│ 11/01/26  │ PIX LUCAS P         │ R$ 5.000   │ Receitas    │ R1   │ ...  │
│ 12/01/26  │ ANA CRI LIMPEZA     │ -R$ 250    │ Serviços    │ R2   │ ...  │
│ 13/01/26  │ INSTITUTO D TERAPIA │ -R$ 150    │ Contas Fixas│ R3   │ ...  │
│ ...       │ ...                 │ ...        │ ...         │ ...  │ ...  │
└─────────────────────────────────────────────────────────────────────────────┘

                        📥 Baixar dados filtrados (CSV)

┌─────────────────────────────────────────────────────────────────────────────┐
│ 📈 RESUMO ESTATÍSTICO                                                       │
├──────────────────┬──────────────────┬──────────────────┬──────────────────┤
│ CATEGORIA        │ RECORRÊNCIA      │ CONTROLABILIDADE │ BENEFICIÁRIO     │
├──────────────────┼──────────────────┼──────────────────┼──────────────────┤
│ Contas: 23 tx    │ R1: 45 tx        │ G1: 8 tx         │ B1: 64 tx        │
│ Receitas: 12 tx  │ R2: 25 tx        │ G2: 13 tx        │ B3: 9 tx         │
│ Lazer: 8 tx      │ R3: 13 tx        │ G3: 62 tx        │ B4: 10 tx        │
│ ...              │ ...              │ ...              │ ...              │
└──────────────────┴──────────────────┴──────────────────┴──────────────────┘
```

---

## 📊 Fluxo de Dados

```
data/outputs/transacoes_beneficiario.csv (83 tx × 24 cols)
                     ↓
          app_dashboard.py (Streamlit)
                     ↓
        ┌────────────┴────────────┐
        ↓                         ↓
    FILTROS               VISUALIZAÇÕES
    (sidebar)             (main content)
        ├─ Data                   ├─ KPIs (4)
        ├─ Categoria             ├─ Dim1: 2 gráficos
        ├─ Recorrência           ├─ Dim2: 3 gráficos
        ├─ Controlabilidade      ├─ Dim3: 2 gráficos
        ├─ Beneficiário          ├─ Dim4: 2 gráficos
        └─ Tipo                  ├─ Análise Cruzada: 2 heatmaps
                                 ├─ Tabela: 83 tx interativa
                                 └─ Resumo: 4 quadros
```

---

## 🎨 Componentes Streamlit

```python
# Layout Structure
st.set_page_config()              # Configurar página
st.sidebar.multiselect()          # Filtros
st.metric()                       # KPIs
st.plotly_chart()                 # Gráficos
st.dataframe()                    # Tabela
st.download_button()              # Download CSV
st.markdown()                     # Texto/HTML
```

---

## 🎯 Fluxo de Interação do Usuário

```
Usuário abre dashboard
         ↓
Visualiza KPIs (todos os dados)
         ↓
Ajusta filtros (sidebar esquerda)
         ↓
Todos os gráficos atualizam EM TEMPO REAL
         ↓
Clica em abas/tabelas para explorar
         ↓
Seleciona colunas da tabela
         ↓
Clica "Baixar dados filtrados"
         ↓
Arquivo CSV é salvo
```

---

## 📐 Dimensões do Dashboard

### Componentes por Dimensão

| Dimensão | Gráfico 1 | Gráfico 2 | Gráfico 3 | Dados | Análise |
|----------|-----------|-----------|-----------|-------|---------|
| 1. Cat. | Qtd (barras H) | Valor (barras V) | - | Tabela | Cruzada |
| 2. Rec. | Pizza (R1/R2/R3) | Freq. (barras) | Conf. (barras) | Tabela | Cruzada |
| 3. Ctrl. | Pizza (G1/G2/G3) | Valor (barras) | - | Tabela | Cruzada |
| 4. Ben. | Pizza (B1/B3/B4) | Valor (barras) | - | Tabela | Cruzada |

---

## 🎨 Esquema de Cores

```
Categoria 1 (Azul):        #1f77b4  ▓▓▓▓▓
Categoria 2 (Laranja):     #ff7f0e  ▓▓▓▓▓
Categoria 3 (Verde):       #2ca02c  ▓▓▓▓▓
Vermelho (Saídas):         #d62728  ▓▓▓▓▓
Roxo (Frequência):         #9467bd  ▓▓▓▓▓
Ciano (Confiança):         #17becf  ▓▓▓▓▓

Fundo:                     #ffffff  ▓▓▓▓▓
Secundário:                #f0f2f6  ▓▓▓▓▓
Texto:                     #31333f  ▓▓▓▓▓
```

---

## 📱 Responsividade

- ✅ Desktop (1920x1080): Perfeito
- ✅ Laptop (1366x768): Bom
- ⚠️ Tablet (768x1024): Sidebar deslizável
- ⚠️ Mobile (360x640): Layout em colunas

---

## ⚡ Performance Benchmarks

| Operação | Tempo |
|----------|-------|
| Carregamento inicial | 1-2s |
| Cache de dados | <100ms |
| Atualizar filtro | 0.3-0.5s |
| Redraw gráficos | 0.5-1s |
| Download CSV | <1s |

---

## 🔧 Stack Técnico

```
Frontend:
  - Streamlit (UI framework)
  - Plotly (gráficos interativos)
  - Pandas (data processing)

Backend:
  - Python 3.11+
  - Arquivo CSV local

Deployment:
  - Streamlit Cloud (opcional)
  - ou localhost:8501
```

---

## 📦 Dependências

```
streamlit==1.28.0+
plotly==5.18.0+
pandas==2.3.3
```

---

**Gerado em**: 20/01/2026
