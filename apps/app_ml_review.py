#!/usr/bin/env python3
"""
Dashboard de Revisão com ML Puro.

Sistema 100% Machine Learning - sem regras YAML.

Features:
- Classificação ML em 7 dimensões (categoria, subcategoria, natureza, etc.)
- Correções manuais persistidas no banco
- Re-treino incremental com dados corrigidos
- Visualização de confiança das predições
"""

import sys
from pathlib import Path

# Adicionar diretório raiz ao path
ROOT_DIR = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT_DIR))

import streamlit as st
import pandas as pd
import json
import subprocess
from datetime import datetime

# Configuração da página
st.set_page_config(
    page_title="Revisão ML - Multi-Agent Finance v4.0",
    page_icon="🤖",
    layout="wide"
)

# Inicializar configurações de auto-ações
if 'auto_classify_after_confirm' not in st.session_state:
    st.session_state.auto_classify_after_confirm = True
if 'auto_extract_rules' not in st.session_state:
    st.session_state.auto_extract_rules = False
if 'confirmations_since_extraction' not in st.session_state:
    st.session_state.confirmations_since_extraction = 0

# Diretórios
OUTPUT_DIR = Path("data/outputs")
CORRECTIONS_FILE = Path("data/corrections/user_corrections.jsonl")
CORRECTIONS_FILE.parent.mkdir(parents=True, exist_ok=True)

# Taxonomia v4.0
CATEGORIAS_V4 = [
    "🏠 Moradia",
    "🍽 Alimentação",
    "🚗 Transporte",
    "👨‍👩‍👧 Família/Filhos",
    "🏥 Saúde",
    "🎓 Educação",
    "🎭 Lazer & Estilo de Vida",
    "🛍 Consumo Pessoal",
    "💳 Financeiro",
    "📈 Investimentos",
    "🧱 Dívidas",
    "💰 Entradas",
    "Outros"
]

# Subcategorias por categoria (hardcoded - aprendidas pelo ML)
SUBCATEGORIAS_MAP = {
    "🏠 Moradia": [
        "1.0 Aluguel",
        "1.1 Condomínio",
        "1.2 IPTU",
        "1.3 Energia",
        "1.4 Água",
        "1.5 Gás",
        "1.6 Internet/TV",
        "1.7 Telefone",
        "1.8 Manutenção",
        "1.9 Móveis/Decoração"
    ],
    "🍽 Alimentação": [
        "2.0 Supermercado",
        "2.1 Restaurante",
        "2.2 Lanche",
        "2.3 Delivery",
        "2.4 Feira"
    ],
    "🚗 Transporte": [
        "3.0 Combustível",
        "3.1 Estacionamento",
        "3.2 Transporte público",
        "3.3 Taxi/Uber",
        "3.4 Manutenção veículo",
        "3.5 IPVA/Seguro",
        "3.6 Multas",
        "3.7 Pedágio"
    ],
    "👨‍👩‍👧 Família/Filhos": [
        "4.0 Pensão",
        "4.1 Alimentação",
        "4.2 Saúde",
        "4.3 Lazer",
        "4.4 Roupas",
        "4.5 Atividades extracurriculares"
    ],
    "🏥 Saúde": [
        "5.0 Plano de saúde",
        "5.1 Consultas",
        "5.2 Exames",
        "5.3 Medicamentos",
        "5.4 Farmácia",
        "5.5 Dentista"
    ],
    "🎓 Educação": [
        "6.0 Mensalidade escolar",
        "6.1 Material escolar",
        "6.2 Cursos",
        "6.3 Livros",
        "6.4 Transporte escolar"
    ],
    "🎭 Lazer & Estilo de Vida": [
        "7.0 Cinema/Teatro",
        "7.1 Streaming",
        "7.2 Academia",
        "7.3 Viagens",
        "7.4 Hobbies",
        "7.5 Pets",
        "7.6 Beleza/Estética"
    ],
    "🛍 Consumo Pessoal": [
        "8.0 Roupas",
        "8.1 Calçados",
        "8.2 Acessórios",
        "8.3 Eletrônicos",
        "8.4 Presentes"
    ],
    "💳 Financeiro": [
        "9.0 Tarifa bancária",
        "9.1 Juros",
        "9.2 Anuidade cartão",
        "9.3 Seguros",
        "9.4 Transferências",
        "9.5 PIX"
    ],
    "📈 Investimentos": [
        "10.0 Ações",
        "10.1 Renda fixa",
        "10.2 Fundos",
        "10.3 Criptomoedas",
        "10.4 Previdência",
        "10.5 Seguro de Vida"
    ],
    "🧱 Dívidas": [
        "11.0 Empréstimo",
        "11.1 Financiamento",
        "11.2 Cartão de crédito",
        "11.3 Cheque especial"
    ],
    "💰 Entradas": [
        "12.1 Salário",
        "12.2 Reembolso",
        "12.3 Recebimento Aluguel"
    ],
    "Outros": []
}

def load_latest_transactions():
    """Carrega o CSV de transações mais recente."""
    csv_files = list(OUTPUT_DIR.glob("transactions_*.csv"))
    if not csv_files:
        return None
    
    latest = max(csv_files, key=lambda p: p.stat().st_mtime)
    df = pd.read_csv(latest)
    
    # Adicionar coluna de ID único se não existir
    if 'unique_id' not in df.columns:
        df['unique_id'] = df.apply(
            lambda row: f"{row['run_id']}_{row['row_id']}", axis=1
        )
    
    return df

