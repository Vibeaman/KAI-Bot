import sys
import os
import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "modules"))

from scanner import get_klines
from config import TP_PERCENT, SL_PERCENT, SETUP_WINDOW
import ta

# ─── SETTINGS ───────────────────────────────────────────────

BACKTEST_PAIRS = ["BTCUSDT", "ETHUSDT", "SOLUSDT", "BNBUSDT", "XRPUSDT",
                  "ADAUSDT", "DOGEUSDT", "LINKUSDT", "AVAXUSDT", "LTCUSDT"]
TIMEFRAME = "60m"
CANDLES = 200

# ─── INDICATORS ─────────────────────────────────────────────

def add_indicators(df):
    df["ma50"] = df["close"].rolling(50).mean()
    df["rsi"] = ta.momentum.RSIIndicator(df["close"], window=14).rsi()
    macd = ta.trend.MACD(df["close"])
    df["macd_hist"] = macd.macd_diff()
    df["vol_avg"] = df["volume"].rolling(20).mean()
    df["vol_spike"] = df["volume"] > (df["vol_avg"] * 2)
    return df

# ─── SIGNAL DETECTION ───────────────────────────────────────

def detect_signal(df, i):
    window = df.iloc[max(0, i - SETUP_WINDOW):i + 1]
    current = df.iloc[i]

    if pd.isna(current["ma50"]) or pd.isna(current["rsi"]):
        return None

    trend = "LONG" if current["close"] > current["ma50"] else "SHORT"

    # Only LONG setups
    if trend != "LONG":
        return None

    rsi_confirm = False
    if current["rsi"] < 50:
        rsi_confirm = True

    macd_confirm = False
    if current["macd_hist"] > 0:
        macd_confirm = True

    # Only Support Bounce — best performing setup
    setup = None
    support = window["low"].min()
    if current["low"] <= support * 1.015 and current["close"] > support:
        setup = "Support Bounce"

    if not setup:
        return None

    score = 3
    if bool(current["vol_spike"]):
        score += 1
    score += 2
    if rsi_confirm:
        score += 1
    if macd_confirm:
        score += 1

    if score < 4:
        return None

    return {
        "trend": trend,
        "setup": setup,
        "score": score,
        "entry": current["close"],
        "index": i
    }

# ─── SIMULATE TRADE ─────────────────────────────────────────

def simulate_trade(df, signal):
    entry = signal["entry"]
    trend = signal["trend"]
    start = signal["index"] + 1

    tp = entry * (1 + TP_PERCENT)
    sl = entry * (1 - SL_PERCENT)

    for i in range(start, min(start + 100, len(df))):
        candle = df.iloc[i]
        if candle["high"] >= tp:
            return "WIN", i - start
        elif candle["low"] <= sl:
            return "LOSS", i - start

    return "OPEN", 100

# ─── RUN BACKTEST ───────────────────────────────────────────

def backtest_pair(symbol):
    print(f"🔍 Backtesting {symbol}...")
    df = get_klines(symbol, TIMEFRAME, limit=CANDLES)

    if df is None or len(df) < 100:
        print(f"  ⚠️ Not enough data for {symbol}")
        return []

    df = add_indicators(df)
    results = []
    last_signal_index = -10

    for i in range(30, len(df) - 1):
        if i - last_signal_index < 10:
            continue

        signal = detect_signal(df, i)
        if not signal:
            continue

        outcome, candles_held = simulate_trade(df, signal)

        results.append({
            "symbol": symbol,
            "direction": signal["trend"],
            "setup": signal["setup"],
            "score": signal["score"],
            "entry": round(signal["entry"], 4),
            "outcome": outcome,
            "candles_held": candles_held
        })

        last_signal_index = i

    return results

# ─── MAIN ───────────────────────────────────────────────────

if __name__ == "__main__":
    print("=" * 50)
    print("   KAI BACKTESTER")
    print("=" * 50)

    all_results = []

    for pair in BACKTEST_PAIRS:
        results = backtest_pair(pair)
        all_results.extend(results)

    if not all_results:
        print("\n❌ No signals found in backtest period.")
        sys.exit(0)

    df_results = pd.DataFrame(all_results)

    resolved = df_results[df_results["outcome"] != "OPEN"]
    total = len(resolved)
    wins = len(resolved[resolved["outcome"] == "WIN"])
    losses = len(resolved[resolved["outcome"] == "LOSS"])
    open_trades = len(df_results[df_results["outcome"] == "OPEN"])
    win_rate = round((wins / total) * 100, 1) if total > 0 else 0
    avg_candles = round(resolved["candles_held"].mean(), 1) if total > 0 else 0

    print("\n" + "=" * 50)
    print("   BACKTEST RESULTS")
    print("=" * 50)
    print(f"Pairs tested:     {len(BACKTEST_PAIRS)}")
    print(f"Total signals:    {len(df_results)}")
    print(f"Resolved trades:  {total}")
    print(f"Wins:             {wins}")
    print(f"Losses:           {losses}")
    print(f"Still open:       {open_trades}")
    print(f"Win rate:         {win_rate}%")
    print(f"Avg candles held: {avg_candles}h")
    print(f"TP target:        {int(TP_PERCENT * 100)}%")
    print(f"SL target:        {int(SL_PERCENT * 100)}%")

    if not resolved.empty:
        print("\n📊 Results by setup:")
        setup_stats = resolved.groupby("setup")["outcome"].value_counts().unstack(fill_value=0)
        print(setup_stats)

        print("\n📊 Results by pair:")
        pair_stats = resolved.groupby("symbol")["outcome"].value_counts().unstack(fill_value=0)
        print(pair_stats)

    output_path = os.path.join(os.path.dirname(__file__), "data", "backtest_results.csv")
    os.makedirs(os.path.dirname(output_path), exist_ok=True)
    df_results.to_csv(output_path, index=False)
    print(f"\n💾 Saved to: data/backtest_results.csv")
    print("=" * 50)