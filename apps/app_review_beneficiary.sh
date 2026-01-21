#!/bin/bash
# Script para iniciar o App de Review de Beneficiário

echo "🚀 Iniciando Review de Beneficiário..."
echo ""
echo "👥 Você pode revisar e corrigir a classificação de cada transação"
echo ""
echo "📊 O app abrirá em: http://localhost:8501"
echo ""
echo "💡 Dicas:"
echo "   • Revise cada transação cuidadosamente"
echo "   • Adicione uma justificativa para sua correção"
echo "   • Use o progresso na barra lateral"
echo "   • Exporte os dados corrigidos quando terminar"
echo ""

/Users/lucaspereira/multi_agent_finance/.venv/bin/python -m streamlit run app_review_beneficiary.py