def load_all_transactions_from_db():
    """Carrega TODAS as transações do database SQLite."""
    from src.storage.models import get_session, Transaction
    
    # URL do database (mesmo padrão do pipeline)
    db_url = "sqlite:///data/finance.db"
    session = get_session(db_url)
    
    try:
        # Buscar todas as transações
        transactions = session.query(Transaction).all()
        
        if not transactions:
            return None
        
        # Converter para DataFrame
        data = []
        for tx in transactions:
            data.append({
                'unique_id': tx.dedupe_key,  # Usar dedupe_key como unique_id
                'data': tx.posted_at.strftime('%Y-%m-%d'),
                'descricao_original': tx.description_raw or '',
                'descricao_norm': tx.description_raw or '',  # DB não tem normalized
                'valor': float(tx.amount),
                'categoria': tx.categoria or 'Outros',
                'categoria_conf': 0.0,  # DB não armazena confiança
                'categoria_reason': '',  # DB não armazena reason
                'subcategoria': tx.subcategoria or '',
                'subcategoria_conf': 0.0,
                'natureza': tx.natureza or '',
                'recorrencia': tx.recorrencia or '',
                'essencialidade': tx.essencialidade or '',
                'impacto_futuro': tx.impacto_futuro or '',
                'grau_controle': tx.grau_controle or '',
                'categoria_ml': '',  # ML não está no DB
                'categoria_ml_conf': 0.0,
                # NOVO: Adicionar colunas de confirmação
                'classification_confirmed': tx.classification_confirmed if hasattr(tx, 'classification_confirmed') else 0,
                'classification_confirmed_at': tx.classification_confirmed_at.isoformat() if hasattr(tx, 'classification_confirmed_at') and tx.classification_confirmed_at else None,
                'run_id': 'database',
                'row_id': tx.id
            })
        
        df = pd.DataFrame(data)
        return df
        
    finally:
        session.close()

def save_correction(unique_id, original_data, corrected_data, correction_type):
    """Salva uma correção para re-treino futuro e persiste no banco de dados."""
    correction = {
        'timestamp': datetime.now().isoformat(),
        'unique_id': unique_id,
        'correction_type': correction_type,  # 'positive_feedback', 'manual_edit'
        'original': original_data,
        'corrected': corrected_data
    }
    
    # Salva no JSONL para ML training
    with open(CORRECTIONS_FILE, 'a') as f:
        f.write(json.dumps(correction, ensure_ascii=False) + '\n')
    
    # Persiste no banco de dados
    try:
        persist_correction_to_db(unique_id, corrected_data, correction_type)
        return True
    except Exception as e:
        st.error(f"⚠️ Erro ao persistir no banco: {str(e)}")
        return False

def persist_correction_to_db(unique_id, corrected_data, correction_type):
    """Atualiza o registro no banco de dados com os dados corrigidos."""
    from src.storage.models import get_session, Transaction
    
    db_url = "sqlite:///data/finance.db"
    session = get_session(db_url)
    
    try:
        # Busca a transação pelo unique_id (dedupe_key)
        transaction = session.query(Transaction).filter(
            Transaction.dedupe_key == unique_id
        ).first()
        
        if not transaction:
            # Se não encontrar por dedupe_key, tenta buscar por descrição + valor
            desc = corrected_data.get('descricao_original', '')
            valor = corrected_data.get('valor', 0)
            transaction = session.query(Transaction).filter(
                Transaction.description_raw == desc,
                Transaction.amount == valor
            ).first()
        
        if transaction:
            # Atualiza os campos editáveis (7 dimensões + subcategoria)
            if 'categoria' in corrected_data:
                transaction.categoria = corrected_data['categoria']
            if 'subcategoria' in corrected_data:
                transaction.subcategoria = corrected_data['subcategoria']
            if 'natureza' in corrected_data:
                transaction.natureza = corrected_data['natureza']
            if 'recorrencia' in corrected_data:
                transaction.recorrencia = corrected_data['recorrencia']
            if 'essencialidade' in corrected_data:
                transaction.essencialidade = corrected_data['essencialidade']
            if 'impacto_futuro' in corrected_data:
                transaction.impacto_futuro = corrected_data['impacto_futuro']
            if 'grau_controle' in corrected_data:
                transaction.grau_controle = corrected_data['grau_controle']
            
            # Atualizar feedback se fornecido
            if 'feedback' in corrected_data:
                transaction.feedback = corrected_data['feedback']
            
            # Marcar como confirmado (tanto reforço positivo quanto correção manual = revisado)
            if correction_type in ['positive_feedback', 'manual_edit']:
                transaction.classification_confirmed = 1
                transaction.classification_confirmed_at = datetime.now()
                print(f"✅ DEBUG: Marcando transação {unique_id} como confirmada (tipo: {correction_type})")
            
            # Commit das alterações
            session.commit()
            print(f"✅ DEBUG: Commit realizado para transação {unique_id}")
        else:
            session.rollback()
            raise ValueError(f"Transação com unique_id '{unique_id}' não encontrada no banco")
            
    except Exception as e:
        session.rollback()
        raise e
    finally:
        session.close()

