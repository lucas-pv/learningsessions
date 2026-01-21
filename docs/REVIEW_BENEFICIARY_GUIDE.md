# 👥 App de Review de Beneficiário

## O que é?

Um app interativo **Streamlit** que permite revisar e corrigir a classificação de beneficiário de forma inteligente:

1. **Registro a registro** - Vê uma transação por vez
2. **Filtros inteligentes** - Vê primeiro os de baixa confiança
3. **Progresso visual** - Barra de progresso na sidebar
4. **Justificativa** - Adiciona razão para cada correção
5. **Auditoria completa** - Histórico de todas as mudanças
6. **Exportação** - Gera novo CSV com correções aplicadas

---

## Como iniciar?

### Opção 1 (Recomendado):
```bash
./app_review_beneficiary.sh
```

### Opção 2 (Manual):
```bash
/Users/lucaspereira/multi_agent_finance/.venv/bin/python -m streamlit run app_review_beneficiary.py
```

Abre automaticamente em: **http://localhost:8501**

---

## 🎯 Como funciona?

### Layout

```
┌─────────────────────────────────────────────────────────────┐
│ 👥 REVIEW DE BENEFICIÁRIO                                  │
├──────────────────┬──────────────────────────────────────────┤
│ SIDEBAR:         │ MAIN:                                    │
│ • Filtros        │ • Seletor de transação                  │
│ • Progresso      │ • Card com dados da transação           │
│ • KPIs           │ • Classificação atual + confiança      │
│                  │ • Radio buttons B1/B2/B3/B4            │
│                  │ • Slider de confiança                  │
│                  │ • Campo de justificativa               │
│                  │ • Botões: Salvar | Pular | Reverter   │
└──────────────────┴──────────────────────────────────────────┘
```

### Fluxo de Uso

1. **Abra o app**
   - Vê 4 KPIs: Total, Revisados, Pendentes, Progresso%

2. **Selecione filtro** (opcional)
   - Todos
   - Baixa confiança (<0.80) - RECOMENDADO para começar
   - Não revisado
   - Revisado

3. **Selecione uma transação** na lista
   - Dropdown mostra: data | descrição
   - Mostra todas as dimensões: Categoria, Recorrência, Controlabilidade

4. **Veja a classificação atual**
   - Badge de status: ✅ ALTO | ⚠️ MÉDIO | 🔴 BAIXO
   - Confiança percentual
   - Razão da classificação

5. **Escolha/confirme a classificação**
   - Radio button com 4 opções:
     - B1: 👤 Você (pessoal)
     - B2: 👶 Crianças (dependentes)
     - B3: 👨‍👩‍👧 Família (parentes)
     - B4: 🏢 Terceiros (externos)

6. **Defina confiança**
   - Slider de 0-100%
   - Você está dizendo: "Tenho X% de certeza nesta classificação"

7. **Adicione justificativa** (opcional mas recomendado)
   - Campo de texto
   - Exemplo: "PIX para Thais sempre é pensão"

8. **Salve ou pule**
   - ✅ **Salvar e Próxima**: Registra mudança (se houver) e vai para próxima
   - ⏭️ **Pular**: Deixa para revisar depois
   - ↩️ **Reverter**: Desfaz mudanças (se já foi salvo)

9. **Após revisar tudo**
   - Botão "💾 Aplicar Correções ao CSV"
   - Gera: `transacoes_beneficiario_revisado.csv`
   - Mostra resumo de mudanças

---

## 💡 Estratégia de Review Recomendada

### Fase 1: Review da Baixa Confiança (15-20 min)
```
1. Filtro: "Baixa confiança (<0.80)"
2. Revise os ~22 registros com menor confiança
3. Sua correção aumentará a qualidade geral
4. Salve todas as correções
```

### Fase 2: Review Sistemático (30-40 min)
```
1. Filtro: "Não revisado"
2. Revise todos os 83 registros em ordem
3. Confirme ou corrija cada um
4. Progresso visual mantém você motivado
```

### Fase 3: Validação Final (5-10 min)
```
1. Filtro: "Revisado"
2. Veja todas as mudanças feitas
3. Tabela mostra histórico completo
4. Clique "💾 Aplicar Correções ao CSV"
```

---

## 📊 Exemplo de Fluxo Real

