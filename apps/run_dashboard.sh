#!/bin/bash
# Script para iniciar o Dashboard Streamlit

echo "🚀 Iniciando ControlTower Dashboard..."
echo ""
echo "📊 O dashboard abrirá em: http://localhost:8501"
echo ""
echo "💡 Dicas:"
echo "   • Use os filtros na lateral esquerda para customizar a visualização"
echo "   • Pressione Ctrl+C para parar o servidor"
echo "   • Os dados são carregados do arquivo: data/outputs/transacoes_beneficiario.csv"
echo ""

/Users/lucaspereira/multi_agent_finance/.venv/bin/python -m streamlit run app_dashboard.py