def auto_classify_pending():
    """Reclassifica transações pendentes usando Llama (Rule-First + GenAI)."""
    try:
        result = subprocess.run(
            [sys.executable, "scripts/classify_with_llama.py"],
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR),
            timeout=300  # 5 minutos timeout
        )
        
        if result.returncode == 0:
            return True, "✅ Auto-classificação concluída"
        else:
            return False, f"❌ Erro: {result.stderr[:200]}"
    except subprocess.TimeoutExpired:
        return False, "⏱️ Timeout: classificação demorou mais de 5 minutos"
    except Exception as e:
        return False, f"❌ Erro: {str(e)}"

def extract_rules_from_confirmed():
    """Extrai regras automáticas dos registros confirmados."""
    try:
        # Carregar transações confirmadas do banco
        from src.storage.models import get_session, Transaction
        
        db_url = "sqlite:///data/finance.db"
        session = get_session(db_url)
        
        confirmed_txs = session.query(Transaction).filter(
            Transaction.classification_confirmed == 1
        ).all()
        
        if len(confirmed_txs) < 10:
            session.close()
            return False, f"❌ Apenas {len(confirmed_txs)} transações confirmadas. Mínimo: 10"
        
        # Preparar dados
        transactions = []
        for tx in confirmed_txs:
            transactions.append({
                'descricao_norm': (tx.description_raw or '').upper().strip(),
                'descricao_original': tx.description_raw or '',
                'categoria': tx.categoria or '',
                'subcategoria': tx.subcategoria or '',
                'natureza': tx.natureza or '',
                'recorrencia': tx.recorrencia or '',
                'essencialidade': tx.essencialidade or '',
                'impacto_futuro': tx.impacto_futuro or '',
                'grau_controle': tx.grau_controle or ''
            })
        
        session.close()
        
        # Analisar e extrair regras
        from src.agents.rule_extractor import RuleExtractor
        
        extractor = RuleExtractor()
        patterns = extractor.analyze_confirmed_transactions(transactions, min_occurrences=3)
        
        if not patterns:
            return False, "❌ Nenhum padrão frequente identificado"
        
        suggestions = extractor.generate_rule_suggestions(patterns)
        
        if not suggestions:
            return False, "❌ Nenhuma sugestão de regra gerada"
        
        # Salvar sugestões
        extractor.save_suggestions_to_yaml(suggestions)
        
        return True, f"✅ {len(suggestions)} regras sugeridas salvas em data/kb/suggested_rules.yaml"
        
    except Exception as e:
        return False, f"❌ Erro: {str(e)[:200]}"

def load_corrections():
    """Carrega correções salvas."""
    if not CORRECTIONS_FILE.exists():
        return {}
    
    corrections = {}
    with open(CORRECTIONS_FILE, 'r') as f:
        for line in f:
            if line.strip():
                correction = json.loads(line)
                corrections[correction['unique_id']] = correction
    
    return corrections

def apply_corrections_to_df(df, corrections):
    """Aplica correções salvas ao DataFrame."""
    df = df.copy()
    
    for unique_id, correction in corrections.items():
        mask = df['unique_id'] == unique_id
        if mask.any():
            corrected = correction['corrected']
            for col, value in corrected.items():
                if col in df.columns:
                    df.loc[mask, col] = value
    
    return df



# Título
st.title("🤖 Revisão Inteligente ML - v4.0")
st.caption("12 Categorias • 57 Subcategorias • 7 Dimensões • Base Completa")
st.markdown("---")

# ==================== SIDEBAR ====================
st.sidebar.header("⚙️ Configurações")

# Estatísticas de correções (carregar primeiro para uso em múltiplas seções)
corrections_file = Path("data/corrections/user_corrections.jsonl")
num_corrections = 0
num_positive_feedback = 0
num_manual_edits = 0

if corrections_file.exists():
    with open(corrections_file, 'r') as f:
        for line in f:
            if line.strip():
                try:
                    correction = json.loads(line)
                    num_corrections += 1
                    if correction.get('correction_type') == 'positive_feedback':
                        num_positive_feedback += 1
                    elif correction.get('correction_type') == 'manual_edit':
                        num_manual_edits += 1
                except:
                    pass

st.sidebar.markdown("---")

# Fonte de dados
data_source = st.sidebar.radio(
    "📊 Fonte de Dados:",
    options=["Database Completo", "Último CSV"],
    index=0,
    format_func=lambda x: f"📊 {x}" if "Database" in x else f"📄 {x}"
)

# Carregar dados
if "Database" in data_source:
    df = load_all_transactions_from_db()
    data_info = "Base de dados completa"
else:
    df = load_latest_transactions()
    data_info = "Último CSV gerado"

if df is None:
    st.error(f"❌ Nenhuma transação encontrada em: {data_info}")
    if "Database" in data_source:
        st.info("💡 Execute: `python -m scripts.run_pipeline --input data/inputs/*.ofx`")
    else:
        st.info("💡 Execute o pipeline primeiro ou selecione 'Database Completo'")
    st.stop()

# Garantir que colunas de confirmação existam
if 'classification_confirmed' not in df.columns:
    df['classification_confirmed'] = 0
