import streamlit as st
import yfinance as yf
import pandas as pd
import numpy as np
import warnings

warnings.filterwarnings("ignore")

st.set_page_config(page_title="Custom Probability & Risk Screener", layout="wide")

# --- टॉप हेडर और इंडेक्स बार ---
st.markdown("## Custom Stock Probability & Risk Screener")
st.caption("आपका कस्टम टूल: Nifty 50 / 100 / 200 / 500 चयन, प्रोबेबिलिटी, 100 में रेटिंग, स्टॉक रिस्क, रिस्क-रिवॉर्ड रेश्यो और CSV डाउनलोड")

NIFTY_50 = [
    "RELIANCE.NS", "TCS.NS", "HDFCBANK.NS", "ICICIBANK.NS", "INFY.NS",
    "BHARTIARTL.NS", "SBIN.NS", "LICI.NS", "ITC.NS", "HINDUNILVR.NS",
    "LT.NS", "BAJFINANCE.NS", "HCLTECH.NS", "MARUTI.NS", "SUNPHARMA.NS",
    "ADANIENT.NS", "KOTAKBANK.NS", "TITAN.NS", "ONGC.NS", "NTPC.NS"
]

EXTRA_NIFTY_100 = [
    "AXISBANK.NS", "ULTRACEMCO.NS", "WIPRO.NS", "POWERGRID.NS", "NESTLEIND.NS",
    "M&M.NS", "JSWSTEEL.NS", "TATASTEEL.NS", "ADANIPORTS.NS", "COALINDIA.NS",
    "ASIANPAINT.NS", "BAJAJFINSV.NS", "TECHM.NS", "HINDALCO.NS", "INDUSINDBK.NS"
]

EXTRA_NIFTY_200 = [
    "BANKBARODA.NS", "PNB.NS", "TVSMOTOR.NS", "PIDILITIND.NS", "SIEMENS.NS",
    "ABB.NS", "HAL.NS", "BEL.NS", "IRCTC.NS", "ZOMATO.NS",
    "DABUR.NS", "GODREJCP.NS", "HAVELLS.NS", "DLF.NS", "TRENT.NS"
]

EXTRA_NIFTY_500 = [
    "APOLLOHOSP.NS", "CIPLA.NS", "DRREDDY.NS", "DIVISLAB.NS", "EICHERMOT.NS",
    "HEROMOTOCO.NS", "GRASIM.NS", "BRITANNIA.NS", "SBILIFE.NS", "HDFCLIFE.NS"
]

INDEX_UNIVERSES = {
    "Nifty 50": NIFTY_50,
    "Nifty 100": NIFTY_50 + EXTRA_NIFTY_100,
    "Nifty 200": NIFTY_50 + EXTRA_NIFTY_100 + EXTRA_NIFTY_200,
    "Nifty 500": NIFTY_50 + EXTRA_NIFTY_100 + EXTRA_NIFTY_200 + EXTRA_NIFTY_500,
}

INDEX_PLAYBOOK = {
    "Nifty 50": "लिक्विडिटी सबसे ज़्यादा और चाल अपेक्षाकृत स्थिर रहती है। यहाँ ब्रेकआउट/मोमेंटम सेटअप में 1.5x ATR स्टॉप-लॉस और 1% कैपिटल रिस्क के साथ पोज़िशन साइज़िंग साफ़ रहती है।",
    "Nifty 100": "लार्ज-कैप स्टॉक्स के साथ मजबूत मोमेंटम मिलता है। वॉल्यूम सर्ज (1.3x+) और साफ ट्रेंड वाले स्टॉक्स को प्राथमिकता दें तथा 1% रिस्क सीमा न तोड़ें।",
    "Nifty 200": "मिड-लार्ज स्टॉक्स में चाल तेज़ हो सकती है पर गैप-डाउन का खतरा भी रहता है। थोड़ा चौड़ा स्टॉप-लॉस (1.75x ATR) और कड़े सैंपल/रिस्क नियम रखें。",
    "Nifty 500": "ब्रॉडर मार्केट में वॉलेटिलिटी ज़्यादा होती है। कम लिक्विड या अनियमित स्टॉक्स से बचें, ऊंची प्रोबेबिलिटी रेटिंग देखें और प्रति ट्रेड रिस्क 1% पर सीमित रखें।"
}

if "active_index" not in st.session_state:
    st.session_state.active_index = "Nifty 50"

# --- इंडेक्स स्विचर बटन ---
st.markdown("### इंडेक्स चुनें")
cols = st.columns(4)
for idx, idx_name in enumerate(INDEX_UNIVERSES.keys()):
    if cols[idx].button(
        f"{idx_name}",
        use_container_width=True,
        type="primary" if st.session_state.active_index == idx_name else "secondary"
    ):
        st.session_state.active_index = idx_name

