"""
Dashboard interativo para visualizar as 4 dimensões de classificação:
1. Categoria (C1-C5, C9)
2. Recorrência (R1-R3)
3. Controlabilidade (G1-G3)
4. Beneficiário (B1-B4)
"""

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
from datetime import datetime
import os

# Configuração da página
st.set_page_config(
    page_title="ControlTower Dashboard",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded"
)

# CSS customizado
st.markdown("""
    <style>
    .main { padding: 0rem 1rem; }
    .metric-card {
        background-color: #f0f2f6;
        padding: 20px;
        border-radius: 8px;
        margin: 10px 0;
    }
    .title-dimension {
        color: #1f77b4;
        font-size: 24px;
        font-weight: bold;
        margin-top: 30px;
        margin-bottom: 15px;
    }
    </style>
""", unsafe_allow_html=True)

# Carrega dados
@st.cache_data
def load_data():
    df = pd.read_csv('data/outputs/transacoes_beneficiario.csv')
    df['posted_at'] = pd.to_datetime(df['posted_at'])
    return df

try:
    df = load_data()
except FileNotFoundError:
    st.error("❌ Arquivo não encontrado: data/outputs/transacoes_beneficiario.csv")
    st.info("Certifique-se de ter executado o pipeline de classificação completo.")
    st.stop()

# ============================================================================
# SIDEBAR - FILTROS
# ============================================================================

st.sidebar.markdown("## 🎯 FILTROS")

# Filtro por período
col1, col2 = st.sidebar.columns(2)
with col1:
    data_inicio = st.date_input("Data início", df['posted_at'].min())
with col2:
    data_fim = st.date_input("Data fim", df['posted_at'].max())

# Filtro por Categoria
categorias = sorted(df['categoria'].unique())
cat_selecionadas = st.sidebar.multiselect(
    "Categoria (Dimensão 1)",
    categorias,
    default=categorias
)

# Filtro por Recorrência
recorrencias = sorted(df['recorrencia'].dropna().unique())
rec_selecionadas = st.sidebar.multiselect(
    "Recorrência (Dimensão 2)",
    recorrencias,
    default=recorrencias
)

# Filtro por Controlabilidade
controlabilidades = sorted(df['controllability'].dropna().unique())
ctrl_selecionadas = st.sidebar.multiselect(
    "Controlabilidade (Dimensão 3)",
    controlabilidades,
    default=controlabilidades
)

# Filtro por Beneficiário
beneficiarios = sorted(df['beneficiario'].unique())
benef_selecionados = st.sidebar.multiselect(
    "Beneficiário (Dimensão 4)",
    beneficiarios,
    default=beneficiarios
)

# Filtro por tipo de transação
tipos = sorted(df['type'].unique())
tipos_selecionados = st.sidebar.multiselect(
    "Tipo de transação",
    tipos,
    default=tipos
)

# Aplicar filtros
df_filtrado = df[
    (df['posted_at'].dt.date >= data_inicio) &
    (df['posted_at'].dt.date <= data_fim) &
    (df['categoria'].isin(cat_selecionadas)) &
    (df['recorrencia'].isin(rec_selecionadas)) &
    (df['controllability'].isin(ctrl_selecionadas)) &
    (df['beneficiario'].isin(benef_selecionados)) &
    (df['type'].isin(tipos_selecionados))
]

# ============================================================================
# HEADER
# ============================================================================

st.markdown("# 📊 ControlTower Dashboard - 4 Dimensões")
st.markdown(f"*Atualizado em {datetime.now().strftime('%d/%m/%Y %H:%M')}*")

# KPIs principais
col1, col2, col3, col4 = st.columns(4)
with col1:
    st.metric("📝 Transações", len(df_filtrado), f"de {len(df)}")
with col2:
    total = df_filtrado['amount'].sum()
    st.metric("💰 Total", f"R$ {total:,.2f}", delta="Entrada/Saída")
with col3:
    conf_media = df_filtrado[['confianca', 'beneficiario_conf', 'controllability_conf', 'recorrencia_conf']].mean().mean()
    st.metric("🎯 Confiança", f"{conf_media:.1%}", "Média dimensões")
with col4:
    entrada = df_filtrado[df_filtrado['amount'] > 0]['amount'].sum()
    saida = df_filtrado[df_filtrado['amount'] < 0]['amount'].sum()
    st.metric("📊 Entrada", f"R$ {entrada:,.2f}", f"Saída: R$ {saida:,.2f}")

# ============================================================================
# DIMENSÃO 1: CATEGORIA
# ============================================================================