if 'classification_confirmed_at' not in df.columns:
    df['classification_confirmed_at'] = None

st.success(f"✅ Carregado de: **{data_info}** ({len(df)} transações)")

# Mostrar data do último registro
if 'data' in df.columns:
    try:
        df['data_dt'] = pd.to_datetime(df['data'])
        last_date = df['data_dt'].max()
        st.sidebar.info(f"📅 **Última transação:** {last_date.strftime('%d/%m/%Y')}")
    except:
        pass

# Carregar correções anteriores
corrections = load_corrections()
if corrections:
    df = apply_corrections_to_df(df, corrections)
    st.success(f"✅ {len(corrections)} correções anteriores aplicadas")

# ==================== SIDEBAR: MODELOS ML ====================
st.sidebar.markdown("---")
st.sidebar.header("🤖 Modelos ML")

model_file = Path("data/models/multi_dimension_classifier.pkl")
metrics_file = Path("data/models/training_metrics.json")

if model_file.exists():
    st.sidebar.success("✅ Treinados")
    
    # Métricas em cards
    if metrics_file.exists():
        try:
            with open(metrics_file, 'r') as f:
                metrics = json.load(f)
            
            col1, col2 = st.sidebar.columns(2)
            
            # Amostras
            training_samples = metrics.get('training_samples', 0)
            col1.metric("📊 Amostras", training_samples)
            
            # Acurácia média
            dimensions = metrics.get('dimensions', {})
            if dimensions:
                avg_acc = sum(d['accuracy'] for d in dimensions.values()) / len(dimensions)
                col2.metric("🎯 Acurácia", f"{avg_acc:.0%}")
            
            # Data do treino
            training_date = metrics.get('training_date', 'N/A')[:10]
            st.sidebar.caption(f"📅 Treinado em: {training_date}")
        except:
            pass
else:
    st.sidebar.warning("⚠️ Não treinados")

# Ações ML
if st.sidebar.button("🔄 Treinar Modelos", use_container_width=True):
    with st.spinner("Treinando modelos..."):
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "scripts/train_ml_models.py"],
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR)
        )
        
        if result.returncode == 0:
            st.success("✅ Modelos treinados!")
            st.rerun()
        else:
            st.error("❌ Erro no treinamento")
            st.code(result.stderr)

if model_file.exists():
    if st.sidebar.button("🔮 Classificar com ML", use_container_width=True):
        with st.spinner("Classificando com ML..."):
            import subprocess
            import sys
            result = subprocess.run(
                [sys.executable, "scripts/classify_with_ml.py"],
                capture_output=True,
                text=True,
                cwd=str(ROOT_DIR)
            )
            
            if result.returncode == 0:
                st.success("✅ Classificação concluída!")
                st.rerun()
            else:
                st.error("❌ Erro na classificação")
                st.code(result.stderr)

# Re-treino incremental
if st.sidebar.button("🚀 Re-treinar com Correções", use_container_width=True, type="primary"):
    if num_corrections < 5:
        st.sidebar.warning("⚠️ Faça pelo menos 5 interações antes")
    else:
        progress_bar = st.sidebar.progress(0)
        status_text = st.sidebar.empty()
        
        status_text.text("1/2 Treinando...")
        progress_bar.progress(30)
        
        import subprocess
        import sys
        result_train = subprocess.run(
            [sys.executable, "scripts/train_ml_models.py"],
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR)
        )
        
        if result_train.returncode != 0:
            st.sidebar.error("❌ Erro no treinamento")
            status_text.empty()
            progress_bar.empty()
        else:
            progress_bar.progress(60)
            status_text.text("2/2 Classificando...")
            
            result_classify = subprocess.run(
                [sys.executable, "scripts/classify_with_ml.py"],
                capture_output=True,
                text=True,
                cwd=str(ROOT_DIR)
            )
            
            progress_bar.progress(100)
            
            if result_classify.returncode == 0:
                st.sidebar.success("✅ Concluído!")
                status_text.empty()
                progress_bar.empty()
                st.balloons()
                st.rerun()
            else:
                st.sidebar.error("❌ Erro na classificação")
                status_text.empty()
                progress_bar.empty()

# ==================== SIDEBAR: LLAMA (GenAI) ====================
st.sidebar.markdown("---")
st.sidebar.header("🦙 Llama (GenAI)")

if st.sidebar.button("🔮 Classificar com Llama", use_container_width=True):
    with st.spinner("Classificando com Llama (zero-shot)..."):
        import subprocess
        import sys
        result = subprocess.run(
            [sys.executable, "scripts/classify_with_llama.py"],
            capture_output=True,
            text=True,
            cwd=str(ROOT_DIR)
        )
        
        if result.returncode == 0:
            st.success("✅ Classificação Llama concluída!")
            st.rerun()
        else:
            st.error("❌ Erro na classificação")
            st.code(result.stderr)

st.sidebar.caption("💡 Llama não precisa de treinamento")

# ==================== SIDEBAR: AUTO-ACTIONS ====================
st.sidebar.markdown("---")
st.sidebar.header("⚡ Auto-Ações")

# Toggle: Auto-classificação após confirmação
st.session_state.auto_classify_after_confirm = st.sidebar.checkbox(
    "🔄 Auto-classificar após confirmar",
    value=st.session_state.get('auto_classify_after_confirm', True),
    help="Classifica automaticamente pendentes após cada confirmação"
)

