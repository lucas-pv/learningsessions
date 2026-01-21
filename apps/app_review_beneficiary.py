"""
App interativo para revisar e corrigir classificação de beneficiário
Mostra cada transação e permite confirmar ou corrigir a classificação
"""

import streamlit as st
import pandas as pd
import json
from datetime import datetime
import os

# Configuração da página
st.set_page_config(
    page_title="Review Beneficiário",
    page_icon="👥",
    layout="wide"
)

# CSS customizado
st.markdown("""
    <style>
    .status-ok { color: #2ca02c; font-weight: bold; }
    .status-review { color: #ff7f0e; font-weight: bold; }
    .status-low { color: #d62728; font-weight: bold; }
    .transaction-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 8px;
        margin: 15px 0;
        border-left: 5px solid #1f77b4;
    }
    .benef-box {
        padding: 10px;
        border-radius: 5px;
        margin: 5px 0;
        cursor: pointer;
        text-align: center;
    }
    .benef-b1 { background-color: #e3f2fd; border: 2px solid #1f77b4; }
    .benef-b2 { background-color: #fff3e0; border: 2px solid #ff7f0e; }
    .benef-b3 { background-color: #e8f5e9; border: 2px solid #2ca02c; }
    .benef-b4 { background-color: #fce4ec; border: 2px solid #d62728; }
    .benef-selected { border: 3px solid #000; font-weight: bold; }
    </style>
""", unsafe_allow_html=True)

# ============================================================================
# FUNÇÕES AUXILIARES
# ============================================================================

@st.cache_data
def load_data():
    """Carrega dados do CSV"""
    df = pd.read_csv('data/outputs/transacoes_beneficiario.csv')
    df['posted_at'] = pd.to_datetime(df['posted_at'])
    return df.sort_values('posted_at')

def load_corrections():
    """Carrega correções já feitas"""
    corrections_file = 'data/outputs/beneficiary_corrections.jsonl'
    corrections = {}
    
    if os.path.exists(corrections_file):
        with open(corrections_file, 'r') as f:
            for line in f:
                if line.strip():
                    data = json.loads(line)
                    corrections[int(data['id'])] = data
    
    return corrections

def save_correction(tx_id, old_benef, new_benef, confidence, reason):
    """Salva uma correção no arquivo de auditoria"""
    corrections_file = 'data/outputs/beneficiary_corrections.jsonl'
    
    correction = {
        'id': int(tx_id),  # Converter para int nativo
        'timestamp': datetime.now().isoformat(),
        'old_beneficiario': str(old_benef),
        'new_beneficiario': str(new_benef),
        'confidence': float(confidence),  # Converter para float nativo
        'reason': str(reason)
    }
    
    with open(corrections_file, 'a') as f:
        f.write(json.dumps(correction) + '\n')
    
    return correction

def get_status_badge(conf):
    """Retorna badge de status baseado na confiança"""
    if conf >= 0.90:
        return "✅ ALTO", "status-ok"
    elif conf >= 0.80:
        return "⚠️  MÉDIO", "status-review"
    else:
        return "🔴 BAIXO", "status-low"

def get_benef_description(code):
    """Retorna descrição do beneficiário"""
    descriptions = {
        'B1': '👤 Você (pessoal)',
        'B2': '👶 Crianças (dependentes)',
        'B3': '👨‍👩‍👧 Família (parentes)',
        'B4': '🏢 Terceiros (externos)'
    }
    return descriptions.get(code, code)

# ============================================================================
# SIDEBAR
# ============================================================================

st.sidebar.markdown("## 🎯 CONTROLES")

# Load data e correções
df = load_data()
corrections = load_corrections()

# Criar coluna de status revisão
df['revisado'] = df['id'].apply(lambda x: int(x) in corrections)
df['benef_atual'] = df.apply(
    lambda row: corrections[int(row['id'])]['new_beneficiario'] if int(row['id']) in corrections else row['beneficiario'],
    axis=1
)

# FILTRO 1: Status de Revisão
st.sidebar.markdown("### 📋 Status de Revisão")
status_filter = st.sidebar.radio(
    "Mostrar:",
    ["Todos", "Revisado", "Não revisado"],
    key="status_filter",
    label_visibility="collapsed"
)

# FILTRO 2: Nível de Confiança
st.sidebar.markdown("### 🎯 Nível de Confiança")
confidence_filter = st.sidebar.radio(
    "Confiança:",
    ["Todos", "Baixa (<0.80)", "Média (0.80-0.90)", "Alta (>0.90)"],
    key="confidence_filter",
    label_visibility="collapsed"
)

# Aplicar ambos os filtros
df_filtered = df.copy()

# Aplicar filtro de status
if status_filter == "Revisado":
    df_filtered = df_filtered[df_filtered['revisado']].copy()
