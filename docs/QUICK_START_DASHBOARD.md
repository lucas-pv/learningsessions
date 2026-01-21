# 🚀 Quick Start - Dashboard

## Iniciar agora:

```bash
# Navegue até a pasta do projeto
cd /Users/lucaspereira/multi_agent_finance

# Execute o script (RECOMENDADO):
./run_dashboard.sh

# Ou execute direto:
/Users/lucaspereira/multi_agent_finance/.venv/bin/python -m streamlit run app_dashboard.py
```

Seu navegador abrirá em **http://localhost:8501** 🎉

---

## ✨ O que você verá:

### 📊 KPIs principais (Top)
```
📝 Transações: 83
💰 Total: R$ 17,559.46 (entrada) vs R$ -21,958.19 (saída)
🎯 Confiança: 0.84 (84%)
📊 Entrada/Saída: Separado
```

### 🎯 Filtros interativos (Esquerda)
- **Data**: Escolha o período
- **Categoria**: Filtre por C1-C5, C9
- **Recorrência**: R1, R2, R3
- **Controlabilidade**: G1, G2, G3
- **Beneficiário**: B1, B2, B3, B4
- **Tipo**: Débito/Crédito

### 📊 Gráficos (4 Dimensões)

#### Dimensão 1: Categoria
- Quantidade por categoria (barras horizontais)
- Valor por categoria (barras - verde entrada, vermelho saída)

#### Dimensão 2: Recorrência
- Distribuição R1/R2/R3 (pizza)
- Frequência estimada (barras)
- Confiança média (barras)

#### Dimensão 3: Controlabilidade
- Distribuição G1/G2/G3 (pizza colorida)
- Valor por controlabilidade (barras)

#### Dimensão 4: Beneficiário
- Distribuição B1/B3/B4 (pizza - B2 = 0)
- Valor por beneficiário (barras)

### 🔗 Análise Cruzada
- **Heatmap 1**: Categoria vs Beneficiário
- **Heatmap 2**: Controlabilidade vs Recorrência

### 📋 Tabela Completa
- 83 transações com todas as dimensões
- Selecione quais colunas visualizar
- **📥 Baixe os dados filtrados em CSV**

### 📈 Resumo Estatístico
- Contagem por cada dimensão
- Valores totais por dimensão
- Quadro com todos os KPIs

---

## 💡 Casos de Uso

### Caso 1: Entender controlabilidade
1. Filtro: **Controlabilidade = Totalmente (G3)**
2. Veja o heatmap **Categoria vs Beneficiário**
3. Encontre as maiores despesas que você consegue controlar

### Caso 2: Analisar gastos com família
1. Filtro: **Beneficiário = Família (B3)**
2. Foco no gráfico de **Recorrência**
3. Veja o **Heatmap de Categoria vs Beneficiário**
4. Entenda que tipos de gasto com família

### Caso 3: Comparar períodos
1. Altere **Data de início/fim**
2. Todos os gráficos atualizam **em tempo real**
3. Exporte os dados com **"Baixar dados filtrados"**

### Caso 4: Identificar padrões
1. Deixe todos os filtros em branco (ver tudo)
2. Foque em **Dimensão 2: Recorrência**
3. Identifique se é **Único (R1)**, **Periódico (R2)**, ou **Variável (R3)**

---

## 🎨 Tema Customizado

O dashboard tem:
- 🔵 Azul primário (#1f77b4) - cores dos gráficos
- ⚪ Fundo branco limpo
- 📊 Plotly gráficos interativos
- 📱 Responsive (funciona em desktop e tablet)

---

## ⚡ Performance

- ✅ Cache automático de dados (primeira vez pode demorar 1-2s)
- ✅ Filtros atualizam em <0.5s
- ✅ Gráficos reagem em tempo real
- ✅ Sem limite de transações (carrega 83 facilmente)

---

## 🛠️ Troubleshooting

**Erro: "ModuleNotFoundError: No module named 'streamlit'"**
```bash
pip install streamlit plotly
```

**Erro: "Arquivo não encontrado: transacoes_beneficiario.csv"**
```bash
PYTHONPATH=. python3 test_beneficiary.py
```

**Dashboard não abre no navegador?**
→ Acesse manualmente: http://localhost:8501

**Gráficos vazios?**
→ Verifique se os filtros deixaram alguma transação. Desmarque algum filtro.

---

## 📚 Documentação Completa

Leia [DASHBOARD_README.md](DASHBOARD_README.md) para guia detalhado com todas as funcionalidades.

---

**Pronto? Rode agora:** `./run_dashboard.sh` 🚀
