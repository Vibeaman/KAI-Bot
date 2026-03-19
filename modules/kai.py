from scanner import get_volatile_pairs, get_klines
from signals import analyze_pair

def calculate_win_rate(signal_history):
    """Calculate live win rate from actual signals"""
    resolved = [s for s in signal_history if s.get("status") in ["WIN", "LOSS"]]
    if len(resolved) < 3:
        return None, len(resolved)
    wins = len([s for s in resolved if s["status"] == "WIN"])
    rate = round((wins / len(resolved)) * 100, 1)
    return rate, len(resolved)

def kai_response(user_message, signal_history=[]):
    msg = user_message.lower().strip()

    if any(word in msg for word in ["/start", "kai"]):
        return (
            "Hey! I'm KAI 👋\n"
            "Your personal crypto swing trading assistant.\n\n"
            "Here's what I can do:\n"
            "📊 /analyze BTC — analyze any pair\n"
            "🔥 /pairs — show top volatile pairs today\n"
            "📡 /signals — check today's signals\n"
            "❓ /help — show all commands"
        )

    elif "/help" in msg:
        return (
            "📖 KAI Commands:\n\n"
            "/analyze [coin] — e.g. /analyze BTC\n"
            "/pairs — top volatile pairs right now\n"
            "/signals — today's trade signals\n"
            "/status — bot status\n\n"
            "Or just ask me anything about the market!"
        )

    elif "/pairs" in msg:
        return get_top_pairs_message()

    elif "/analyze" in msg:
        parts = msg.split()
        if len(parts) > 1:
            coin = parts[-1].upper().replace("/", "")
            if not coin.endswith("USDT"):
                coin = coin + "USDT"
            return analyze_pair_message(coin)
        else:
            return "Please specify a pair. Example: /analyze BTC"

    elif "/status" in msg:
        win_rate, total = calculate_win_rate(signal_history)
        if win_rate is None:
            wr_text = f"Building win rate... ({total}/3 signals needed)"
        else:
            wr_text = f"{win_rate}% ({total} signals)"
        return (
            "🟢 KAI is online and scanning markets.\n"
            f"📈 Signals sent today: {len(signal_history)}\n"
            f"🎯 Live win rate: {wr_text}\n"
            "🔍 Scanning every 2 hours for quality setups."
        )

    elif any(word in msg for word in ["signal", "trade", "setup", "today"]):
        if signal_history:
            return f"📡 I've sent {len(signal_history)} signal(s) today. Use /signals to review them."
        else:
            return "No signals yet today. I'm scanning every 2 hours for high quality setups — I'll alert you when I find one! 🔍"

    elif any(word in msg for word in ["best", "top", "hot", "volatile"]):
        return get_top_pairs_message()

    elif any(word in msg for word in ["win", "loss", "profit", "performance", "rate", "accuracy"]):
        win_rate, total = calculate_win_rate(signal_history)
        if win_rate is None:
            return (
                f"📊 Live Win Rate: Building data...\n\n"
                f"I need at least 3 resolved signals to calculate.\n"
                f"So far: {total} signal(s) resolved.\n\n"
                f"Stay tuned — I'll have real stats soon! 💪"
            )
        wins = len([s for s in signal_history if s.get("status") == "WIN"])
        losses = len([s for s in signal_history if s.get("status") == "LOSS"])
        return (
            f"📊 KAI Live Performance:\n\n"
            f"🎯 Win Rate: {win_rate}%\n"
            f"✅ Wins: {wins}\n"
            f"❌ Losses: {losses}\n"
            f"📡 Total resolved: {total}\n\n"
            f"Target: 4% TP | 2% SL per trade."
        )

    elif any(word in msg for word in ["how", "what", "why", "explain", "tell"]):
        return (
            "I scan 50 USDT pairs on MEXC every 2 hours 🔍\n\n"
            "I look for Support Bounce setups on the 1H chart, "
            "confirmed by the 4H trend, RSI and MACD.\n\n"
            "When a setup scores 6/8 or higher — I send the signal.\n"
            "Target: 4% profit | 2% stop loss.\n\n"
            "Win rate updates live as signals resolve 📈"
        )

    else:
        return (
            "I'm not sure what you mean 🤔\n"
            "Try /help to see what I can do, or ask me:\n"
            "• /analyze ETH\n"
            "• /pairs\n"
            "• Any trades today?"
        )


def get_top_pairs_message():
    try:
        pairs = get_volatile_pairs()
        if not pairs:
            return "No highly volatile pairs found right now. Market might be quiet 😴"

        msg = "🔥 Top Volatile Pairs Right Now:\n\n"
        for i, p in enumerate(pairs[:8], 1):
            emoji = "🟢" if p["change"] >= 0 else "🔴"
            msg += (
                f"{i}. {p['symbol']}\n"
                f"   Price: ${p['price']:,.4f}\n"
                f"   Change: {emoji} {p['change']}%\n"
                f"   Volatility: {p['volatility']}%\n\n"
            )
        return msg.strip()

    except Exception as e:
        return f"Error fetching pairs: {e}"


def analyze_pair_message(symbol):
    try:
        df = get_klines(symbol, "60m", limit=250)
        if df is None:
            return f"Couldn't fetch data for {symbol}. Check the pair name."

        last_close = df["close"].iloc[-1]
        ma200 = df["close"].rolling(200).mean().iloc[-1]
        high_24h = df["high"].tail(24).max()
        low_24h = df["low"].tail(24).min()
        volatility = round(((high_24h - low_24h) / low_24h) * 100, 2)

        trend = "BULLISH 🟢" if last_close > ma200 else "BEARISH 🔴"
        signal = analyze_pair(symbol)

        msg = (
            f"📊 Analysis: {symbol}\n\n"
            f"Price: ${last_close:,.4f}\n"
            f"Trend (200MA): {trend}\n"
            f"24h High: ${high_24h:,.4f}\n"
            f"24h Low: ${low_24h:,.4f}\n"
            f"Volatility: {volatility}%\n\n"
        )

        if signal:
            msg += (
                f"⚡ Active Setup: {signal['setup']}\n"
                f"Direction: {signal['direction']}\n"
                f"Entry: ${signal['entry']:,.4f}\n"
                f"TP: ${signal['tp']:,.4f}\n"
                f"SL: ${signal['sl']:,.4f}\n"
                f"Score: {signal['score']}/8\n"
                f"RSI: {signal['rsi']}"
            )
        else:
            msg += "No active setup right now. I'll alert you when one forms! 👀"

        return msg

    except Exception as e:
        return f"Error analyzing {symbol}: {e}"