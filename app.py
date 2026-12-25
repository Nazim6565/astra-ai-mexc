import streamlit as st
import pandas as pd
import numpy as np
import ccxt
from datetime import datetime, timezone

st.set_page_config(page_title="ASTRA AI | MEXC", page_icon="🤖", layout="wide")

st.markdown("""
<style>
.stApp {background:#080d16;color:#e8eef8}
[data-testid="stMetric"] {background:#111a28;padding:14px;border:1px solid #23334a;border-radius:12px}
div[data-testid="stDataFrame"] {border:1px solid #23334a;border-radius:10px}
h1,h2,h3 {color:#eaf2ff}
</style>
""", unsafe_allow_html=True)

st.title("🤖 ASTRA AI — MEXC EDITION")
st.caption("Canlı piyasa verisi • Teknik tarama • Sanal işlemler | İlk sürüm: gerçek emir göndermez")

@st.cache_resource
def exchange_client():
    return ccxt.mexc({"enableRateLimit": True, "options": {"defaultType": "swap"}})

@st.cache_data(ttl=45)
def get_markets():
    ex=exchange_client()
    markets=ex.load_markets()
    syms=[]
    for s,m in markets.items():
        if m.get("swap") and m.get("quote")=="USDT" and m.get("active",True):
            syms.append(s)
    return sorted(set(syms))

def indicators(df):
    close=df["close"]
    df["ema50"]=close.ewm(span=50,adjust=False).mean()
    df["ema200"]=close.ewm(span=200,adjust=False).mean()
    delta=close.diff()
    gain=delta.clip(lower=0).ewm(alpha=1/14,adjust=False).mean()
    loss=(-delta.clip(upper=0)).ewm(alpha=1/14,adjust=False).mean()
    rs=gain/loss.replace(0,np.nan)
    df["rsi"]=100-(100/(1+rs))
    ema12=close.ewm(span=12,adjust=False).mean()
    ema26=close.ewm(span=26,adjust=False).mean()
    df["macd"]=ema12-ema26
    df["signal"]=df["macd"].ewm(span=9,adjust=False).mean()
    df["vol_avg"]=df["volume"].rolling(20).mean()
    return df

def signal_for(df):
    x=df.iloc[-1]
    prev=df.iloc[-2]
    long_score=sum([x.ema50>x.ema200, x.close>x.ema50, x.macd>x.signal, 50<x.rsi<70, x.volume>x.vol_avg])
    short_score=sum([x.ema50<x.ema200, x.close<x.ema50, x.macd<x.signal, 30<x.rsi<50, x.volume>x.vol_avg])
    if long_score>=4: return "LONG",long_score
    if short_score>=4: return "SHORT",short_score
    return "BEKLE",max(long_score,short_score)

with st.sidebar:
    st.header("⚙️ Tarama ayarları")
    timeframe=st.selectbox("Zaman dilimi",["5m","15m","1h","4h"],index=2)
    scan_count=st.slider("Taranacak parite",10,100,30,10)
    quote=st.number_input("Sanal bakiye (USDT)",min_value=100.0,value=1000.0,step=100.0)
    risk=st.slider("İşlem başı risk (%)",0.25,2.0,1.0,0.25)
    refresh=st.button("🔄 Verileri yenile",use_container_width=True)

if "paper_balance" not in st.session_state: st.session_state.paper_balance=float(quote)
if "paper_trades" not in st.session_state: st.session_state.paper_trades=[]
if refresh:
    st.cache_data.clear()

try:
    symbols=get_markets()
    symbols=symbols[:scan_count]
    st.success(f"MEXC Futures piyasası bağlantısı hazır • {len(symbols)} parite seçildi")
except Exception as e:
    st.error(f"MEXC piyasa verisine bağlanılamadı: {e}")
    st.stop()