current_index = st.session_state.active_index
st.info(f"**{current_index} में कैसे ट्रेड करें:** {INDEX_PLAYBOOK[current_index]}")

# --- साइडबार: 1% रिस्क रूल और इंडिकेटर फ़िल्टर ---
st.sidebar.header("रिस्क और फ़िल्टर पैनल")
capital = st.sidebar.number_input("कुल पूंजी (₹)", min_value=10000, value=100000, step=10000)
risk_pct = st.sidebar.slider("अधिकतम रिस्क प्रति ट्रेड (%)", min_value=0.25, max_value=2.0, value=1.0, step=0.25) / 100.0
min_samples = st.sidebar.slider("न्यूनतम ऐतिहासिक सैंपल", min_value=5, max_value=50, value=15, step=5)
atr_mult = st.sidebar.slider("स्टॉप-लॉस ATR गुणक", min_value=1.0, max_value=3.0, value=1.5, step=0.25)

uploaded_csv = st.sidebar.file_uploader("अपनी Symbol CSV अपलोड करें ('Symbol' कॉलम)", type=["csv"])

st.sidebar.subheader("इंडिकेटर फ़िल्टर")
f_trend = st.sidebar.checkbox("Trend (Close > 200 EMA & 20 > 50 EMA)", value=True)
f_rsi = st.sidebar.checkbox("RSI Momentum (55 से 70)", value=True)
f_vol = st.sidebar.checkbox("Volume Surge (1.3x+)", value=True)
f_bull = st.sidebar.checkbox("Bullish Close (Close > Open)", value=True)

# --- स्टॉक लिस्ट सिलेक्शन ---
base_symbols = INDEX_UNIVERSES[current_index]
if uploaded_csv is not None:
    up_df = pd.read_csv(uploaded_csv)
    if "Symbol" in up_df.columns:
        base_symbols = [
            s.strip() if str(s).strip().endswith(".NS") else f"{str(s).strip()}.NS"
            for s in up_df["Symbol"].dropna().unique()
        ]

stock_options = [s.replace(".NS", "") for s in base_symbols]
chosen_stocks = st.multiselect(
    f"{current_index} की स्टॉक लिस्ट (सभी {len(stock_options)} स्टॉक्स देखने के लिए खाली छोड़ें)",
    options=stock_options,
    default=[]
)
target_symbols = [f"{s}.NS" for s in chosen_stocks] if chosen_stocks else base_symbols

def calc_rsi(series, period=14):
    delta = series.diff()
    gain = delta.where(delta > 0, 0.0).rolling(period).mean()
    loss = (-delta.where(delta < 0, 0.0)).rolling(period).mean()
    rs = gain / loss
    return 100 - (100 / (1 + rs))

def calc_rating_100(prob_pct, rr_val, samples, passed_cnt, total_cnt):
    prob_pts = (prob_pct / 100.0) * 65.0
    rr_pts = min(rr_val / 2.0, 1.0) * 15.0
    sample_pts = min(samples / 40.0, 1.0) * 10.0
    filter_pts = (passed_cnt / max(total_cnt, 1)) * 10.0
    return round(min(max(prob_pts + rr_pts + sample_pts + filter_pts, 0.0), 100.0), 1)

