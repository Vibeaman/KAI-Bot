import pandas as pd
import ta
from scanner import get_klines, get_ticker
from config import TIMEFRAME_TREND, TIMEFRAME_ENTRY, MA_PERIOD, MIN_SIGNAL_SCORE, TP_PERCENT, SL_PERCENT, SETUP_WINDOW

def calculate_ma(df, period=200):
    df[f"ma{period}"] = df["close"].rolling(window=period).mean()
    return df

def calculate_rsi(df, period=14):
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=period).rsi()
    return df

def calculate_macd(df):
    macd = ta.trend.MACD(df["close"])
    df["macd"] = macd.macd()
    df["macd_signal"] = macd.macd_signal()
    df["macd_hist"] = macd.macd_diff()
    return df

def calculate_volume_spike(df, period=20):
    df["vol_avg"] = df["volume"].rolling(window=period).mean()
    df["vol_spike"] = df["volume"] > (df["vol_avg"] * 2)
    return df

def get_trend(df):
    last_close = df["close"].iloc[-1]
    last_ma = df[f"ma{MA_PERIOD}"].iloc[-1]
    if pd.isna(last_ma):
        return None
    return "LONG" if last_close > last_ma else "SHORT"

def detect_support_level(df):
    recent = df.tail(SETUP_WINDOW)
    return recent["low"].min()

def detect_resistance_level(df):
    recent = df.tail(SETUP_WINDOW)
    return recent["high"].max()

def detect_support_bounce(df):
    support = detect_support_level(df)
    last_close = df["close"].iloc[-1]
    last_low = df["low"].iloc[-1]
    if last_low <= support * 1.008 and last_close > support:
        return True, support
    return False, None

def detect_candle_patterns(df, trend):
    last = df.iloc[-1]
    prev = df.iloc[-2]
    body_last = abs(last["close"] - last["open"])
    range_last = last["high"] - last["low"]

    if trend == "LONG":
        if (prev["close"] < prev["open"] and
            last["close"] > last["open"] and
            last["close"] > prev["open"] and
            last["open"] < prev["close"]):
            return True, "Bullish Engulfing"
        lower_wick = min(last["open"], last["close"]) - last["low"]
        if range_last > 0 and lower_wick > (range_last * 0.6) and body_last < (range_last * 0.3):
            return True, "Hammer"

    return False, None

def score_signal(trend_aligned, vol_spike, setup_found, rsi_confirm, macd_confirm, candle_pattern):
    score = 0
    if trend_aligned:
        score += 3
    if vol_spike:
        score += 1
    if setup_found:
        score += 2
    if rsi_confirm:
        score += 1
    if macd_confirm:
        score += 1
    if candle_pattern:
        score += 1
    return score

def analyze_pair(symbol):
    df_4h = get_klines(symbol, TIMEFRAME_TREND, limit=250)
    if df_4h is None or len(df_4h) < MA_PERIOD:
        return None

    df_4h = calculate_ma(df_4h, MA_PERIOD)
    trend = get_trend(df_4h)
    if not trend:
        return None

    # Only LONG setups — Support Bounce only (93.8% win rate in backtest)
    if trend != "LONG":
        return None

    df_1h = get_klines(symbol, TIMEFRAME_ENTRY, limit=150)
    if df_1h is None or len(df_1h) < SETUP_WINDOW:
        return None

    df_1h = calculate_rsi(df_1h)
    df_1h = calculate_macd(df_1h)
    df_1h = calculate_volume_spike(df_1h)

    last = df_1h.iloc[-1]
    rsi = last["rsi"]
    vol_spike = last["vol_spike"]

    rsi_confirm = True if rsi < 50 else False
    macd_confirm = True if last["macd_hist"] > 0 else False
    candle_found, candle_name = detect_candle_patterns(df_1h, trend)

    # Support Bounce only
    bounce, support = detect_support_bounce(df_1h)
    if not bounce:
        return None

    setup = "Support Bounce"

    score = score_signal(
        trend_aligned=True,
        vol_spike=bool(vol_spike),
        setup_found=True,
        rsi_confirm=rsi_confirm,
        macd_confirm=macd_confirm,
        candle_pattern=candle_found
    )

    if score < MIN_SIGNAL_SCORE:
        return None

    entry = float(last["close"])
    tp = round(entry * (1 + TP_PERCENT), 6)
    sl = round(entry * (1 - SL_PERCENT), 6)

    reason = setup
    if candle_found:
        reason += f" + {candle_name}"

    return {
        "symbol": symbol,
        "direction": trend,
        "entry": entry,
        "tp": tp,
        "sl": sl,
        "score": score,
        "rsi": round(rsi, 2),
        "setup": reason,
        "vol_spike": bool(vol_spike),
        "status": "OPEN"
    }

def check_signal_outcome(signal):
    try:
        ticker = get_ticker(signal["symbol"])
        if not ticker:
            return "OPEN"

        current_price = float(ticker.get("lastPrice", 0))
        tp = signal["tp"]
        sl = signal["sl"]
        direction = signal["direction"]

        if direction == "LONG":
            if current_price >= tp:
                return "WIN"
            elif current_price <= sl:
                return "LOSS"
        elif direction == "SHORT":
            if current_price <= tp:
                return "WIN"
            elif current_price >= sl:
                return "LOSS"

        return "OPEN"

    except Exception as e:
        print(f"Error checking outcome for {signal['symbol']}: {e}")
        return "OPEN"