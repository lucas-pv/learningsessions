# 📊 ControlTower Dashboard - Guia de Uso

## O que é?

Um **dashboard interativo em Streamlit** que permite visualizar todas as 4 dimensões de classificação de transações:

1. **📂 Dimensão 1: Categoria** (C1-C5, C9)
2. **🔄 Dimensão 2: Recorrência** (R1-R3)
3. **🎛️ Dimensão 3: Controlabilidade** (G1-G3)
4. **👤 Dimensão 4: Beneficiário** (B1-B4)

## Como executar?

### Pré-requisitos

Certifique-se de que o pipeline foi executado:

```bash
# Se ainda não fez, execute a classificação completa
python3 test_beneficiary.py
```

Isso gera o arquivo `data/outputs/transacoes_beneficiario.csv` com todas as 24 colunas.

### Iniciar o Dashboard

```bash
streamlit run app_dashboard.py
```

O dashboard abrirá automaticamente no navegador (por padrão em `http://localhost:8501`).

## Funcionalidades

### 🎯 Filtros (Sidebar Esquerda)

Customize a visualização com filtros em tempo real:

- **Data**: Selecione o intervalo de datas (início e fim)
- **Categoria**: Filtre por uma ou mais categorias
- **Recorrência**: Filtre por tipo de recorrência (Único, Periódico, Variável)
- **Controlabilidade**: Filtre por nível de controle (Não Controlável, Parcialmente, Totalmente)
- **Beneficiário**: Filtre por quem recebe/envia (Você, Família, Terceiros, Crianças)
- **Tipo de transação**: Filtre por débito/crédito

Os filtros funcionam em **tempo real** - mude qualquer um e o dashboard inteiro atualiza!

### 📊 Visualizações Principais

#### 1️⃣ KPIs (Top)
- 📝 **Transações**: Quantidade filtrada
- 💰 **Total**: Valor total movimentado
- 🎯 **Confiança**: Média de confiança entre todas as dimensões
- 📊 **Entrada/Saída**: Totais separados

#### 2️⃣ Dimensão 1: Categoria
- **Gráfico de barras**: Quantidade de transações por categoria
- **Gráfico de barras**: Valor movimentado por categoria (vermelho=saída, verde=entrada)

#### 3️⃣ Dimensão 2: Recorrência
- **Pizza**: Distribuição entre Único (R1), Periódico (R2), Variável (R3)
- **Barras**: Frequência estimada (semanal, quinzenal, mensal, anual)
- **Barras**: Confiança média de cada tipo

#### 4️⃣ Dimensão 3: Controlabilidade
- **Pizza**: Distribuição entre Não Controlável, Parcialmente, Totalmente
- **Barras**: Valor movimentado por controlabilidade

#### 5️⃣ Dimensão 4: Beneficiário
- **Pizza**: Distribuição entre Você, Crianças, Família, Terceiros
- **Barras**: Valor movimentado por beneficiário

#### 🔗 Análise Cruzada
- **Heatmap**: Categoria vs Beneficiário (mostra padrões cruzados)
- **Heatmap**: Controlabilidade vs Recorrência (quantos de cada combinação)

### 📋 Tabela de Transações

Visualize todas as transações filtradas em uma tabela interativa:

- **Selecione colunas**: Escolha quais informações mostrar
- **Ordenação**: Clique nos headers para ordenar
- **Scroll**: A tabela é rolável tanto horizontal quanto vertical

**Colunas disponíveis**:
- Data, Descrição, Valor, Tipo
- Categoria, Confiança
- Recorrência, Frequência Estimada
- Controlabilidade, Confiança Controlabilidade
- Beneficiário, Confiança Beneficiário

### 📥 Baixar Dados

Clique em "Baixar dados filtrados (CSV)" para exportar os dados filtrados com timestamp.

### 📈 Resumo Estatístico (Bottom)

Quadro de resumo mostrando:
- Quantidade de transações por categoria
- Quantidade de transações por recorrência
- Quantidade de transações por controlabilidade
- Quantidade de transações por beneficiário
- Valores movimentados em cada categoria

## Casos de Uso

### 📊 Analisar despesas controláveis

1. Filtro: **Controlabilidade = Totalmente**
2. Filtro: **Tipo = Débito** (saídas)
3. Ordene por valor maior para identificar as despesas maiores

### 👨‍👩‍👧‍👦 Ver gastos com família

1. Filtro: **Beneficiário = Família**
2. Visualize o gráfico de recorrência para entender se são pontuais ou periódicos
3. Use o heatmap Categoria vs Beneficiário para ver que tipos de gasto

### 🔄 Entender padrões de recorrência

1. Não filtre nada (veja tudo)
2. Foque no gráfico de Recorrência
3. Identifique se há mais gastos únicos ou periódicos

### 💹 Comparar períodos

1. Altere a data de início/fim
2. Os gráficos atualizam em tempo real
3. Compare com semana/mês anterior

## Dicas de Performance

- Streamlit carrega os dados em cache, então primeira execução é mais lenta
- Se atualizou os dados, reinicie com `streamlit run app_dashboard.py`
- Os filtros atualizam em ~0.5s - é normal haver pequeno delay

## Troubleshooting

### ❌ "Arquivo não encontrado: transacoes_beneficiario.csv"

Execute antes o pipeline completo:
```bash
PYTHONPATH=. python3 test_beneficiary.py
```

### ❌ "ModuleNotFoundError: streamlit"

Instale as dependências:
```bash
pip install streamlit plotly
```

### ❌ Dashboard não abre no navegador

Acesse manualmente: `http://localhost:8501`

### ❌ Gráficos vazios/sem dados

Verifique os filtros - talvez nenhuma transação atenda todos os critérios selecionados.

## Desenvolvimento Futuro

Possíveis melhorias:
- 📅 Gráfico de série temporal (gastos por dia/semana/mês)
- 📊 Previsões de gastos baseadas em recorrência
- 🎓 Machine Learning para sugerir otimizações
- 📱 Responsivo para mobile
- 🔔 Alertas quando saem do padrão
- 💾 Salvar filtros favoritos
- 📧 Relatórios por email

---

**Versão**: 1.0 (Janeiro 2026)
**Criado por**: ControlTower Multi-Agent Finance Pipeline
