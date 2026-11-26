"""
╔══════════════════════════════════════════════════════════════╗
║         TRADING INTELLIGENCE DASHBOARD — v1.0               ║
║  Stack: Streamlit · Plotly · yfinance · ta (indicadores)    ║
║  Requiere:  pip install streamlit plotly pandas numpy       ║
║             yfinance ta requests                             ║
║  Ejecutar:  streamlit run trading_dashboard.py              ║
╚══════════════════════════════════════════════════════════════╝
"""

import streamlit as st
import plotly.graph_objects as go
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
import yfinance as yf
import ta
from datetime import datetime, timedelta
import requests
import time

# ─────────────────────────────────────────────
#  CONFIGURACIÓN DE PÁGINA
# ─────────────────────────────────────────────
st.set_page_config(
    page_title="Trading Intelligence",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
#  CSS PERSONALIZADO
# ─────────────────────────────────────────────
st.markdown("""
<style>
    /* Fondo oscuro general */
    .stApp { background-color: #0e1117; }
    .main .block-container { padding-top: 1rem; padding-bottom: 1rem; }

    /* Métricas principales */
    [data-testid="metric-container"] {
        background: #1a1d27;
        border: 1px solid #2a2d3a;
        border-radius: 10px;
        padding: 14px 18px;
    }
    [data-testid="metric-container"] label { color: #7a7f9a !important; font-size: 12px; }
    [data-testid="metric-container"] [data-testid="metric-value"] { font-size: 22px; font-weight: 600; }

    /* Señal badge */
    .signal-buy {
        background: #0d2b1e; border: 1px solid #1a5c38;
        color: #26d97a; border-radius: 8px;
        padding: 12px 20px; text-align: center;
        font-size: 22px; font-weight: 700; letter-spacing: 1px;
    }
    .signal-sell {
        background: #2b0d0d; border: 1px solid #5c1a1a;
        color: #ff4c4c; border-radius: 8px;
        padding: 12px 20px; text-align: center;
        font-size: 22px; font-weight: 700; letter-spacing: 1px;
    }
    .signal-hold {
        background: #1e1e0d; border: 1px solid #4a4a1a;
        color: #f0c040; border-radius: 8px;
        padding: 12px 20px; text-align: center;
        font-size: 22px; font-weight: 700; letter-spacing: 1px;
    }

    /* Sidebar */
    [data-testid="stSidebar"] { background: #13161f; border-right: 1px solid #2a2d3a; }
    [data-testid="stSidebar"] .stSelectbox label,
    [data-testid="stSidebar"] .stSlider label { color: #9a9fba; font-size: 13px; }

    /* Tabla de activos */
    .watchlist-row {
        display: flex; align-items: center; justify-content: space-between;
        padding: 8px 12px; border-radius: 8px; margin-bottom: 4px;
        background: #1a1d27; border: 1px solid #2a2d3a;
        font-size: 13px;
    }
    .green { color: #26d97a; }
    .red   { color: #ff4c4c; }
    .muted { color: #7a7f9a; }

    /* Título */
    h1, h2, h3 { color: #e0e4f0 !important; }
    .stTabs [data-baseweb="tab"] { color: #7a7f9a; }
    .stTabs [aria-selected="true"] { color: #e0e4f0; }

    div[data-testid="stHorizontalBlock"] { gap: 12px; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
#  LISTA DE ACTIVOS DISPONIBLES
# ─────────────────────────────────────────────
ACTIVOS = {
    "Crypto": {
        "BTC-USD":  "Bitcoin",
        "ETH-USD":  "Ethereum",
        "BNB-USD":  "BNB",
        "SOL-USD":  "Solana",
        "ADA-USD":  "Cardano",
        "XRP-USD":  "Ripple",
    },
    "Acciones USA": {
        "AAPL":  "Apple",
        "MSFT":  "Microsoft",
        "GOOGL": "Google",
        "AMZN":  "Amazon",
        "TSLA":  "Tesla",
        "NVDA":  "NVIDIA",
        "META":  "Meta",
    },
    "Índices": {
        "^GSPC": "S&P 500",
        "^IXIC": "NASDAQ",
        "^DJI":  "Dow Jones",
        "^VIX":  "VIX (Miedo)",
    },
    "Forex": {
        "COP=X":  "USD/COP",
        "EURUSD=X": "EUR/USD",
        "GBPUSD=X": "GBP/USD",
    },
    "Commodities": {
        "GC=F":  "Oro",
        "CL=F":  "Petróleo WTI",
        "SI=F":  "Plata",
    },
}

PERIODOS = {
    "1 día":    ("1d",  "5m"),
    "5 días":   ("5d",  "15m"),
    "1 mes":    ("1mo", "1h"),
    "3 meses":  ("3mo", "1d"),
    "6 meses":  ("6mo", "1d"),
    "1 año":    ("1y",  "1d"),
    "2 años":   ("2y",  "1wk"),
}


# ─────────────────────────────────────────────
#  CARGA DE DATOS (con caché de 5 minutos)
# ─────────────────────────────────────────────
@st.cache_data(ttl=300)
def cargar_datos(ticker: str, periodo: str, intervalo: str) -> pd.DataFrame:
    """Descarga OHLCV desde Yahoo Finance."""
    try:
        df = yf.download(ticker, period=periodo, interval=intervalo,
                         auto_adjust=True, progress=False)
        if df.empty:
            return pd.DataFrame()
        df.columns = [c[0] if isinstance(c, tuple) else c for c in df.columns]
        df = df.dropna()
        return df
    except Exception as e:
        st.error(f"Error al cargar datos: {e}")
        return pd.DataFrame()


@st.cache_data(ttl=60)
def info_activo(ticker: str) -> dict:
    """Obtiene info básica del activo."""
    try:
        t = yf.Ticker(ticker)
        info = t.info
        return {
            "nombre":    info.get("longName", ticker),
            "precio":    info.get("currentPrice") or info.get("regularMarketPrice", 0),
            "cambio_1d": info.get("regularMarketChangePercent", 0),
            "volumen":   info.get("regularMarketVolume", 0),
            "market_cap": info.get("marketCap", 0),
            "52w_high":  info.get("fiftyTwoWeekHigh", 0),
            "52w_low":   info.get("fiftyTwoWeekLow", 0),
        }
    except Exception:
        return {}


# ─────────────────────────────────────────────
#  INDICADORES TÉCNICOS
# ─────────────────────────────────────────────
def calcular_indicadores(df: pd.DataFrame) -> pd.DataFrame:
    """Calcula RSI, MACD, Bollinger Bands, EMAs, ATR, Volumen MA."""
    if len(df) < 26:
        return df
    close = df["Close"].squeeze()
    high  = df["High"].squeeze()
    low   = df["Low"].squeeze()
    vol   = df["Volume"].squeeze()

    # — EMAs —
    df["EMA_9"]  = ta.trend.ema_indicator(close, window=9)
    df["EMA_21"] = ta.trend.ema_indicator(close, window=21)
    df["EMA_50"] = ta.trend.ema_indicator(close, window=50)

    # — RSI —
    df["RSI"] = ta.momentum.rsi(close, window=14)

    # — MACD —
    macd = ta.trend.MACD(close, window_slow=26, window_fast=12, window_sign=9)
    df["MACD"]        = macd.macd()
    df["MACD_signal"] = macd.macd_signal()
    df["MACD_hist"]   = macd.macd_diff()

    # — Bollinger Bands —
    bb = ta.volatility.BollingerBands(close, window=20, window_dev=2)
    df["BB_upper"] = bb.bollinger_hband()
    df["BB_mid"]   = bb.bollinger_mavg()
    df["BB_lower"] = bb.bollinger_lband()

    # — ATR (volatilidad) —
    df["ATR"] = ta.volatility.average_true_range(high, low, close, window=14)

    # — Volumen MA —
    df["Vol_MA"] = vol.rolling(window=20).mean()

    return df


# ─────────────────────────────────────────────
#  MOTOR DE SEÑALES
# ─────────────────────────────────────────────
def generar_señal(df: pd.DataFrame) -> dict:
    """
    Combina RSI + MACD + EMA + Bollinger para producir una señal
    con puntuación de confianza (0-100).
    """
    if df.empty or len(df) < 30:
        return {"señal": "SIN DATOS", "score": 0, "razones": [], "color": "hold"}

    last = df.iloc[-1]
    prev = df.iloc[-2]
    score = 50  # neutral base
    razones = []

    rsi   = last.get("RSI", 50)
    macd  = last.get("MACD", 0)
    msig  = last.get("MACD_signal", 0)
    macd_prev = prev.get("MACD", 0)
    msig_prev = prev.get("MACD_signal", 0)
    close = float(last["Close"])
    ema9  = last.get("EMA_9", close)
    ema21 = last.get("EMA_21", close)
    ema50 = last.get("EMA_50", close)
    bb_lo = last.get("BB_lower", close)
    bb_hi = last.get("BB_upper", close)
    vol   = float(last.get("Volume", 0))
    volma = float(last.get("Vol_MA", 1))

    # — RSI —
    if rsi < 30:
        score += 20
        razones.append(f"RSI sobrevendido ({rsi:.1f})")
    elif rsi > 70:
        score -= 20
        razones.append(f"RSI sobrecomprado ({rsi:.1f})")
    elif 40 < rsi < 60:
        razones.append(f"RSI neutral ({rsi:.1f})")

    # — MACD cruce —
    if macd_prev < msig_prev and macd > msig:
        score += 18
        razones.append("MACD cruce alcista")
    elif macd_prev > msig_prev and macd < msig:
        score -= 18
        razones.append("MACD cruce bajista")
    elif macd > msig:
        score += 8
        razones.append("MACD por encima de señal")
    else:
        score -= 8
        razones.append("MACD por debajo de señal")

    # — Tendencia EMA —
    if close > ema9 > ema21 > ema50:
        score += 15
        razones.append("Tendencia alcista fuerte (EMA 9>21>50)")
    elif close < ema9 < ema21 < ema50:
        score -= 15
        razones.append("Tendencia bajista fuerte (EMA 9<21<50)")
    elif close > ema21:
        score += 6
        razones.append("Precio sobre EMA21")
    else:
        score -= 6
        razones.append("Precio bajo EMA21")

    # — Bollinger Bands —
    if close < bb_lo:
        score += 10
        razones.append("Precio en banda inferior (posible rebote)")
    elif close > bb_hi:
        score -= 10
        razones.append("Precio en banda superior (posible corrección)")

    # — Volumen confirma movimiento —
    if vol > volma * 1.5:
        if close > float(prev["Close"]):
            score += 7
            razones.append("Volumen alto confirma alza")
        else:
            score -= 7
            razones.append("Volumen alto confirma baja")

    score = max(0, min(100, score))

    if score >= 65:
        señal, color = "COMPRAR", "buy"
    elif score <= 35:
        señal, color = "VENDER", "sell"
    else:
        señal, color = "MANTENER", "hold"

    return {"señal": señal, "score": score, "razones": razones, "color": color}


# ─────────────────────────────────────────────
#  GRÁFICA DE VELAS PRINCIPAL
# ─────────────────────────────────────────────
def grafica_velas(df: pd.DataFrame, ticker: str, mostrar_bb: bool,
                  mostrar_ema: bool) -> go.Figure:
    """Construye la figura Plotly con velas + indicadores + volumen."""
    fig = make_subplots(
        rows=3, cols=1,
        shared_xaxes=True,
        vertical_spacing=0.03,
        row_heights=[0.58, 0.22, 0.20],
        subplot_titles=("", "RSI (14)", "MACD"),
    )

    # — Velas japonesas —
    fig.add_trace(go.Candlestick(
        x=df.index,
        open=df["Open"].squeeze(),
        high=df["High"].squeeze(),
        low=df["Low"].squeeze(),
        close=df["Close"].squeeze(),
        name="OHLC",
        increasing_line_color="#26d97a",
        decreasing_line_color="#ff4c4c",
        increasing_fillcolor="#26d97a",
        decreasing_fillcolor="#ff4c4c",
        line=dict(width=1),
    ), row=1, col=1)

    # — Bollinger Bands —
    if mostrar_bb and "BB_upper" in df.columns:
        for col, name, color, dash in [
            ("BB_upper", "BB Superior", "#7a7fff", "dot"),
            ("BB_mid",   "BB Media",    "#a0a0ff", "dash"),
            ("BB_lower", "BB Inferior", "#7a7fff", "dot"),
        ]:
            fig.add_trace(go.Scatter(
                x=df.index, y=df[col].squeeze(),
                name=name, line=dict(color=color, width=1, dash=dash),
                showlegend=False,
            ), row=1, col=1)
        # Fill entre bandas
        fig.add_trace(go.Scatter(
            x=pd.concat([df.index.to_series(), df.index.to_series()[::-1]]),
            y=pd.concat([df["BB_upper"].squeeze(), df["BB_lower"].squeeze()[::-1]]),
            fill="toself", fillcolor="rgba(122,127,255,0.06)",
            line=dict(color="rgba(0,0,0,0)"), showlegend=False, name="BB fill",
        ), row=1, col=1)

    # — EMAs —
    if mostrar_ema:
        for col, color, name in [
            ("EMA_9",  "#f0a020", "EMA 9"),
            ("EMA_21", "#20c0f0", "EMA 21"),
            ("EMA_50", "#f060c0", "EMA 50"),
        ]:
            if col in df.columns:
                fig.add_trace(go.Scatter(
                    x=df.index, y=df[col].squeeze(),
                    name=name, line=dict(color=color, width=1.2),
                ), row=1, col=1)

    # — Volumen (subplot no lo usamos, lo ponemos en row1 con opacidad) —
    colors_vol = ["#26d97a" if c >= o else "#ff4c4c"
                  for c, o in zip(df["Close"].squeeze(), df["Open"].squeeze())]
    fig.add_trace(go.Bar(
        x=df.index, y=df["Volume"].squeeze(),
        name="Volumen", marker_color=colors_vol,
        marker_opacity=0.3, showlegend=False,
        yaxis="y2",
    ), row=1, col=1)

    # — RSI —
    if "RSI" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["RSI"].squeeze(),
            name="RSI", line=dict(color="#c084fc", width=1.5),
        ), row=2, col=1)
        for nivel, color in [(70, "rgba(255,76,76,0.4)"), (30, "rgba(38,217,122,0.4)")]:
            fig.add_hline(y=nivel, line_dash="dot", line_color=color,
                          row=2, col=1, line_width=1)
        fig.add_hrect(y0=30, y1=70, fillcolor="rgba(255,255,255,0.02)",
                      line_width=0, row=2, col=1)

    # — MACD —
    if "MACD" in df.columns:
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MACD"].squeeze(),
            name="MACD", line=dict(color="#60c0f0", width=1.5),
        ), row=3, col=1)
        fig.add_trace(go.Scatter(
            x=df.index, y=df["MACD_signal"].squeeze(),
            name="Señal", line=dict(color="#f06080", width=1.2),
        ), row=3, col=1)
        hist = df["MACD_hist"].squeeze()
        fig.add_trace(go.Bar(
            x=df.index, y=hist,
            name="Histograma",
            marker_color=["#26d97a" if v >= 0 else "#ff4c4c" for v in hist],
            marker_opacity=0.7,
        ), row=3, col=1)

    # — Layout —
    fig.update_layout(
        paper_bgcolor="#0e1117",
        plot_bgcolor="#0e1117",
        font=dict(color="#9a9fba", size=11),
        margin=dict(l=50, r=20, t=30, b=10),
        height=680,
        legend=dict(
            bgcolor="#1a1d27", bordercolor="#2a2d3a", borderwidth=1,
            font=dict(size=11), orientation="h",
            x=0, y=1.01, xanchor="left", yanchor="bottom",
        ),
        xaxis_rangeslider_visible=False,
        hovermode="x unified",
        hoverlabel=dict(bgcolor="#1a1d27", bordercolor="#2a2d3a",
                        font=dict(color="#e0e4f0")),
    )
    # Ejes Y
    fig.update_yaxes(
        gridcolor="#1e2130", gridwidth=0.5,
        zerolinecolor="#2a2d3a",
        tickfont=dict(size=10), showgrid=True,
    )
    # Eje X
    fig.update_xaxes(
        gridcolor="#1e2130", gridwidth=0.5,
        showspikes=True, spikecolor="#4a4f6a",
        spikethickness=1, spikedash="dot",
    )
    # Eje secundario para volumen
    fig.update_layout(
        yaxis=dict(domain=[0.42, 1.0]),
        yaxis2=dict(
            domain=[0.42, 1.0], overlaying="y",
            side="right", showgrid=False,
            tickfont=dict(size=9, color="#4a4f6a"),
            range=[0, df["Volume"].squeeze().max() * 5],
        ),
    )
    return fig


# ─────────────────────────────────────────────
#  WATCHLIST RÁPIDA
# ─────────────────────────────────────────────
@st.cache_data(ttl=120)
def watchlist_data() -> list:
    """Carga precios rápidos para la watchlist del sidebar."""
    symbols = ["BTC-USD", "ETH-USD", "AAPL", "TSLA", "^GSPC", "GC=F", "COP=X"]
    resultado = []
    for sym in symbols:
        try:
            t = yf.Ticker(sym)
            h = t.history(period="2d", interval="1d", auto_adjust=True)
            if len(h) >= 2:
                hoy   = float(h["Close"].iloc[-1])
                ayer  = float(h["Close"].iloc[-2])
                cambio = ((hoy - ayer) / ayer) * 100
                resultado.append({"sym": sym, "precio": hoy, "cambio": cambio})
        except Exception:
            pass
    return resultado


# ─────────────────────────────────────────────
#  SIDEBAR
# ─────────────────────────────────────────────
with st.sidebar:
    st.markdown("## 📊 Trading Intelligence")
    st.markdown("---")

    # Selección de categoría y activo
    categoria = st.selectbox("Categoría", list(ACTIVOS.keys()))
    activos_cat = ACTIVOS[categoria]
    ticker_nombre = st.selectbox(
        "Activo",
        list(activos_cat.keys()),
        format_func=lambda k: f"{activos_cat[k]} ({k})",
    )

    periodo_nombre = st.selectbox("Período", list(PERIODOS.keys()), index=2)
    periodo, intervalo = PERIODOS[periodo_nombre]

    st.markdown("---")
    st.markdown("**Indicadores**")
    mostrar_bb  = st.toggle("Bollinger Bands", value=True)
    mostrar_ema = st.toggle("EMAs (9/21/50)",  value=True)

    st.markdown("---")
    st.markdown("**Watchlist rápida**")
    wl = watchlist_data()
    for item in wl:
        sym    = item["sym"]
        precio = item["precio"]
        cambio = item["cambio"]
        color  = "green" if cambio >= 0 else "red"
        signo  = "+" if cambio >= 0 else ""
        fmt    = f"${precio:,.2f}" if precio > 1 else f"${precio:.6f}"
        st.markdown(
            f'<div class="watchlist-row">'
            f'<span style="color:#c0c4d8;font-weight:500">{sym}</span>'
            f'<span><span style="color:#7a7f9a;margin-right:8px">{fmt}</span>'
            f'<span class="{color}">{signo}{cambio:.2f}%</span></span>'
            f'</div>',
            unsafe_allow_html=True,
        )

    st.markdown("---")
    if st.button("🔄 Actualizar datos", use_container_width=True):
        st.cache_data.clear()
        st.rerun()

    st.markdown(
        '<p style="color:#4a4f6a;font-size:11px;margin-top:8px">'
        f'Última actualización: {datetime.now().strftime("%H:%M:%S")}</p>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────
#  CARGA PRINCIPAL
# ─────────────────────────────────────────────
df_raw = cargar_datos(ticker_nombre, periodo, intervalo)

if df_raw.empty:
    st.error(f"No se pudieron cargar datos para {ticker_nombre}. Verifica tu conexión.")
    st.stop()

df = calcular_indicadores(df_raw.copy())
señal = generar_señal(df)
info  = info_activo(ticker_nombre)

precio_actual = float(df["Close"].squeeze().iloc[-1])
precio_ayer   = float(df["Close"].squeeze().iloc[-2]) if len(df) > 1 else precio_actual
cambio_pct    = ((precio_actual - precio_ayer) / precio_ayer) * 100
nombre_activo = activos_cat.get(ticker_nombre, ticker_nombre)


# ─────────────────────────────────────────────
#  CABECERA
# ─────────────────────────────────────────────
col_title, col_signal = st.columns([3, 1])
with col_title:
    signo = "▲" if cambio_pct >= 0 else "▼"
    color_cambio = "#26d97a" if cambio_pct >= 0 else "#ff4c4c"
    st.markdown(
        f"<h2 style='margin:0;padding:0;color:#e0e4f0'>{nombre_activo} "
        f"<span style='font-size:16px;color:#7a7f9a'>({ticker_nombre})</span></h2>"
        f"<div style='font-size:28px;font-weight:700;color:#e0e4f0'>"
        f"${precio_actual:,.4f} "
        f"<span style='font-size:18px;color:{color_cambio}'>"
        f"{signo} {abs(cambio_pct):.2f}%</span></div>",
        unsafe_allow_html=True,
    )

with col_signal:
    css_class = f"signal-{señal['color']}"
    st.markdown(
        f'<div class="{css_class}">'
        f'{señal["señal"]}<br>'
        f'<span style="font-size:13px;font-weight:400;opacity:0.8">'
        f'Confianza: {señal["score"]:.0f}/100</span>'
        f'</div>',
        unsafe_allow_html=True,
    )


# ─────────────────────────────────────────────
#  MÉTRICAS
# ─────────────────────────────────────────────
st.markdown("<div style='height:12px'></div>", unsafe_allow_html=True)
m1, m2, m3, m4, m5, m6 = st.columns(6)

rsi_val   = float(df["RSI"].squeeze().iloc[-1]) if "RSI" in df.columns else 0
atr_val   = float(df["ATR"].squeeze().iloc[-1]) if "ATR" in df.columns else 0
macd_val  = float(df["MACD"].squeeze().iloc[-1]) if "MACD" in df.columns else 0
ema21_val = float(df["EMA_21"].squeeze().iloc[-1]) if "EMA_21" in df.columns else 0
vol_act   = float(df["Volume"].squeeze().iloc[-1])
volma_val = float(df["Vol_MA"].squeeze().iloc[-1]) if "Vol_MA" in df.columns else 1
vol_ratio = vol_act / volma_val if volma_val > 0 else 1

high_periodo = float(df["High"].squeeze().max())
low_periodo  = float(df["Low"].squeeze().min())

m1.metric("RSI (14)",       f"{rsi_val:.1f}",
          "sobrevendido" if rsi_val < 30 else "sobrecomprado" if rsi_val > 70 else "neutral")
m2.metric("MACD",           f"{macd_val:.4f}")
m3.metric("EMA 21",         f"${ema21_val:,.2f}")
m4.metric("ATR (volat.)",   f"${atr_val:.4f}")
m5.metric("Vol / MA Vol",   f"{vol_ratio:.1f}x",
          "alto" if vol_ratio > 1.5 else "normal")
m6.metric(f"Rango {periodo_nombre}",
          f"${high_periodo:,.2f}",
          f"Low: ${low_periodo:,.2f}")


# ─────────────────────────────────────────────
#  TABS
# ─────────────────────────────────────────────
tab1, tab2, tab3 = st.tabs(["📈 Velas + Indicadores", "🔍 Análisis de señal", "📋 Datos OHLCV"])

with tab1:
    fig = grafica_velas(df, ticker_nombre, mostrar_bb, mostrar_ema)
    st.plotly_chart(fig, use_container_width=True, config={"displaylogo": False})

with tab2:
    st.markdown("### Razones de la señal")

    # Barra de confianza
    score = señal["score"]
    color_bar = "#26d97a" if score >= 65 else "#ff4c4c" if score <= 35 else "#f0c040"
    st.markdown(
        f"<div style='background:#1a1d27;border-radius:8px;padding:16px 20px;margin-bottom:16px'>"
        f"<div style='color:#9a9fba;font-size:12px;margin-bottom:8px'>Score de señal</div>"
        f"<div style='background:#0e1117;border-radius:6px;height:12px;overflow:hidden'>"
        f"<div style='background:{color_bar};width:{score}%;height:100%;border-radius:6px;"
        f"transition:width 0.5s'></div></div>"
        f"<div style='color:{color_bar};font-size:20px;font-weight:700;margin-top:8px'>"
        f"{score:.0f} / 100 — {señal['señal']}</div>"
        f"</div>",
        unsafe_allow_html=True,
    )

    # Lista de razones
    for r in señal["razones"]:
        alcista = any(w in r.lower() for w in ["alcista", "sobrevendido", "rebote", "encima", "alto confirma alza", "superior"])
        bajista = any(w in r.lower() for w in ["bajista", "sobrecomprado", "corrección", "bajo", "alto confirma baja"])
        if alcista:
            emoji, color = "▲", "#26d97a"
        elif bajista:
            emoji, color = "▼", "#ff4c4c"
        else:
            emoji, color = "◆", "#f0c040"
        st.markdown(
            f"<div style='padding:8px 14px;border-radius:6px;margin-bottom:6px;"
            f"background:#1a1d27;border-left:3px solid {color}'>"
            f"<span style='color:{color}'>{emoji}</span> "
            f"<span style='color:#c0c4d8;font-size:13px'>{r}</span></div>",
            unsafe_allow_html=True,
        )

    # Niveles clave
    st.markdown("### Niveles clave actuales")
    c1, c2, c3 = st.columns(3)
    with c1:
        bb_lo = float(df["BB_lower"].squeeze().iloc[-1]) if "BB_lower" in df.columns else 0
        st.metric("Soporte (BB inferior)", f"${bb_lo:,.4f}")
    with c2:
        bb_mid = float(df["BB_mid"].squeeze().iloc[-1]) if "BB_mid" in df.columns else 0
        st.metric("Media (BB media / SMA20)", f"${bb_mid:,.4f}")
    with c3:
        bb_hi = float(df["BB_upper"].squeeze().iloc[-1]) if "BB_upper" in df.columns else 0
        st.metric("Resistencia (BB superior)", f"${bb_hi:,.4f}")

    st.info(
        "⚠️ Esta señal es **informativa** y se basa en indicadores técnicos. "
        "No constituye asesoría financiera. Siempre gestiona tu riesgo con stop-loss.",
        icon="ℹ️",
    )

with tab3:
    st.markdown("### Últimas 50 velas")
    df_display = df[["Open", "High", "Low", "Close", "Volume"]].tail(50).copy()
    df_display = df_display.sort_index(ascending=False)
    df_display.index = df_display.index.strftime("%Y-%m-%d %H:%M")
    df_display.columns = ["Apertura", "Máximo", "Mínimo", "Cierre", "Volumen"]
    for col in ["Apertura", "Máximo", "Mínimo", "Cierre"]:
        df_display[col] = df_display[col].apply(lambda x: f"${float(x):,.4f}")
    df_display["Volumen"] = df_display["Volumen"].apply(
        lambda x: f"{float(x):,.0f}"
    )
    st.dataframe(df_display, use_container_width=True, height=420)

    # Estadísticas del período
    st.markdown("### Estadísticas del período seleccionado")
    close_s = df["Close"].squeeze()
    retornos = close_s.pct_change().dropna()
    s1, s2, s3, s4 = st.columns(4)
    s1.metric("Retorno total",     f"{((close_s.iloc[-1]/close_s.iloc[0])-1)*100:.2f}%")
    s2.metric("Volatilidad anual", f"{retornos.std() * np.sqrt(252) * 100:.1f}%")
    s3.metric("Máx. drawdown",
              f"{((close_s / close_s.cummax()) - 1).min() * 100:.2f}%")
    s4.metric("Velas totales",     f"{len(df):,}")


# ─────────────────────────────────────────────
#  FOOTER
# ─────────────────────────────────────────────
st.markdown("---")
st.markdown(
    '<p style="color:#4a4f6a;font-size:11px;text-align:center">'
    "Trading Intelligence Dashboard v1.0 · Datos: Yahoo Finance · "
    "Actualización automática cada 5 min · Solo para uso informativo</p>",
    unsafe_allow_html=True,
)