# Toggle: Extração automática de regras
st.session_state.auto_extract_rules = st.sidebar.checkbox(
    "📝 Extrair regras automaticamente",
    value=st.session_state.get('auto_extract_rules', False),
    help="Extrai regras dos confirmados a cada 10 confirmações"
)

# Contador de confirmações desde última extração
if st.session_state.auto_extract_rules:
    confirmations_count = st.session_state.get('confirmations_since_extraction', 0)
    st.sidebar.caption(f"📊 Confirmações desde extração: {confirmations_count}/10")

# Botão manual de extração de regras
if st.sidebar.button("🔍 Extrair Regras Agora", use_container_width=True):
    with st.sidebar.spinner("Analisando padrões..."):
        success, message = extract_rules_from_confirmed()
        if success:
            st.sidebar.success(message)
            st.session_state.confirmations_since_extraction = 0
        else:
            st.sidebar.error(message)

# ==================== SIDEBAR: ESTATÍSTICAS ====================
st.sidebar.markdown("---")
st.sidebar.header("📊 Estatísticas")

col1, col2, col3 = st.sidebar.columns(3)
col1.metric("✅", num_positive_feedback, help="Confirmações")
col2.metric("✏️", num_manual_edits, help="Correções")
col3.metric("📝", num_corrections, help="Total")

# Últimas ações
if corrections_file.exists() and num_corrections > 0:
    with st.sidebar.expander("🕐 Últimas 5 ações"):
        try:
            recent_corrections = []
            with open(corrections_file, 'r') as f:
                for line in f:
                    if line.strip():
                        recent_corrections.append(json.loads(line))
            
            # Ordenar por timestamp (mais recente primeiro)
            recent_corrections.sort(key=lambda x: x.get('timestamp', ''), reverse=True)
            
            for corr in recent_corrections[:5]:
                corr_type = corr.get('correction_type', '')
                if corr_type == 'positive_feedback':
                    icon = "👍"
                    label = "Confirmou"
                elif corr_type == 'manual_edit':
                    icon = "✏️"
                    label = "Corrigiu"
                else:
                    icon = "🤖"
                    label = "Aceitou ML"
                
                orig_cat = corr.get('original', {}).get('categoria', 'N/A')
                new_cat = corr.get('corrected', {}).get('categoria', orig_cat)
                
                if orig_cat == new_cat:
                    st.caption(f"{icon} {label}: **{orig_cat}**")
                else:
                    st.caption(f"{icon} {label}: {orig_cat} → **{new_cat}**")
        except:
            st.caption("Erro ao carregar histórico")

# Estatísticas gerais
st.header("📊 Visão Geral")

col1, col2, col3, col4 = st.columns(4)

with col1:
    total = len(df)
    st.metric("Total Transações", total)

with col2:
    # Contar confirmadas
    if 'classification_confirmed' in df.columns:
        confirmed = len(df[df['classification_confirmed'] == 1])
        pct_confirmed = confirmed/total*100 if total > 0 else 0
        st.metric("✅ Confirmadas", confirmed, delta=f"{pct_confirmed:.1f}%")
    else:
        st.metric("✅ Confirmadas", 0, delta="0.0%")

with col3:
    # Contar pendentes
    if 'classification_confirmed' in df.columns:
        pending = len(df[df['classification_confirmed'] == 0])
        pct_pending = pending/total*100 if total > 0 else 0
        st.metric("⏳ Pendentes", pending, delta=f"{pct_pending:.1f}%", delta_color="inverse")
    else:
        st.metric("⏳ Pendentes", total, delta="100.0%", delta_color="inverse")

with col4:
    if 'categoria_ml_conf' in df.columns:
        ml_can_help = len(df[
            (df['categoria_conf'] < 0.8) & 
            (df['categoria_ml_conf'] >= 0.8)
        ])
        st.metric("ML Pode Ajudar", ml_can_help, delta=f"{ml_can_help/total*100:.1f}%")

st.markdown("---")

# Adicionar filtro de confirmação
st.header("🎯 Filtros")

confirmation_filter = st.selectbox(
    "Status de Confirmação:",
    options=["Todas", "⏳ Apenas Pendentes", "✅ Apenas Confirmadas"],
    index=1  # Default: mostrar apenas pendentes
)

# Aplicar filtro de confirmação
if 'classification_confirmed' in df.columns:
    if confirmation_filter == "⏳ Apenas Pendentes":
        df = df[df['classification_confirmed'] == 0].copy()
    elif confirmation_filter == "✅ Apenas Confirmadas":
        df = df[df['classification_confirmed'] == 1].copy()

st.info(f"📊 Exibindo {len(df)} transações após filtros")