@st.cache_data(ttl=3600)
def run_screener(symbols, total_cap, max_risk_frac, min_occ, sl_factor, u_trend, u_rsi, u_vol, u_bull):
    total_filters = sum([u_trend, u_rsi, u_vol, u_bull])
    if total_filters == 0:
        return pd.DataFrame()

    output = []
    for sym in symbols:
        df = yf.download(sym, period="5y", interval="1d", progress=False)
        if df.empty or len(df) < 250:
            continue
        if isinstance(df.columns, pd.MultiIndex):
            df.columns = df.columns.get_level_values(0)

        df["EMA_20"] = df["Close"].ewm(span=20, adjust=False).mean()
        df["EMA_50"] = df["Close"].ewm(span=50, adjust=False).mean()
        df["EMA_200"] = df["Close"].ewm(span=200, adjust=False).mean()
        df["RSI"] = calc_rsi(df["Close"], 14)
        df["Vol_Ratio"] = df["Volume"] / df["Volume"].rolling(20).mean()
        df["ATR_14"] = (df["High"] - df["Low"]).rolling(14).mean()

        cond_trend = (df["Close"] > df["EMA_200"]) & (df["EMA_20"] > df["EMA_50"])
        cond_rsi = (df["RSI"] >= 55) & (df["RSI"] <= 70)
        cond_vol = df["Vol_Ratio"] >= 1.3
        cond_bull = df["Close"] > df["Open"]

        mask = pd.Series(True, index=df.index)
        if u_trend:
            mask &= cond_trend
        if u_rsi:
            mask &= cond_rsi
        if u_vol:
            mask &= cond_vol
        if u_bull:
            mask &= cond_bull

        df["Signal"] = mask
        df["Next_Ret"] = (df["Close"].shift(-1) - df["Close"]) / df["Close"]

        hist = df.iloc[:-1][df.iloc[:-1]["Signal"]]
        if len(hist) < min_occ:
            continue

        wins = hist[hist["Next_Ret"] > 0]["Next_Ret"]
        losses = hist[hist["Next_Ret"] <= 0]["Next_Ret"]

        prob_pct = float((len(wins) / len(hist)) * 100)
        avg_win = float(wins.mean()) if len(wins) > 0 else 0.0
        avg_loss = abs(float(losses.mean())) if len(losses) > 0 else 0.005
        rr_ratio = round(avg_win / max(avg_loss, 0.0001), 2)

        latest = df.iloc[-1]
        t_ok = bool(latest["Close"] > latest["EMA_200"] and latest["EMA_20"] > latest["EMA_50"])
        r_ok = bool(55 <= latest["RSI"] <= 70)
        v_ok = bool(latest["Vol_Ratio"] >= 1.3)
        b_ok = bool(latest["Close"] > latest["Open"])

        passed_cnt = sum([u_trend and t_ok, u_rsi and r_ok, u_vol and v_ok, u_bull and b_ok])
        rating_100 = calc_rating_100(prob_pct, rr_ratio, len(hist), passed_cnt, total_filters)

        ltp = float(latest["Close"])
        atr = float(latest["ATR_14"]) if pd.notna(latest["ATR_14"]) and latest["ATR_14"] > 0 else ltp * 0.02
        sl = round(ltp - (sl_factor * atr), 2)
        risk_per_share = round(max(ltp - sl, 0.01), 2)
        stock_risk_pct = round((risk_per_share / ltp) * 100, 2)

        max_risk_rs = total_cap * max_risk_frac
        qty = int(max_risk_rs // risk_per_share)
        risk_in_trade_rs = round(qty * risk_per_share, 2)
        target_est = round(ltp + (risk_per_share * max(rr_ratio, 1.5)), 2)

        output.append({
            "Stock": sym.replace(".NS", ""),
            "Index": current_index,
            "Rating_Out_Of_100": rating_100,
            "Probability_%": round(prob_pct, 2),
            "Risk_Reward_Ratio": f"1 : {rr_ratio}",
            "Stock_Risk_%": stock_risk_pct,
            "Risk_Per_Share_₹": risk_per_share,
            "Trade_Risk_₹": risk_in_trade_rs,
            "Max_Qty": qty,
            "Close_₹": round(ltp, 2),
            "Stop_Loss_₹": sl,
            "Target_Est_₹": target_est,
            "Samples": int(len(hist))
        })

    if not output:
        return pd.DataFrame()
    return pd.DataFrame(output).sort_values(
        by=["Rating_Out_Of_100", "Probability_%"], ascending=[False, False]
    ).reset_index(drop=True)

# --- स्कैन बटन और रिज़ल्ट टेबल + CSV डाउनलोड ---
if st.button("स्कैन चलाएं", type="primary"):
    with st.spinner(f"{current_index} का डेटा और प्रोबेबिलिटी स्कैन चल रहा है..."):
        res_df = run_screener(
            tuple(target_symbols),
            capital,
            risk_pct,
            min_samples,
            atr_mult,
            f_trend,
            f_rsi,
            f_vol,
            f_bull
        )

    if res_df.empty:
        st.warning("इन फ़िल्टर और सैंपल सीमा पर कोई स्टॉक नहीं मिला। साइडबार से सैंपल या फ़िल्टर बदलकर देखें।")
    else:
        top_row = res_df.iloc[0]
        m1, m2, m3, m4 = st.columns(4)
        m1.metric("सबसे ऊंची रेटिंग", top_row["Stock"], f"{top_row['Rating_Out_Of_100']} / 100")
        m2.metric("प्रोबेबिलिटी", f"{top_row['Probability_%']}%", f"सैंपल: {top_row['Samples']}")
        m3.metric("रिस्क-रिवॉर्ड रेश्यो", top_row["Risk_Reward_Ratio"], f"टारगेट: ₹{top_row['Target_Est_₹']}")
        m4.metric("स्टॉक में रिस्क", f"{top_row['Trade_Risk_₹']}", f"{top_row['Stock_Risk_%']}% / शेयर | Qty: {top_row['Max_Qty']}")

        st.markdown("### स्कैनर परिणाम")
        st.dataframe(res_df, use_container_width=True)

        csv_bytes = res_df.to_csv(index=False).encode("utf-8")
        st.download_button(
            label="रिपोर्ट CSV डाउनलोड करें",
            data=csv_bytes,
            file_name=f"{current_index.lower().replace(' ', '_')}_custom_screener.csv",
            mime="text/csv"
        )