elif status_filter == "Não revisado":
    df_filtered = df_filtered[~df_filtered['revisado']].copy()

# Aplicar filtro de confiança
if confidence_filter == "Baixa (<0.80)":
    df_filtered = df_filtered[df_filtered['beneficiario_conf'] < 0.80].copy()
elif confidence_filter == "Média (0.80-0.90)":
    df_filtered = df_filtered[(df_filtered['beneficiario_conf'] >= 0.80) & (df_filtered['beneficiario_conf'] < 0.90)].copy()
elif confidence_filter == "Alta (>0.90)":
    df_filtered = df_filtered[df_filtered['beneficiario_conf'] >= 0.90].copy()

st.sidebar.markdown(f"**Encontrados: {len(df_filtered)} registros**")

# Progresso
revisados = len(df[df['revisado']])
total = len(df)
st.sidebar.markdown(f"### 📊 Progresso")
st.sidebar.progress(revisados / total, text=f"{revisados}/{total}")

st.sidebar.markdown(f"✅ **Revisados:** {revisados}")
st.sidebar.markdown(f"⏳ **Pendentes:** {total - revisados}")

# ============================================================================
# HEADER
# ============================================================================

st.markdown("# 👥 Review de Beneficiário")
st.markdown(f"Revise e confirme a classificação de beneficiário para cada transação")

# KPIs
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📝 Total", len(df))
with col2:
    st.metric("✅ Revisados", revisados)
with col3:
    st.metric("⏳ Pendentes", total - revisados)
with col4:
    pct = (revisados / total * 100) if total > 0 else 0
    st.metric("📊 Progresso", f"{pct:.1f}%")

st.markdown("---")

# ============================================================================
# REVIEW INTERATIVO
# ============================================================================

st.markdown("## 🔍 Revise Registro a Registro")

# Seletor de transação
selected_idx = st.selectbox(
    "Selecione uma transação para revisar:",
    range(len(df_filtered)),
    format_func=lambda i: f"{i+1}/{len(df_filtered)} • {df_filtered.iloc[i]['posted_at'].strftime('%d/%m')} • {df_filtered.iloc[i]['memo'][:40]}..."
)

if selected_idx is not None:
    row = df_filtered.iloc[selected_idx]
    tx_id = int(row['id'])  # Converter para int
    
    # Card de transação
    st.markdown(f"""
    <div class="transaction-card">
        <h3>📌 Transação #{tx_id}</h3>
        <b>Data:</b> {row['posted_at'].strftime('%d/%m/%Y %H:%M')}<br>
        <b>Descrição:</b> {row['memo']}<br>
        <b>Valor:</b> R$ {row['amount']:,.2f}<br>
        <b>Categoria:</b> {row['categoria']}<br>
        <b>Recorrência:</b> {row['recorrencia']} ({row['frequencia_estimada']})<br>
        <b>Controlabilidade:</b> {row['controllability']}
    </div>
    """, unsafe_allow_html=True)
    
    # Mostrar classificação atual
    st.markdown("### 🤖 Classificação Atual")
    
    col1, col2 = st.columns(2)
    
    with col1:
        status_text, status_class = get_status_badge(row['beneficiario_conf'])
        st.markdown(f"<span class='{status_class}'>{status_text}</span>", unsafe_allow_html=True)
        st.markdown(f"**Confiança:** {row['beneficiario_conf']:.0%}")
    
    with col2:
        status_revisado = "✅ REVISADO" if row['revisado'] else "⏳ NÃO REVISADO"
        st.markdown(f"**Status:** {status_revisado}")
        if row['revisado']:
            correction = corrections[tx_id]
            st.markdown(f"*Corrigido em: {pd.to_datetime(correction['timestamp']).strftime('%d/%m %H:%M')}*")
    
    # Mostrar razão atual
    st.markdown("**Razão da classificação atual:**")
    st.info(row['beneficiario_razao'])
    
    # ============================================================================
    # INTERFACE DE REVISÃO
    # ============================================================================
    
    st.markdown("### ✅ Confirmar ou Corrigir")
    
    # Selecionar beneficiário
    benef_options = {
        'B1': '👤 Você (pessoal) - Você recebendo ou suas despesas pessoais',
        'B2': '👶 Crianças (dependentes) - Diretamente para filhas/dependentes',
        'B3': '👨‍👩‍👧 Família (parentes) - Outros membros da família',
        'B4': '🏢 Terceiros (externos) - Fornecedores, serviços, empresas'
    }
    
    col1, col2 = st.columns(2)
    
    with col1:
        st.markdown("**Escolha a classificação correta:**")
    
    # Radio buttons para cada beneficiário
    selected_benef = st.radio(
        "Beneficiário:",
        ['B1', 'B2', 'B3', 'B4'],
        format_func=lambda x: benef_options[x],
        index=['B1', 'B2', 'B3', 'B4'].index(row['beneficiario']),
        key=f"benef_{tx_id}"
    )
    
    # Confiança que você tem nesta classificação
    st.markdown("**Qual seu nível de confiança nesta classificação?**")
    confidence = st.slider(
        "Confiança:",
        0.0, 1.0, 0.95,
        step=0.05,
        format="%.0f%%",
        key=f"conf_{tx_id}"
    )
    
    # Comentário/Justificativa
    reason = st.text_area(
        "Por que você escolheu esta classificação? (opcional)",
        value=corrections[tx_id]['reason'] if tx_id in corrections else "",
        key=f"reason_{tx_id}",
        height=80
    )
    
    # Botões de ação
    col1, col2, col3 = st.columns(3)
    
    with col1:
        if st.button("✅ Salvar e Próxima", key=f"save_{tx_id}"):
            # Salvar correção
            old_benef = row['beneficiario']
            
            if selected_benef != old_benef or confidence != row['beneficiario_conf']:
                save_correction(
                    tx_id,
                    old_benef,
                    selected_benef,
                    confidence,
                    reason
                )
                st.success(f"✅ Salvo! {get_benef_description(selected_benef)} - Confiança: {confidence:.0%}")
                st.rerun()
            else:
                st.info("Sem mudanças detectadas. Movendo para próxima...")
                st.rerun()
    
    with col2:
        if st.button("⏭️ Pular", key=f"skip_{tx_id}"):
            st.info("Pulando para próxima transação...")
            st.rerun()
    
    with col3:
        if tx_id in corrections:
            if st.button("↩️ Reverter Alterações", key=f"revert_{tx_id}"):
                # Remover da auditoria (seria necessário reimplementar o carregamento)
                st.warning("Função de reversão será implementada. Por enquanto, edite manualmente.")