```
TRANSAÇÃO #1:
  Data: 11/01/2026
  Descrição: PIX LUCAS P
  Valor: R$ 5.000,00
  Categoria: Receitas
  
  Classificação Atual: B1 (Você)
  Confiança: 95%
  Razão: "Recebimento de você mesmo - valor positivo"
  
  AÇÃO: ✅ Confirmar B1
  JUSTIFICATIVA: (vazio - já tem alta confiança)
  RESULTADO: Salvo! B1 - Confiança 95%

TRANSAÇÃO #2:
  Data: 12/01/2026
  Descrição: PIX RENATO
  Valor: -R$ 250,00
  Categoria: Diversos
  
  Classificação Atual: B3 (Família)
  Confiança: 65% 🔴 BAIXA
  Razão: "Heurística: nome comum, pode ser conhecido"
  
  AÇÃO: ? Você revisa...
  OPÇÕES:
    - B3 (confirma - é amigo da família)
    - B4 (muda - é fornecedor/profissional)
  JUSTIFICATIVA: "Renato é primo da Thais"
  RESULTADO: Salvo! B3 - Confiança 90%
```

---

## 📁 Arquivos Gerados

### Durante o Review
- **data/outputs/beneficiary_corrections.jsonl**
  - Arquivo de auditoria
  - Uma linha por correção (JSON)
  - Inclui: ID, timestamp, antes/depois, confiança, razão

### Ao Exportar
- **data/outputs/transacoes_beneficiario_revisado.csv**
  - Novo CSV com todas as correções aplicadas
  - Mesmas 24 colunas
  - Pronto para próximas análises

### Relatório
- **beneficiary_corrections_TIMESTAMP.csv**
  - Downloadável do app
  - Resume todas as mudanças feitas

---

## 🎯 Categorias de Beneficiário

### B1: 👤 Você (Pessoal)
**Quando usar:**
- ✅ Você recebendo dinheiro (PIX para você, salário, etc.)
- ✅ Suas despesas pessoais (sua comida, seu carro, sua terapia)
- ✅ Valores positivos (recebimento geral)
- ✅ Contas em seu nome (cartão de crédito seu, etc.)

**Exemplos:**
- PIX LUCAS P (você) → B1
- PERS INFINIT (seu cartão) → B1
- INSTITUTO D (sua terapia) → B1

### B2: 👶 Crianças (Dependentes)
**Quando usar:**
- ✅ Dinheiro que vai DIRETAMENTE para filhas/dependentes
- ✅ Gastos específicos das crianças (escola, roupas delas, etc.)
- ⚠️ NÃO: Pensão (isso é B3)

**Exemplos:**
- Escola das filhas (se cobrado separado)
- Roupa das crianças
- Brinquedos específicos

**⚠️ Nota:** Neste período = 0 (nenhuma transação direta para filhas)

### B3: 👨‍👩‍👧 Família (Parentes)
**Quando usar:**
- ✅ Dinheiro para outros membros da família
- ✅ Pensão para dependentes (Thais, mãe, irmãs, etc.)
- ✅ Ajuda a familiares
- ✅ Transferências entre parentes

**Exemplos:**
- PIX THAIS A (pensão para mãe) → B3
- Transferência para mãe
- Ajuda a irmã
- RENATO (parente/amigo família)

### B4: 🏢 Terceiros (Externos)
**Quando usar:**
- ✅ Fornecedores e prestadores de serviço
- ✅ Empresas/comércios
- ✅ Profissionais liberais
- ✅ Serviços (limpeza, auto, etc.)

**Exemplos:**
- ANA CRI (limpeza) → B4
- JUCAR A (auto service) → B4
- GRAN COFFEE (comércio) → B4

---

## 💾 Dicas Importantes

### Ao revisar:
- 💡 Leia a descrição (memo) com cuidado
- 💡 Considere o valor (positivo = receita, negativo = gasto)
- 💡 Contexto importa! (PIX THAIS = sempre pensão)
- 💡 Justifique as mudanças (ajuda você e auditar depois)

### Confiança:
- 🟢 95-100%: Certeza absoluta
- 🟡 80-90%: Bem confiante
- 🟠 65-80%: Razoavelmente confiante
- 🔴 <65%: Pouco confiante (marque assim mesmo, mas justifique)

### Auditoria:
- ✅ Todas as mudanças ficam registradas
- ✅ Timestamp automático
- ✅ Razão salva para cada uma
- ✅ Pode reverter se mudar de ideia

---

## 🚀 Próximos Passos

1. **Execute agora**: `./app_review_beneficiary.sh`
2. **Filtre por**: Baixa confiança (<0.80)
3. **Revise os ~22**: Transações de menor confiança
4. **Depois revise tudo**: Os 83 registros
5. **Exporte**: "💾 Aplicar Correções ao CSV"
6. **Use o novo CSV**: Agora tem beneficiários 100% validados por você!

---

**Estimado:** 45-60 minutos para revisar todos os 83 registros
**Impacto:** Aumenta confiança média de 0.84 para 0.95+ 🎯