st.markdown('<div class="title-dimension">📂 Dimensão 1: Categoria</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    # Distribuição por categoria (quantidade)
    cat_counts = df_filtrado['categoria'].value_counts().sort_values(ascending=True)
    fig_cat = go.Figure(data=[
        go.Bar(
            y=cat_counts.index,
            x=cat_counts.values,
            orientation='h',
            marker=dict(color='#1f77b4')
        )
    ])
    fig_cat.update_layout(
        title="Transações por Categoria",
        xaxis_title="Quantidade",
        yaxis_title="Categoria",
        height=300,
        margin=dict(l=100)
    )
    st.plotly_chart(fig_cat, use_container_width=True)

with col2:
    # Valor por categoria
    cat_values = df_filtrado.groupby('categoria')['amount'].sum().sort_values(ascending=True)
    fig_cat_val = go.Figure(data=[
        go.Bar(
            y=cat_values.index,
            x=cat_values.values,
            orientation='h',
            marker=dict(color=['#d62728' if x < 0 else '#2ca02c' for x in cat_values.values])
        )
    ])
    fig_cat_val.update_layout(
        title="Valor Movimentado por Categoria",
        xaxis_title="Valor (R$)",
        yaxis_title="Categoria",
        height=300,
        margin=dict(l=100)
    )
    st.plotly_chart(fig_cat_val, use_container_width=True)

# ============================================================================
# DIMENSÃO 2: RECORRÊNCIA
# ============================================================================

st.markdown('<div class="title-dimension">🔄 Dimensão 2: Recorrência</div>', unsafe_allow_html=True)

col1, col2, col3 = st.columns(3)

with col1:
    # Distribuição por recorrência
    rec_counts = df_filtrado['recorrencia'].value_counts()
    rec_names = {
        'R1': 'Único',
        'R2': 'Períodico',
        'R3': 'Variável'
    }
    rec_labels = [rec_names.get(x, x) for x in rec_counts.index]
    
    fig_rec = go.Figure(data=[go.Pie(
        labels=rec_labels,
        values=rec_counts.values,
        marker=dict(colors=['#ff7f0e', '#2ca02c', '#d62728'])
    )])
    fig_rec.update_layout(title="Distribuição por Tipo", height=300)
    st.plotly_chart(fig_rec, use_container_width=True)

with col2:
    # Frequência estimada
    freq_counts = df_filtrado['frequencia_estimada'].value_counts()
    fig_freq = go.Figure(data=[go.Bar(
        x=freq_counts.index,
        y=freq_counts.values,
        marker=dict(color='#9467bd')
    )])
    fig_freq.update_layout(
        title="Frequência Estimada",
        xaxis_title="Frequência",
        yaxis_title="Quantidade",
        height=300
    )
    st.plotly_chart(fig_freq, use_container_width=True)

with col3:
    # Confiança por recorrência
    conf_rec = df_filtrado.groupby('recorrencia')['recorrencia_conf'].agg(['mean', 'count'])
    conf_rec.index = [rec_names.get(x, x) for x in conf_rec.index]
    
    fig_conf = go.Figure(data=[go.Bar(
        x=conf_rec.index,
        y=conf_rec['mean'],
        marker=dict(color='#17becf'),
        text=[f"{x:.2%}" for x in conf_rec['mean']],
        textposition='auto'
    )])
    fig_conf.update_layout(
        title="Confiança Média",
        xaxis_title="Recorrência",
        yaxis_title="Confiança",
        height=300,
        yaxis=dict(range=[0, 1])
    )
    st.plotly_chart(fig_conf, use_container_width=True)

# ============================================================================
# DIMENSÃO 3: CONTROLABILIDADE
# ============================================================================

st.markdown('<div class="title-dimension">🎛️ Dimensão 3: Controlabilidade</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    # Distribuição por controlabilidade
    ctrl_counts = df_filtrado['controllability'].value_counts()
    ctrl_names = {
        'G1': 'Não Controlável',
        'G2': 'Parcialmente',
        'G3': 'Totalmente'
    }
    ctrl_labels = [ctrl_names.get(x, x) for x in ctrl_counts.index]
    ctrl_colors = {
        'G1': '#d62728',  # Vermelho
        'G2': '#ff7f0e',  # Laranja
        'G3': '#2ca02c'   # Verde
    }
    ctrl_palette = [ctrl_colors.get(x, '#000000') for x in ctrl_counts.index]
    
    fig_ctrl = go.Figure(data=[go.Pie(
        labels=ctrl_labels,
        values=ctrl_counts.values,
        marker=dict(colors=ctrl_palette)
    )])
    fig_ctrl.update_layout(title="Distribuição por Controlabilidade", height=300)
    st.plotly_chart(fig_ctrl, use_container_width=True)

with col2:
    # Valor por controlabilidade
    ctrl_values = df_filtrado.groupby('controllability')['amount'].sum()
    ctrl_labels_val = [ctrl_names.get(x, x) for x in ctrl_values.index]
    
    fig_ctrl_val = go.Figure(data=[go.Bar(
        x=ctrl_labels_val,
        y=ctrl_values.values,
        marker=dict(color=[ctrl_colors.get(idx, '#000000') for idx in ctrl_values.index]),
        text=[f"R$ {x:,.0f}" for x in ctrl_values.values],
        textposition='auto'
    )])
    fig_ctrl_val.update_layout(
        title="Valor Movimentado",
        xaxis_title="Controlabilidade",
        yaxis_title="Valor (R$)",
        height=300
    )
    st.plotly_chart(fig_ctrl_val, use_container_width=True)

# ============================================================================
# DIMENSÃO 4: BENEFICIÁRIO
# ============================================================================

st.markdown('<div class="title-dimension">👤 Dimensão 4: Beneficiário</div>', unsafe_allow_html=True)

col1, col2 = st.columns(2)

with col1:
    # Distribuição por beneficiário
    benef_counts = df_filtrado['beneficiario'].value_counts()
    benef_names = {
        'B1': 'Você (pessoal)',
        'B2': 'Crianças',
        'B3': 'Família',
        'B4': 'Terceiros'
    }
    benef_labels = [benef_names.get(x, x) for x in benef_counts.index]
    benef_colors = {
        'B1': '#1f77b4',  # Azul
        'B2': '#ff7f0e',  # Laranja
        'B3': '#2ca02c',  # Verde
        'B4': '#d62728'   # Vermelho
    }
    benef_palette = [benef_colors.get(x, '#000000') for x in benef_counts.index]
    
    fig_benef = go.Figure(data=[go.Pie(
        labels=benef_labels,
        values=benef_counts.values,
        marker=dict(colors=benef_palette)
    )])
    fig_benef.update_layout(title="Distribuição por Beneficiário", height=300)
    st.plotly_chart(fig_benef, use_container_width=True)

with col2:
    # Valor por beneficiário
    benef_values = df_filtrado.groupby('beneficiario')['amount'].sum()
    benef_labels_val = [benef_names.get(x, x) for x in benef_values.index]
    
    fig_benef_val = go.Figure(data=[go.Bar(
        x=benef_labels_val,
        y=benef_values.values,
        marker=dict(color=[benef_colors.get(idx, '#000000') for idx in benef_values.index]),
        text=[f"R$ {x:,.0f}" for x in benef_values.values],
        textposition='auto'
    )])
    fig_benef_val.update_layout(
        title="Valor Movimentado",
        xaxis_title="Beneficiário",
        yaxis_title="Valor (R$)",
        height=300
    )
    st.plotly_chart(fig_benef_val, use_container_width=True)

# ============================================================================
# TABELA DE TRANSAÇÕES
# ============================================================================

st.markdown("## 📋 Tabela de Transações")

# Seleção de colunas para visualizar
colunas_disponiveis = [
    'posted_at', 'memo', 'amount', 'type',
    'categoria', 'confianca',
    'recorrencia', 'frequencia_estimada',
    'controllability', 'controllability_conf',
    'beneficiario', 'beneficiario_conf'
]

colunas_selecionadas = st.multiselect(
    "Selecione as colunas para exibir:",
    colunas_disponiveis,
    default=['posted_at', 'memo', 'amount', 'categoria', 'recorrencia', 'controllability', 'beneficiario']
)

# Formatar DataFrame para exibição
df_display = df_filtrado[colunas_selecionadas].copy()
df_display['posted_at'] = df_display['posted_at'].dt.strftime('%d/%m/%Y')
df_display['amount'] = df_display['amount'].apply(lambda x: f"R$ {x:,.2f}")

# Renomear colunas para melhor visualização
rename_map = {
    'posted_at': 'Data',
    'memo': 'Descrição',
    'amount': 'Valor',
    'type': 'Tipo',
    'categoria': 'Categoria',
    'confianca': 'Conf.',
    'recorrencia': 'Recorrência',
    'frequencia_estimada': 'Frequência',
    'controllability': 'Controlabilidade',
    'controllability_conf': 'Conf. Ctrl',
    'beneficiario': 'Beneficiário',
    'beneficiario_conf': 'Conf. Ben'
}
df_display = df_display.rename(columns=rename_map)

st.dataframe(df_display, use_container_width=True, height=400)

# Download dos dados
csv = df_filtrado.to_csv(index=False)
st.download_button(
    label="📥 Baixar dados filtrados (CSV)",
    data=csv,
    file_name=f"transacoes_filtradas_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
    mime="text/csv"
)

# ============================================================================
# ANÁLISE CRUZADA
# ============================================================================

st.markdown("## 🔗 Análise Cruzada")

col1, col2 = st.columns(2)

with col1:
    # Categoria vs Beneficiário
    cross_cat_benef = pd.crosstab(
        df_filtrado['categoria'],
        df_filtrado['beneficiario'],
        values=df_filtrado['amount'],
        aggfunc='sum'
    ).fillna(0)
    
    fig_cross = go.Figure(data=[
        go.Heatmap(
            z=cross_cat_benef.values,
            x=[benef_names.get(x, x) for x in cross_cat_benef.columns],
            y=cross_cat_benef.index,
            colorscale='RdYlGn'
        )
    ])
    fig_cross.update_layout(
        title="Categoria vs Beneficiário (Valor em R$)",
        xaxis_title="Beneficiário",
        yaxis_title="Categoria",
        height=400
    )
    st.plotly_chart(fig_cross, use_container_width=True)

with col2:
    # Controlabilidade vs Recorrência
    cross_ctrl_rec = pd.crosstab(
        df_filtrado['controllability'],
        df_filtrado['recorrencia'],
        values=df_filtrado['amount'],
        aggfunc='count'
    ).fillna(0).astype(int)
    
    fig_cross2 = go.Figure(data=[
        go.Heatmap(
            z=cross_ctrl_rec.values,
            x=[rec_names.get(x, x) for x in cross_ctrl_rec.columns],
            y=[ctrl_names.get(x, x) for x in cross_ctrl_rec.index],
            colorscale='Blues',
            text=cross_ctrl_rec.values,
            texttemplate='%{text}'
        )
    ])
    fig_cross2.update_layout(
        title="Controlabilidade vs Recorrência (Qtd)",
        xaxis_title="Recorrência",
        yaxis_title="Controlabilidade",
        height=400
    )
    st.plotly_chart(fig_cross2, use_container_width=True)

# ============================================================================
# RESUMO ESTATÍSTICO
# ============================================================================

st.markdown("## 📈 Resumo Estatístico")

col1, col2, col3, col4 = st.columns(4)

with col1:
    st.markdown("**Categoria**")
    for cat in df_filtrado['categoria'].unique():
        count = len(df_filtrado[df_filtrado['categoria'] == cat])
        valor = df_filtrado[df_filtrado['categoria'] == cat]['amount'].sum()
        st.text(f"{cat}: {count} tx | R$ {valor:,.0f}")

with col2:
    st.markdown("**Recorrência**")
    for rec in sorted(df_filtrado['recorrencia'].unique()):
        count = len(df_filtrado[df_filtrado['recorrencia'] == rec])
        valor = df_filtrado[df_filtrado['recorrencia'] == rec]['amount'].sum()
        rec_label = rec_names.get(rec, rec)
        st.text(f"{rec_label}: {count} tx | R$ {valor:,.0f}")

with col3:
    st.markdown("**Controlabilidade**")
    for ctrl in sorted(df_filtrado['controllability'].unique()):
        count = len(df_filtrado[df_filtrado['controllability'] == ctrl])
        valor = df_filtrado[df_filtrado['controllability'] == ctrl]['amount'].sum()
        ctrl_label = ctrl_names.get(ctrl, ctrl)
        st.text(f"{ctrl_label}: {count} tx | R$ {valor:,.0f}")

with col4:
    st.markdown("**Beneficiário**")
    for benef in sorted(df_filtrado['beneficiario'].unique()):
        count = len(df_filtrado[df_filtrado['beneficiario'] == benef])
        valor = df_filtrado[df_filtrado['beneficiario'] == benef]['amount'].sum()
        benef_label = benef_names.get(benef, benef)
        st.text(f"{benef_label}: {count} tx | R$ {valor:,.0f}")

# Footer
st.markdown("---")
st.markdown("""
    <div style="text-align: center; color: #888; font-size: 12px;">
    ControlTower Dashboard | Multi-Agent Finance Pipeline
    </div>
""", unsafe_allow_html=True)