# ============================================================================
# EXPORTAR CORREÇÕES
# ============================================================================

st.markdown("---")
st.markdown("## 📥 Exportar Dados Corrigidos")

if st.button("💾 Aplicar Correções ao CSV"):
    with st.spinner("Aplicando correções..."):
        # Carregar dados originais
        df_export = load_data()
        
        # Aplicar correções
        for tx_id, correction in corrections.items():
            df_export.loc[df_export['id'] == tx_id, 'beneficiario'] = correction['new_beneficiario']
            df_export.loc[df_export['id'] == tx_id, 'beneficiario_conf'] = correction['confidence']
            df_export.loc[df_export['id'] == tx_id, 'beneficiario_razao'] = correction['reason']
        
        # Salvar novo CSV
        output_file = 'data/outputs/transacoes_beneficiario_revisado.csv'
        df_export.to_csv(output_file, index=False)
        
        st.success(f"✅ Salvo em: {output_file}")
        
        # Mostrar resumo de mudanças
        st.markdown("### 📊 Resumo de Mudanças")
        
        # Contar mudanças por beneficiário
        changes = []
        for tx_id, corr in corrections.items():
            if corr['old_beneficiario'] != corr['new_beneficiario']:
                changes.append({
                    'De': corr['old_beneficiario'],
                    'Para': corr['new_beneficiario'],
                    'Nova Confiança': f"{corr['confidence']:.0%}"
                })
        
        if changes:
            changes_df = pd.DataFrame(changes)
            st.table(changes_df)
        else:
            st.info("Nenhuma mudança realizada (apenas confirmações)")

# ============================================================================
# TABELA DE CORREÇÕES
# ============================================================================

if corrections:
    st.markdown("---")
    st.markdown("## 📋 Histórico de Correções")
    
    corrections_data = []
    for tx_id, corr in corrections.items():
        corrections_data.append({
            'ID': tx_id,
            'De': corr['old_beneficiario'],
            'Para': corr['new_beneficiario'],
            'Confiança': f"{corr['confidence']:.0%}",
            'Quando': pd.to_datetime(corr['timestamp']).strftime('%d/%m %H:%M'),
            'Razão': corr['reason'][:50] + "..." if len(corr['reason']) > 50 else corr['reason']
        })
    
    corrections_df = pd.DataFrame(corrections_data)
    st.dataframe(corrections_df, use_container_width=True)
    
    # Download
    csv = corrections_df.to_csv(index=False)
    st.download_button(
        label="📥 Baixar histórico de correções",
        data=csv,
        file_name=f"beneficiary_corrections_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
        mime="text/csv"
    )

st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #888; font-size: 12px;">
Review de Beneficiário | ControlTower Multi-Agent Finance
</div>
""", unsafe_allow_html=True)
