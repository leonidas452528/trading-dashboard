# Trading Intelligence Dashboard

Dashboard interactivo en **Streamlit** para analizar acciones y criptomonedas: precios históricos de Yahoo Finance, indicadores técnicos y señales de compra y venta.

## Funciones
- Descarga de precios con `yfinance` (acciones, ETFs y cripto).
- Indicadores técnicos con la librería `ta`: medias móviles, RSI, MACD, Bandas de Bollinger y volumen.
- Gráficos de velas interactivos con Plotly (subgráficos sincronizados).
- Señales combinadas a partir de los indicadores.

## Cómo correrlo
```bash
pip install -r requirements.txt
streamlit run trading_dashboard.py
```
o `bash instalar_y_correr.sh`, que crea el entorno virtual, instala y abre el dashboard.

**Tecnologías:** Python, Streamlit, pandas, NumPy, Plotly, yfinance, ta.

> Proyecto educativo; no es asesoría financiera.
