#!/bin/bash
# ╔══════════════════════════════════════════════════════╗
# ║   Trading Intelligence — Instalación rápida         ║
# ║   Compatible: Windows (WSL/Git Bash) · Linux · Mac  ║
# ╚══════════════════════════════════════════════════════╝

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  Trading Intelligence Dashboard — Setup"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

# Verificar Python
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 no encontrado. Instálalo desde https://python.org"
    exit 1
fi
echo "✅ Python: $(python3 --version)"

# Crear entorno virtual si no existe
if [ ! -d "venv_trading" ]; then
    echo "📦 Creando entorno virtual..."
    python3 -m venv venv_trading
fi

# Activar entorno
echo "⚡ Activando entorno virtual..."
source venv_trading/bin/activate 2>/dev/null || source venv_trading/Scripts/activate 2>/dev/null

# Instalar dependencias
echo "📥 Instalando dependencias..."
pip install --upgrade pip -q
pip install streamlit plotly pandas numpy yfinance ta requests -q

echo ""
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "  ✅ Todo instalado correctamente"
echo "  🚀 Abriendo dashboard en tu navegador..."
echo "  🌐 URL: http://localhost:8501"
echo "  ⛔ Para detener: Ctrl + C"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo ""

streamlit run trading_dashboard.py \
    --server.port 8501 \
    --server.headless false \
    --browser.gatherUsageStats false \
    --theme.base dark \
    --theme.primaryColor "#26d97a" \
    --theme.backgroundColor "#0e1117" \
    --theme.secondaryBackgroundColor "#1a1d27" \
    --theme.textColor "#e0e4f0"
