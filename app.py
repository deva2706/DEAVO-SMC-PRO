import io, time
import pandas as pd
import streamlit as st
import yfinance as yf
import plotly.graph_objects as go
from deavo_engine import analyze_smc, summarize_signal

st.set_page_config(page_title="DEAVO SMC PRO", page_icon="📈", layout="wide")
st.title("📈 DEAVO SMC PRO")
st.caption("Independent SMC research scanner • Free-data testing build • Not investment advice")

with st.sidebar:
    st.header("Scanner settings")
    timeframe = st.selectbox("Timeframe", ["5m", "15m", "30m", "60m"], index=0)
    max_stocks = st.number_input("Maximum stocks per scan", min_value=1, max_value=3000, value=50, step=25)
    min_score = st.slider("Minimum confluence score", 0, 100, 40, 5)
    st.caption("Yahoo Finance free intraday data is limited and may be delayed/incomplete. This is not a guaranteed full-market live feed.")

st.subheader("1. Choose NSE stocks")
mode = st.radio("Universe", ["Enter symbols", "Upload NSE equity CSV", "Load NSE equity list from NSE"], horizontal=True)

symbols = []
if mode == "Enter symbols":
    raw = st.text_area("NSE symbols (comma or new line separated)", "RELIANCE, HDFCBANK, INFY, TCS, SBIN")
    symbols = [x.strip().upper().replace(".NS","") for x in raw.replace("\n", ",").split(",") if x.strip()]
elif mode == "Upload NSE equity CSV":
    up = st.file_uploader("Upload NSE EQUITY_L.csv (or CSV with SYMBOL column)", type=["csv"])
    if up:
        try:
            dfu = pd.read_csv(up)
            col = next((c for c in dfu.columns if c.strip().upper() in ("SYMBOL","SYMBOLS")), None)
            if col:
                symbols = dfu[col].dropna().astype(str).str.strip().str.upper().tolist()
            else:
                st.error("CSV-ல் SYMBOL column கிடைக்கவில்லை.")
        except Exception as e:
            st.error(f"CSV படிக்க முடியவில்லை: {e}")
else:
    if st.button("Fetch NSE equity list"):
        try:
            import requests
            url = "https://nsearchives.nseindia.com/content/equities/EQUITY_L.csv"
            headers = {"User-Agent":"Mozilla/5.0", "Accept":"text/csv,*/*"}
            resp = requests.get(url, headers=headers, timeout=20)
            resp.raise_for_status()
            nse_df = pd.read_csv(io.BytesIO(resp.content))
            if "SYMBOL" not in nse_df.columns:
                raise ValueError("NSE response did not contain SYMBOL column")
            st.session_state["nse_symbols"] = nse_df["SYMBOL"].dropna().astype(str).str.strip().str.upper().tolist()
            st.success(f"{len(st.session_state['nse_symbols'])} symbols loaded. Click Scan.")
        except Exception as e:
            st.error(f"NSE list download failed: {e}. Download EQUITY_L.csv from NSE and use Upload option.")
    symbols = st.session_state.get("nse_symbols", [])

symbols = list(dict.fromkeys([s for s in symbols if s and s not in ("SYMBOL","NAN")]))
if symbols:
    st.info(f"Selected: {len(symbols)} symbols. This run will scan up to {int(max_stocks)}.")
else:
    st.info("முதலில் stock symbols அல்லது NSE CSV தேர்வு செய்யவும்.")

scan_clicked = st.button("🔍 Scan SMC", type="primary", disabled=not symbols)
if scan_clicked:
    todo = symbols[:int(max_stocks)]
    results, failures = [], []
    progress = st.progress(0)
    status = st.empty()
    for i, sym in enumerate(todo):
        ticker = sym + ".NS"
        try:
            # Yahoo Finance intraday history is a testing source, not an exchange-grade feed.
            data = yf.download(ticker, period="5d", interval=timeframe, auto_adjust=False,
                               progress=False, threads=False, timeout=15)
            if data is None or data.empty:
                failures.append({"Symbol": sym, "Reason": "No intraday candles returned"})
            else:
                if isinstance(data.columns, pd.MultiIndex):
                    data.columns = data.columns.get_level_values(0)
                data = data.rename(columns=str.title)
                required = ["Open","High","Low","Close","Volume"]
                if not all(c in data.columns for c in required):
                    failures.append({"Symbol": sym, "Reason": "Missing OHLCV columns"})
                else:
                    out = analyze_smc(data)
                    if out:
                        row = {"Symbol": sym, **summarize_signal(out)}
                        results.append(row)
        except Exception as e:
            failures.append({"Symbol": sym, "Reason": str(e)[:140]})
        progress.progress((i+1)/len(todo))
        status.write(f"Scanning {i+1}/{len(todo)} — {sym}")
        time.sleep(0.15)
    st.session_state["scan_results"] = results
    st.session_state["scan_failures"] = failures
    st.session_state["scanned_symbols"] = todo
    st.session_state["scan_tf"] = timeframe

if "scan_results" in st.session_state:
    rows = st.session_state["scan_results"]
    fails = st.session_state.get("scan_failures", [])
    scanned = st.session_state.get("scanned_symbols", [])
    st.divider()
    st.subheader("2. Scan report")
    c1,c2,c3,c4 = st.columns(4)
    c1.metric("Symbols attempted", len(scanned))
    c2.metric("Signals found", len(rows))
    c3.metric("Data failures", len(fails))
    c4.metric("Timeframe", st.session_state.get("scan_tf","—"))
    if rows:
        rdf = pd.DataFrame(rows)
        rdf = rdf[rdf["Score"] >= min_score].sort_values(["Score","Setup"], ascending=[False, True])
        st.subheader("SMC candidates")
        st.dataframe(rdf, use_container_width=True, hide_index=True)
        st.download_button("Download signals CSV", rdf.to_csv(index=False).encode(), "deavo_smc_signals.csv", "text/csv")
        chosen = st.selectbox("View chart", rdf["Symbol"].tolist())
        if chosen:
            try:
                ch = yf.download(chosen+".NS", period="5d", interval=st.session_state.get("scan_tf","5m"),
                                 auto_adjust=False, progress=False, threads=False)
                if isinstance(ch.columns, pd.MultiIndex): ch.columns = ch.columns.get_level_values(0)
                ch = ch.rename(columns=str.title).dropna()
                fig = go.Figure(data=[go.Candlestick(x=ch.index, open=ch.Open, high=ch.High, low=ch.Low, close=ch.Close, name=chosen)])
                fig.update_layout(height=520, xaxis_rangeslider_visible=False, title=f"{chosen} • {st.session_state.get('scan_tf')}")
                st.plotly_chart(fig, use_container_width=True)
            except Exception as e:
                st.warning(f"Chart load failed: {e}")
    else:
        st.warning("இந்த scan-ல் எந்த signal-மும் கிடைக்கவில்லை. இது scanner வேலை செய்யவில்லை என்று அர்த்தமில்லை; threshold/market conditions/data ஆகியவற்றைப் பார்க்கவும்.")
    if fails:
        with st.expander(f"Data failures ({len(fails)})"):
            st.dataframe(pd.DataFrame(fails), use_container_width=True, hide_index=True)
    st.caption("Signal score என்பது விதிகளின் confluence score மட்டுமே; win probability அல்ல. Live order execution இல்லை.")
