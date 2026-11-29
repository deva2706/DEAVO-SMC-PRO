import numpy as np
import pandas as pd

def _swing_points(df, left=3, right=3):
    highs, lows = [], []
    h = df["High"].to_numpy(dtype=float)
    l = df["Low"].to_numpy(dtype=float)
    for i in range(left, len(df)-right):
        if h[i] == np.max(h[i-left:i+right+1]):
            highs.append((i, h[i]))
        if l[i] == np.min(l[i-left:i+right+1]):
            lows.append((i, l[i]))
    return highs, lows

def analyze_smc(raw):
    df = raw.copy().dropna(subset=["Open","High","Low","Close"])
    if len(df) < 40:
        return None
    for c in ["Open","High","Low","Close"]:
        df[c] = pd.to_numeric(df[c], errors="coerce")
    df = df.dropna()
    if len(df) < 40:
        return None

    sh, sl = _swing_points(df)
    last = df.iloc[-1]
    prev = df.iloc[-2]
    close = float(last.Close)
    score, tags = 0, []
    structure = "Range / no confirmed break"
    last_high = sh[-1][1] if sh else None
    last_low = sl[-1][1] if sl else None

    # Confirmed close beyond the latest confirmed swing.
    if last_high is not None and close > last_high:
        structure = "Bullish BOS"
        score += 25; tags.append("Bullish BOS")
    elif last_low is not None and close < last_low:
        structure = "Bearish BOS"
        score += 25; tags.append("Bearish BOS")

    # Liquidity sweep: wick through recent swing, close back inside.
    sweep = "None"
    if last_high is not None and float(last.High) > last_high and close < last_high:
        sweep = "BSL sweep"; score += 20; tags.append("BSL sweep")
    elif last_low is not None and float(last.Low) < last_low and close > last_low:
        sweep = "SSL sweep"; score += 20; tags.append("SSL sweep")

    # Three-candle FVG using non-overlap of candle 1 and candle 3.
    fvg = "None"
    if float(last.Low) > float(df.iloc[-3].High):
        fvg = "Bullish FVG"; score += 15; tags.append("Bullish FVG")
    elif float(last.High) < float(df.iloc[-3].Low):
        fvg = "Bearish FVG"; score += 15; tags.append("Bearish FVG")

    # Approximate OB proxy: last opposite candle before a recent impulse.
    ob = "None"
    recent = df.iloc[-8:-1]
    if len(recent) >= 3:
        bull_impulse = close > float(recent.High.max()) and close > float(last.Open)
        bear_impulse = close < float(recent.Low.min()) and close < float(last.Open)
        if bull_impulse:
            opposite = recent[recent.Close < recent.Open]
            if not opposite.empty:
                ob = "Bullish OB proxy"; score += 15; tags.append(ob)
        elif bear_impulse:
            opposite = recent[recent.Close > recent.Open]
            if not opposite.empty:
                ob = "Bearish OB proxy"; score += 15; tags.append(ob)

    # Volume expansion relative to recent average.
    vol = float(last.get("Volume", 0) or 0)
    vavg = float(df["Volume"].tail(21).iloc[:-1].mean()) if "Volume" in df and len(df) > 21 else 0
    volume = "Normal"
    if vavg > 0 and vol > 1.5 * vavg:
        volume = "Above 1.5x average"; score += 10; tags.append("Volume expansion")

    # VWAP approximation over loaded candles; reset is not guaranteed to be session-aware.
    vwap = None
    if "Volume" in df and df["Volume"].sum() > 0:
        typical = (df.High + df.Low + df.Close) / 3
        vwap = float((typical * df.Volume).sum() / df.Volume.sum())
        if close > vwap:
            tags.append("Above period VWAP")
        else:
            tags.append("Below period VWAP")

    direction = "Bullish" if any(x.startswith("Bullish") or x == "SSL sweep" for x in tags) else (
        "Bearish" if any(x.startswith("Bearish") or x == "BSL sweep" for x in tags) else "Neutral")
    return {
        "close": close, "score": min(score,100), "direction": direction,
        "structure": structure, "liquidity": sweep, "fvg": fvg, "order_block": ob,
        "volume": volume, "vwap": vwap, "tags": tags
    }

def summarize_signal(x):
    setup = " + ".join(x["tags"]) if x["tags"] else "No confluence"
    return {
        "Price": round(x["close"],2), "Direction": x["direction"],
        "Score": x["score"], "Structure": x["structure"],
        "Liquidity": x["liquidity"], "FVG": x["fvg"],
        "Order Block": x["order_block"], "Volume": x["volume"],
        "Setup": setup
    }