@st.cache_data(ttl=45)
def scan_symbols(symbol_list, tf):
    ex=exchange_client()
    rows=[]
    for sym in symbol_list:
        try:
            raw=ex.fetch_ohlcv(sym,timeframe=tf,limit=230)
            if not raw or len(raw)<205: continue
            df=pd.DataFrame(raw,columns=["time","open","high","low","close","volume"])
            df=indicators(df)
            side,score=signal_for(df)
            last=df.iloc[-1]
            rows.append({"Parite":sym,"Fiyat":last.close,"Sinyal":side,"Skor":f"{score}/5",
                         "RSI":round(float(last.rsi),1),"EMA50":round(float(last.ema50),6),
                         "EMA200":round(float(last.ema200),6),"Hacim":round(float(last.volume),2)})
        except Exception:
            continue
    return pd.DataFrame(rows)

with st.spinner("Pariteler taranıyor..."):
    result=scan_symbols(tuple(symbols),timeframe)

longs=int((result["Sinyal"]=="LONG").sum()) if not result.empty else 0
shorts=int((result["Sinyal"]=="SHORT").sum()) if not result.empty else 0
c1,c2,c3,c4=st.columns(4)
c1.metric("Taranan parite",len(result))
c2.metric("🟢 LONG",longs)
c3.metric("🔴 SHORT",shorts)
c4.metric("Sanal bakiye",f"{st.session_state.paper_balance:.2f} USDT")

st.subheader("📡 Piyasa tarayıcı")
if result.empty:
    st.warning("Şu anda yeterli mum verisi alınamadı. Biraz sonra yenileyin.")
else:
    filt=st.multiselect("Sinyal filtresi",["LONG","SHORT","BEKLE"],default=["LONG","SHORT","BEKLE"])
    st.dataframe(result[result["Sinyal"].isin(filt)].sort_values(["Sinyal","RSI"]),use_container_width=True,hide_index=True)

st.subheader("🧠 AI karar masası (kural tabanlı ilk sürüm)")
st.info("Agent 1 teknik göstergeleri puanlar. Agent 2 trend ve momentum koşullarını çapraz kontrol eder. Bu sürüm gerçek bir LLM çağrısı yapmaz; şeffaf teknik kurallarla çalışır.")
a,b=st.columns(2)
a.markdown("**AGENT 1 — Trend**\n\nEMA50/EMA200 ve fiyat konumu")
b.markdown("**AGENT 2 — Momentum**\n\nRSI, MACD ve hacim doğrulaması")

st.subheader("🧪 Sanal işlem kaydı")
if not result.empty:
    options=result[result["Sinyal"].isin(["LONG","SHORT"])]["Parite"].tolist()
else: options=[]
with st.form("paper_form"):
    selected=st.selectbox("Sinyalli parite",options if options else ["Sinyal bulunamadı"])
    side=st.selectbox("Yön",["LONG","SHORT"])
    entry=st.number_input("Giriş fiyatı (USDT)",min_value=0.0000001,value=1.0,format="%.8f")
    stop_pct=st.number_input("Stop mesafesi (%)",min_value=0.1,max_value=20.0,value=1.0)
    target_pct=st.number_input("Hedef mesafesi (%)",min_value=0.1,max_value=50.0,value=2.0)
    submit=st.form_submit_button("➕ Sanal işlem oluştur")
    if submit and selected!="Sinyal bulunamadı":
        st.session_state.paper_trades.append({"Zaman":datetime.now().strftime("%Y-%m-%d %H:%M:%S"),"Parite":selected,"Yön":side,"Giriş":entry,"SL %":stop_pct,"TP %":target_pct,"Durum":"AÇIK (SANAL)"})
        st.success("Sanal işlem kaydedildi. MEXC'ye emir gönderilmedi.")

if st.session_state.paper_trades:
    st.dataframe(pd.DataFrame(st.session_state.paper_trades),use_container_width=True,hide_index=True)
else: st.caption("Henüz sanal işlem yok.")

st.warning("Güvenlik: Bu sürüm API anahtarı istemez ve gerçek emir gönderemez. Sinyaller yatırım tavsiyesi değildir. Gerçek işlem entegrasyonu eklenmeden önce ayrı güvenlik, test ve kullanıcı onayı katmanı gerekir.")
st.caption("ASTRA AI • Prototype 0.1 • Market data via CCXT/MEXC")
