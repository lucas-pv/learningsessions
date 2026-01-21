# Integração Playbook ControlTower

## 📋 Estrutura do Playbook

O Playbook ControlTower define uma **taxonomia de 5 dimensões** para categorizar transações financeiras:

### Dimensão 1: **CATEGORIA (C)** - 6 categorias principais
- **C1 - Renda**: Entradas de recursos financeiros
- **C2 - Essencial**: Custos necessários para manter a vida operacional
- **C3 - Discricionário**: Custos de estilo de vida e escolha
- **C4 - Financeiro**: Custos financeiros e obrigações
- **C5 - Investimento**: Alocação de capital visando retorno futuro
- **C9 - Não classificado**: Zona temporária de exceção

### Dimensão 2: **SUBCATEGORIA (C.x)** - Refinamento por tipo
Exemplos:
- **C1.1** - Salário (remuneração recorrente)
- **C1.2** - Aluguel (receita de locação)
- **C1.3** - Outras rendas (PIX recebido, reembolso, venda)
- **C2.1** - Moradia (aluguel, financiamento, condomínio, IPTU)
- **C2.2** - Telecom (internet, telefone, celular)
- **C2.3** - Energia (fornecimento elétrico)
- **C3.x** - Alimentação, Transporte, Educação, Lazer, Saúde, etc.
- **C4.x** - Taxas Bancárias, Juros, Seguros, etc.
- **C5.x** - Ações, Fundos, Criptomoedas, Previdência, etc.

### Dimensão 3: **RECORRÊNCIA (R)** - Padrão de repetição
- **R1 - Fixa recorrente**: Ocorre regularmente com valor constante
- **R2 - Variável recorrente**: Ocorre regularmente com valor variável
- **R3 - Pontual**: Evento isolado ou esporádico

### Dimensão 4: **CONTROLABILIDADE (G)** - Grau de controle
- **G1 - Não controlável**: Não pode ser eliminado/reduzido no curto prazo
- **G2 - Parcialmente controlável**: Pode ser ajustado com esforço/trade-offs
- **G3 - Totalmente controlável**: Pode ser reduzido/eliminado rapidamente

### Dimensão 5: **BENEFICIÁRIO (B)** - Quem se beneficia
- **B1 - Pessoal**: Atende diretamente ao indivíduo
- **B2 - Filhos**: Atende prioritariamente aos filhos/dependentes
- **B3 - Família**: Atende ao núcleo familiar como um todo
- **B4 - Terceiros**: Atende a terceiros sem benefício direto

---

## 🔄 Mapeamento: Pipeline Atual → ControlTower

### Status Atual (9 Categorias Simples):
```
Transferências → C1.3 (Outras rendas) ou C3.x (Discricionário)
Pagamentos → C4.x (Financeiro)
Contas Fixas → C2.2-C2.3 (Essencial: Telecom/Energia)
Lazer → C3.5 (Discricionário)
Taxas Bancárias → C4.1 (Financeiro)
Seguros → C4.4 (Financeiro)
Cartão de Crédito → C4.x (Financeiro)
Receitas → C1.x (Renda)
Impostos → C4.x (Financeiro)
```

### Mapeamento Detalhado Proposto:

| Transação Atual | ControlTower | R | G | B |
|-----------------|--------------|---|---|---|
| PIX LUCAS P | C1.3 | R3 | G3 | B1 |
| VIVO FIXO | C2.2 | R1 | G2 | B1 |
| SPOTIFY | C3.5 | R1 | G3 | B1 |
| PRUDENTIAL (Seguro) | C4.4 | R1 | G2 | B3 |
| PAG TIT | C4.x | R1/R2 | G2 | B1 |
| PERS INFINIT (Fatura CC) | C4.x | R1 | G2 | B1 |
| IOF/Juros Limite | C4.1 | R1/R2 | G1 | B1 |
| DEP ATM | C1.3 | R3 | G3 | B1 |
| Multa Veículo | C4.6 | R3 | G2 | B1 |
| Boleto Consórcio | C5.x | R1 | G2 | B1 |

---

## 🛠️ Implementação Recomendada

### Opção 1: **Expand Rules (Recomendado)**
Adicionar 4 colunas novas ao `rules.yaml`:
- `recorrencia`: R1, R2, R3
- `controlabilidade`: G1, G2, G3
- `beneficiario`: B1, B2, B3, B4
- `subcategoria`: C1.1, C1.2, C1.3, etc.

### Opção 2: **Nova Camada de Agentes**
Criar agentes adicionais (Agent 5, 6, 7) para enriquecer:
- Agent 5: Recorrência (R)
- Agent 6: Controlabilidade (G)
- Agent 7: Beneficiário (B)

### Opção 3: **Unified Schema**
Combinar todas as dimensões em um único `transaction_classification`:
```python
{
    "categoria_simples": "Transferências",
    "categoria_controlltower": "C1.3",
    "recorrencia": "R3",
    "controlabilidade": "G3",
    "beneficiario": "B1"
}
```

---

## 💾 Próximos Passos

1. **Estender `rules.yaml`** com 4 novas dimensões
2. **Criar Agent 5** (Recorrência) usando `posted_at` para detectar padrões
3. **Criar Agent 6** (Controlabilidade) usando heurísticas simples
4. **Criar Agent 7** (Beneficiário) baseado em memos/categorias
5. **Atualizar Database** para armazenar todas as 5 dimensões
6. **Exportar CSV** com todas as dimensões para análise completa

---

## 📊 Exemplo de Transação Enriquecida

**Antes (Atual):**
```
FITID: 20251128005
Memo: PIX TRANSF LUCAS P28 11
Categoria: Transferências
Confiança: 0.80
```

**Depois (ControlTower Completo):**
```
FITID: 20251128005
Memo: PIX TRANSF LUCAS P28 11
Categoria Simples: Transferências
Categoria ControlTower: C1.3 (Outras Rendas)
Recorrência: R3 (Pontual)
Controlabilidade: G3 (Totalmente Controlável)
Beneficiário: B1 (Pessoal)
Confiança: 0.85
```

---

Quer que eu implemente a integração completa do Playbook ControlTower? 🚀
