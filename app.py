import streamlit as st
import pandas as pd
import numpy as np
import ccxt
import io, base64
from datetime import datetime
from streamlit_autorefresh import st_autorefresh

st.set_page_config(page_title="🚀 Bot Trading Pro — Alertas Ativos", layout="wide")

# =================== CSS ===================
st.markdown("""
<style>
@keyframes pulse {
  0% { box-shadow: 0 0 0 0 rgba(0, 255, 0, 0.6); }
  70% { box-shadow: 0 0 20px 10px rgba(0, 255, 0, 0); }
  100% { box-shadow: 0 0 0 0 rgba(0, 255, 0, 0); }
}
.pulse-green { animation: pulse 1.5s infinite; }
.pulse-red { animation: pulse 1.5s infinite; }
</style>
""", unsafe_allow_html=True)

# =================== FUNÇÕES ===================
@st.cache_data(ttl=300)
def fetch_data(symbol, exchange_name='binance', timeframe='15m', limit=300):
    exchange = getattr(ccxt, exchange_name)({'enableRateLimit': True})
    data = exchange.fetch_ohlcv(symbol, timeframe=timeframe, limit=limit)
    df = pd.DataFrame(data, columns=['ts','open','high','low','close','volume'])
    df['ts'] = pd.to_datetime(df['ts'], unit='ms')
    df.set_index('ts', inplace=True)
    return df

def indicators(df):
    df['EMA50'] = df['close'].ewm(span=50).mean()
    df['EMA200'] = df['close'].ewm(span=200).mean()

    delta = df['close'].diff()
    gain = delta.clip(lower=0).rolling(14).mean()
    loss = -delta.clip(upper=0).rolling(14).mean()
    rs = gain / loss
    df['RSI'] = 100 - (100 / (1 + rs))
    return df

# Sons simples
sound_up_b64 = "UklGRigAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQgAAAAA"
sound_down_b64 = "UklGRigAAABXQVZFZm10IBAAAAABAAEAESsAACJWAAACABAAZGF0YQgAAAAA"

def play_sound(sound_b64):
    audio_bytes = base64.b64decode(sound_b64)
    st.audio(io.BytesIO(audio_bytes), format="audio/wav", start_time=0)

def show_signal_alert(signal, confidence, min_conf):
    color_map = {"SUBIDA 🔼": "#1db954", "DESCIDA 🔽": "#e63946", "NEUTRAL ⚪": "#6c757d"}
    pulse_class = "pulse-green" if "SUBIDA" in signal else "pulse-red" if "DESCIDA" in signal else ""
    color = color_map.get(signal)

    st.markdown(f"""
    <div class="{pulse_class}" style="background:{color};
    padding:1.3rem;border-radius:1rem;text-align:center;
    color:white;font-size:1.6rem;">
    <b>{signal}</b><br>
    Confiança: {confidence:.1f}%
    </div>
    """, unsafe_allow_html=True)

    if confidence >= min_conf:
        if "SUBIDA" in signal:
            play_sound(sound_up_b64)
        elif "DESCIDA" in signal:
            play_sound(sound_down_b64)

# =================== INTERFACE ===================
st.title("🚀 Bot Trading Pro — Alerta Visual & Sonoro")

symbol = st.sidebar.text_input("Símbolo (ex: BTC/USDT)", "BTC/USDT")
exchange_name = st.sidebar.selectbox("Exchange", ["binance", "coinbase", "kraken", "kucoin"])
timeframe = st.sidebar.selectbox("Timeframe", ["5m","15m","1h","4h","1d"])
confidence_threshold = st.sidebar.slider("🔉 Confiança mínima p/ alerta", 50, 100, 75, 1)
auto_refresh = st.sidebar.checkbox("Atualizar automaticamente", value=False)
interval = st.sidebar.number_input("Intervalo (s)", 10, 300, 60)

if auto_refresh:
    st_autorefresh(interval=interval * 1000, key="refresh")

# =================== EXECUÇÃO ===================
if st.button("Analisar mercado") or auto_refresh:
    with st.spinner("Analisando mercado com lógica profissional..."):
        df = fetch_data(symbol, exchange_name, timeframe)
        df = indicators(df)
        last = df.iloc[-1]

        last_price = last['close']

        score = 0
        if last.EMA50 > last.EMA200:
            score += 40
        if last.RSI < 40:
            score += 30
        if last_price > last.EMA50:
            score += 30

        if last.EMA50 < last.EMA200:
            score -= 40
        if last.RSI > 60:
            score -= 30
        if last_price < last.EMA50:
            score -= 30

        confidence = min(abs(score), 95)

        if score >= 50:
            signal = "SUBIDA 🔼"
            pred_price = last_price * 1.005
        elif score <= -50:
            signal = "DESCIDA 🔽"
            pred_price = last_price * 0.995
        else:
            signal = "NEUTRAL ⚪"
            pred_price = last_price

        diff = (pred_price - last_price) / last_price

        st.subheader(f"💰 Preço Atual: ${last_price:.2f}")
        st.subheader(f"📈 Preço Projetado: ${pred_price:.2f}")
        st.metric("Variação (%)", f"{diff*100:.2f}%")

        show_signal_alert(signal, confidence, confidence_threshold)