# Mostrar transações
if len(df) > 0:
    st.markdown("---")
    st.header("📋 Transações para Revisão")
    
    # Opção de mostrar todas ou uma por uma
    view_mode = st.radio(
        "Modo de visualização:",
        options=["Uma por vez (com edição)", "Lista completa"],
        horizontal=True
    )
    
    if view_mode == "Uma por vez (com edição)":
        # Navegação
        if 'current_idx' not in st.session_state:
            st.session_state.current_idx = 0
        
        current_idx = st.session_state.current_idx
        
        if current_idx >= len(df):
            current_idx = 0
            st.session_state.current_idx = 0
        
        row = df.iloc[current_idx]
        
        # Navegação
        col_prev, col_counter, col_next = st.columns([1, 2, 1])
        
        with col_prev:
            if st.button("⬅️ Anterior", disabled=current_idx == 0):
                st.session_state.current_idx -= 1
                st.rerun()
        
        with col_counter:
            # Verificar se foi confirmada
            is_confirmed = row.get('classification_confirmed', 0) == 1
            confirmed_at = row.get('classification_confirmed_at', '')
            
            if is_confirmed:
                st.markdown(f"**Transação {current_idx + 1} de {len(df)}** ✅ Confirmada")
                if confirmed_at:
                    st.caption(f"🕐 Confirmada em: {confirmed_at}")
            else:
                st.markdown(f"**Transação {current_idx + 1} de {len(df)}**")
        
        with col_next:
            if st.button("Próxima ➡️", disabled=current_idx >= len(df) - 1):
                st.session_state.current_idx += 1
                st.rerun()
        
        st.markdown("---")
        
        # Detalhes da transação
        col_left, col_right = st.columns([2, 1])
        
        with col_left:
            st.subheader("📝 Detalhes da Transação")
            
            st.text(f"📅 Data: {row['data']}")
            st.text(f"📝 Descrição: {row['descricao_original']}")
            st.text(f"🔤 Normalizado: {row['descricao_norm']}")
            st.text(f"💰 Valor: R$ {row['valor']:.2f}")
            
            st.markdown("---")
            
            # Classificação atual (ML)
            st.markdown("**🤖 Classificação ML Atual:**")
            
            # Categoria
            cat = row.get('categoria', 'Outros')
            st.markdown(f"**Categoria:** {cat}")
            
            # Subcategoria
            if 'subcategoria' in row and pd.notna(row['subcategoria']) and row['subcategoria']:
                st.markdown(f"**Subcategoria:** {row['subcategoria']}")
            
            # Dimensões
            st.caption("**📊 Dimensões:**")
            if 'natureza' in row and pd.notna(row['natureza']) and row['natureza']:
                st.caption(f"• Natureza: {row['natureza']}")
            if 'recorrencia' in row and pd.notna(row['recorrencia']) and row['recorrencia']:
                st.caption(f"• Recorrência: {row['recorrencia']}")
            if 'essencialidade' in row and pd.notna(row['essencialidade']) and row['essencialidade']:
                st.caption(f"• Essencialidade: {row['essencialidade']}")
            if 'impacto_futuro' in row and pd.notna(row['impacto_futuro']) and row['impacto_futuro']:
                st.caption(f"• Impacto Futuro: {row['impacto_futuro']}")
            if 'grau_controle' in row and pd.notna(row['grau_controle']) and row['grau_controle']:
                st.caption(f"• Grau de Controle: {row['grau_controle']}")
            
            st.markdown("---")
            
            # Botão de reforço positivo (NOVO)
            is_confirmed = row.get('classification_confirmed', 0) == 1
            
            if is_confirmed:
                st.markdown("**✅ Classificação já foi confirmada anteriormente**")
                st.caption(f"🕐 Confirmada em: {row.get('classification_confirmed_at', 'Data não disponível')}")
            else:
                st.markdown("**✅ Classificação correta?**")
                col_confirm, col_space = st.columns([1, 2])
                
                with col_confirm:
                    if st.button("👍 Confirmar Classificação", 
                                key=f"confirm_{row['unique_id']}", 
                                use_container_width=True,
                                type="secondary"):
                        # Salvar como reforço positivo
                        positive_feedback = {
                            'descricao_original': row['descricao_original'],
                            'valor': row['valor'],
                            'categoria': row.get('categoria', ''),
                            'subcategoria': row.get('subcategoria', ''),
                            'natureza': row.get('natureza', ''),
                            'recorrencia': row.get('recorrencia', ''),
                            'essencialidade': row.get('essencialidade', ''),
                            'impacto_futuro': row.get('impacto_futuro', ''),
                            'grau_controle': row.get('grau_controle', ''),
                            'feedback': row.get('feedback', '')
                        }
                        
                        save_correction(
                            row['unique_id'],
                            original_data=positive_feedback,
                            corrected_data=positive_feedback,  # Mesmos dados = confirmação
                            correction_type='positive_feedback'
                        )
                        
                        st.success("✅ Classificação confirmada! Reforço positivo salvo.")
                        
                        # ========== AUTO-ACTIONS APÓS CONFIRMAÇÃO ==========
                        
                        # Incrementar contador de confirmações
                        st.session_state.confirmations_since_extraction = st.session_state.get('confirmations_since_extraction', 0) + 1
                        
                        # Auto-classificar pendentes (se habilitado)
                        if st.session_state.get('auto_classify_after_confirm', True):
                            with st.spinner("🔄 Auto-classificando pendentes..."):
                                success, message = auto_classify_pending()
                                if success:
                                    st.info("🤖 Pendentes reclassificados com Llama")
                                else:
                                    st.warning(f"⚠️ Auto-classificação: {message}")
                        
                        # Extrair regras automaticamente (a cada 10 confirmações)
                        if st.session_state.get('auto_extract_rules', False):
                            if st.session_state.confirmations_since_extraction >= 10:
                                with st.spinner("📝 Extraindo regras dos confirmados..."):
                                    success, message = extract_rules_from_confirmed()
                                    if success:
                                        st.success(message)
                                        st.session_state.confirmations_since_extraction = 0
                                    else:
                                        st.warning(message)
                        
                        # ========== FIM AUTO-ACTIONS ==========
                        
                        st.balloons()
                        
                        # Avançar para próxima
                        if current_idx < len(df) - 1:
                            st.session_state.current_idx += 1
                            st.rerun()
            
            st.markdown("---")
            st.subheader("✏️ Edição Manual")
            
            # Categoria                st.caption(f"• Essencialidade: {row['essencialidade']}")
            if 'impacto_futuro' in row and pd.notna(row['impacto_futuro']) and row['impacto_futuro']:
                st.caption(f"• Impacto Futuro: {row['impacto_futuro']}")
            if 'grau_controle' in row and pd.notna(row['grau_controle']) and row['grau_controle']:
                st.caption(f"• Grau de Controle: {row['grau_controle']}")
        
        with col_right:
            st.subheader("✏️ Edição Manual")
            
            # Categoria
            cat_idx = CATEGORIAS_V4.index(row['categoria']) if row['categoria'] in CATEGORIAS_V4 else 0
            new_category = st.selectbox(
                "Categoria:",
                options=CATEGORIAS_V4,
                index=cat_idx,
                key=f"manual_cat_{row['unique_id']}"
            )
            
            # Subcategoria
            new_subcategory = row.get('subcategoria', '')
            if new_category in SUBCATEGORIAS_MAP and SUBCATEGORIAS_MAP[new_category]:
                all_subcats = SUBCATEGORIAS_MAP[new_category]
                
                current_subcat = row.get('subcategoria', '')
                try:
                    subcat_idx = all_subcats.index(current_subcat) if current_subcat in all_subcats else 0
                except:
                    subcat_idx = 0
                
                new_subcategory = st.selectbox(
                    "Subcategoria:",
                    options=all_subcats,
                    index=subcat_idx,
                    key=f"manual_subcat_{row['unique_id']}"
                )
            elif new_category != 'Outros':
                st.info(f"💡 Categoria '{new_category}' ainda sem subcategorias no ML")
            
            st.markdown("---")
            st.markdown("**📊 Editar Dimensões:**")
            
            # Dimensão 1: Natureza
            natureza_options = ['Despesa', 'Receita', 'Investimento', 'Transferência']
            current_natureza = row.get('natureza', natureza_options[0])
            try:
                natureza_idx = natureza_options.index(current_natureza)
            except ValueError:
                natureza_idx = 0
            
            new_natureza = st.selectbox(
                "🔹 Natureza:",
                options=natureza_options,
                index=natureza_idx,
                key=f"natureza_{row['unique_id']}"
            )
            
            # Dimensão 2: Recorrência
            recorrencia_options = ['Fixa', 'Variável', 'Ocasional', 'Pontual']
            current_recorrencia = row.get('recorrencia', recorrencia_options[0])
            try:
                recorrencia_idx = recorrencia_options.index(current_recorrencia)
            except ValueError:
                recorrencia_idx = 0
            
            new_recorrencia = st.selectbox(
                "🔹 Recorrência:",
                options=recorrencia_options,
                index=recorrencia_idx,
                key=f"recorrencia_{row['unique_id']}"
            )
            
            # Dimensão 3: Essencialidade
            essencialidade_options = ['Essencial', 'Importante', 'Dispensável', 'Luxo']
            current_essencialidade = row.get('essencialidade', essencialidade_options[0])
            try:
                essencialidade_idx = essencialidade_options.index(current_essencialidade)
            except ValueError:
                essencialidade_idx = 0
            
            new_essencialidade = st.selectbox(
                "🔹 Essencialidade:",
                options=essencialidade_options,
                index=essencialidade_idx,
                key=f"essencialidade_{row['unique_id']}"
            )
            
            # Dimensão 4: Impacto Futuro
            impacto_options = ['Mantém', 'Constrói', 'Corrói']
            current_impacto = row.get('impacto_futuro', impacto_options[0])
            try:
                impacto_idx = impacto_options.index(current_impacto)
            except ValueError:
                impacto_idx = 0
            
            new_impacto = st.selectbox(
                "🔹 Impacto Futuro:",
                options=impacto_options,
                index=impacto_idx,
                key=f"impacto_{row['unique_id']}"
            )
            
            # Dimensão 5: Grau de Controle
            controle_options = ['Total', 'Parcial', 'Nenhum']
            current_controle = row.get('grau_controle', controle_options[0])
            try:
                controle_idx = controle_options.index(current_controle)
            except ValueError:
                controle_idx = 0
            
            new_controle = st.selectbox(
                "🔹 Grau de Controle:",
                options=controle_options,
                index=controle_idx,
                key=f"controle_{row['unique_id']}"
            )
            
            # Campo de Feedback
            st.markdown("---")
            current_feedback = row.get('feedback', '')
            new_feedback = st.text_area(
                "💬 Feedback/Observações:",
                value=current_feedback,
                placeholder="Adicione comentários sobre esta classificação (ex: 'categoria correta mas subcategoria errada', 'difícil de classificar', etc.)",
                height=80,
                key=f"feedback_{row['unique_id']}"
            )
            feedback_changed = new_feedback != current_feedback
            
            # Detectar mudanças
            cat_changed = new_category != row.get('categoria', '')
            subcat_changed = new_subcategory and new_subcategory != row.get('subcategoria', '')
            natureza_changed = new_natureza != row.get('natureza', '')
            recorrencia_changed = new_recorrencia != row.get('recorrencia', '')
            essencialidade_changed = new_essencialidade != row.get('essencialidade', '')
            impacto_changed = new_impacto != row.get('impacto_futuro', '')
            controle_changed = new_controle != row.get('grau_controle', '')
            
            any_changed = (cat_changed or subcat_changed or natureza_changed or 
                          recorrencia_changed or essencialidade_changed or impacto_changed or
                          controle_changed or feedback_changed)
            
            if any_changed:
                if st.button("💾 Salvar Alteração Manual", key=f"save_manual_{row['unique_id']}", type="primary"):
                    original = {
                        'categoria': row['categoria'],
                        'subcategoria': row.get('subcategoria', ''),
                        'natureza': row.get('natureza', ''),
                        'recorrencia': row.get('recorrencia', ''),
                        'essencialidade': row.get('essencialidade', ''),
                        'impacto_futuro': row.get('impacto_futuro', ''),
                        'grau_controle': row.get('grau_controle', ''),
                        'feedback': row.get('feedback', '')
                    }
                    corrected = {
                        'categoria': new_category,
                        'subcategoria': new_subcategory if new_subcategory else '',
                        'natureza': new_natureza,
                        'recorrencia': new_recorrencia,
                        'essencialidade': new_essencialidade,
                        'impacto_futuro': new_impacto,
                        'grau_controle': new_controle,
                        'feedback': new_feedback
                    }
                    
                    save_correction(
                        row['unique_id'],
                        original,
                        corrected,
                        'manual_edit'
                    )
                    
                    changes = []
                    if cat_changed:
                        changes.append(f"Categoria: **{new_category}**")
                    if subcat_changed:
                        changes.append(f"Subcategoria: **{new_subcategory}**")
                    if natureza_changed or recorrencia_changed or essencialidade_changed or impacto_changed or controle_changed:
                        changes.append("Dimensões atualizadas")
                    
                    st.success(f"✅ {', '.join(changes)}")
                    st.success("💾 Correção salva no banco de dados e arquivo de treino")
                    
                    # Limpar cache e recarregar página
                    st.cache_data.clear()
                    
                    # Avançar para próxima transação
                    if current_idx < len(df) - 1:
                        st.session_state.current_idx += 1
                    
                    st.rerun()
            
            # Mostrar resumo das dimensões salvas no CSV (para comparação)
            st.markdown("---")
            st.markdown("**📋 Valores Salvos no CSV:**")
            
            with st.expander("Ver valores originais", expanded=False):
                st.caption(f"🔹 **Natureza:** {row.get('natureza', 'N/A')}")
                st.caption(f"🔹 **Recorrência:** {row.get('recorrencia', 'N/A')}")
                st.caption(f"🔹 **Essencialidade:** {row.get('essencialidade', 'N/A')}")
                st.caption(f"🔹 **Impacto Futuro:** {row.get('impacto_futuro', 'N/A')}")
                st.caption(f"🔹 **Controle:** {row.get('grau_controle', 'N/A')}")
    
    else:
        # Modo lista
        # Preparar DataFrame para exibição
        display_df = df[[
            'data', 'descricao_norm', 'valor', 
            'categoria', 'categoria_conf',
            'categoria_ml', 'categoria_ml_conf'
        ]].copy()
        
        # Adicionar coluna de status
        def get_status(row):
            if row['categoria'] == 'Outros':
                return "🔴 Outro"
            elif row['categoria'] != row['categoria_ml'] and row['categoria_ml_conf'] >= 0.8:
                return "⚠️ Discordância"
            elif row['categoria_conf'] < 0.7:
                return "🟡 Baixa Conf"
            else:
                return "✅ OK"
        
        display_df['Status'] = display_df.apply(get_status, axis=1)
        
        # Reordenar colunas
        display_df = display_df[[
            'Status', 'data', 'descricao_norm', 'valor',
            'categoria', 'categoria_conf', 'categoria_ml', 'categoria_ml_conf'
        ]]
        
        # Renomear colunas
        display_df.columns = [
            'Status', 'Data', 'Descrição', 'Valor',
            'Categoria (Regra)', 'Conf', 'Categoria (ML)', 'Conf ML'
        ]
        
        # Formatar valores
        display_df['Valor'] = display_df['Valor'].apply(lambda x: f"R$ {x:.2f}")
        display_df['Conf'] = display_df['Conf'].apply(lambda x: f"{x:.2f}")
        display_df['Conf ML'] = display_df['Conf ML'].apply(lambda x: f"{x:.2f}")
        
        # Mostrar tabela
        st.dataframe(
            display_df,
            use_container_width=True,
            height=600
        )

else:
    st.success("🎉 Nenhuma transação nesta categoria!")
