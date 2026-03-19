import json
import os
from datetime import date
from telegram import Update
from telegram.ext import (
    ApplicationBuilder, CommandHandler, MessageHandler,
    filters, ContextTypes
)
from kai import kai_response
from signals import analyze_pair, check_signal_outcome
from scanner import get_volatile_pairs
from charts import generate_chart
from config import TELEGRAM_TOKEN, SCAN_INTERVAL, MAX_DAILY_LOSSES

# ─── DATA FILES ─────────────────────────────────────────────

DATA_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "trades.json")
CHATS_FILE = os.path.join(os.path.dirname(__file__), "..", "data", "chats.json")

# ─── CHAT MANAGEMENT ────────────────────────────────────────

def load_chats():
    os.makedirs(os.path.dirname(CHATS_FILE), exist_ok=True)
    if os.path.exists(CHATS_FILE):
        try:
            with open(CHATS_FILE, "r") as f:
                return json.load(f)
        except Exception:
            return []
    return []

def save_chats(chats):
    try:
        os.makedirs(os.path.dirname(CHATS_FILE), exist_ok=True)
        with open(CHATS_FILE, "w") as f:
            json.dump(chats, f, indent=2)
    except Exception as e:
        print(f"Error saving chats: {e}")

def register_chat(chat_id, title=None):
    chats = load_chats()
    ids = [c["id"] for c in chats]
    if chat_id not in ids:
        chats.append({"id": chat_id, "title": title or str(chat_id)})
        save_chats(chats)
        print(f"✅ New chat registered: {title or chat_id}")

# ─── TRADE DATA ─────────────────────────────────────────────

def load_data():
    os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
    today = str(date.today())
    if os.path.exists(DATA_FILE):
        try:
            with open(DATA_FILE, "r") as f:
                data = json.load(f)
            if data.get("date") != today:
                return fresh_data(today)
            return data
        except Exception:
            return fresh_data(today)
    return fresh_data(today)

def fresh_data(today):
    return {"date": today, "signals": [], "wins": 0, "losses": 0}

def save_data(data):
    try:
        os.makedirs(os.path.dirname(DATA_FILE), exist_ok=True)
        with open(DATA_FILE, "w") as f:
            json.dump(data, f, indent=2)
    except Exception as e:
        print(f"Error saving data: {e}")

trade_data = load_data()
print(f"📂 Loaded data for {trade_data['date']}")
print(f"   Signals: {len(trade_data['signals'])} | Wins: {trade_data['wins']} | Losses: {trade_data['losses']}")
print(f"📢 Registered chats: {len(load_chats())}")

# ─── BROADCAST ──────────────────────────────────────────────

async def broadcast(bot, message):
    chats = load_chats()
    for chat in chats:
        try:
            await bot.send_message(chat_id=chat["id"], text=message)
        except Exception as e:
            print(f"Failed to send to {chat['title']}: {e}")

async def broadcast_photo(bot, photo_path):
    chats = load_chats()
    for chat in chats:
        try:
            with open(photo_path, "rb") as photo:
                await bot.send_photo(chat_id=chat["id"], photo=photo)
        except Exception as e:
            print(f"Failed to send photo to {chat['title']}: {e}")

# ─── COMMAND HANDLERS ───────────────────────────────────────

async def start(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    register_chat(chat.id, chat.title or chat.first_name)
    response = kai_response("kai")
    await update.message.reply_text(response)

async def help_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    chat = update.effective_chat
    register_chat(chat.id, chat.title or chat.first_name)
    response = kai_response("/help")
    await update.message.reply_text(response)

async def pairs_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_chat(update.effective_chat.id, update.effective_chat.title or update.effective_chat.first_name)
    await update.message.reply_text("🔍 Scanning markets... hang tight!")
    response = kai_response("/pairs")
    await update.message.reply_text(response)

async def signals_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_chat(update.effective_chat.id, update.effective_chat.title or update.effective_chat.first_name)
    signals = trade_data["signals"]
    if not signals:
        await update.message.reply_text(
            "No signals sent yet today. I'm scanning every 2 hours! 🔍"
        )
        return

    msg = f"📡 Today's Signals ({len(signals)}):\n\n"
    for s in signals:
        status_emoji = "✅" if s["status"] == "WIN" else "❌" if s["status"] == "LOSS" else "⏳"
        msg += (
            f"{'🟢' if s['direction'] == 'LONG' else '🔴'} {s['symbol']} — {s['direction']}\n"
            f"Entry: ${s['entry']:,.4f} | TP: ${s['tp']:,.4f} | SL: ${s['sl']:,.4f}\n"
            f"Score: {s['score']}/8 | Status: {status_emoji} {s['status']}\n\n"
        )
    await update.message.reply_text(msg.strip())

async def analyze_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_chat(update.effective_chat.id, update.effective_chat.title or update.effective_chat.first_name)
    if context.args:
        coin = context.args[0].upper()
        await update.message.reply_text(f"📊 Analyzing {coin}...")
        response = kai_response(f"/analyze {coin}")
    else:
        response = "Please provide a coin. Example: /analyze BTC"
    await update.message.reply_text(response)

async def status_command(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_chat(update.effective_chat.id, update.effective_chat.title or update.effective_chat.first_name)
    open_trades = [s for s in trade_data["signals"] if s["status"] == "OPEN"]
    chats = load_chats()
    msg = (
        f"🤖 KAI Status\n\n"
        f"📅 Date: {trade_data['date']}\n"
        f"🟢 Wins today: {trade_data['wins']}\n"
        f"🔴 Losses today: {trade_data['losses']}\n"
        f"⏳ Open trades: {len(open_trades)}\n"
        f"📡 Total signals: {len(trade_data['signals'])}\n"
        f"💬 Active chats: {len(chats)}\n"
        f"🔍 Scanning every 2 hours\n"
    )
    if trade_data["losses"] >= MAX_DAILY_LOSSES:
        msg += "\n⚠️ Max losses reached. Signals paused for today."
    await update.message.reply_text(msg)

# ─── MESSAGE HANDLER ────────────────────────────────────────

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE):
    register_chat(update.effective_chat.id, update.effective_chat.title or update.effective_chat.first_name)

    chat_type = update.effective_chat.type
    if chat_type in ["group", "supergroup"]:
        text = update.message.text or ""
        if "kai" not in text.lower() and "@kai_trading_signal_bot" not in text.lower():
            return

    user_msg = update.message.text
    response = kai_response(user_msg, trade_data["signals"])
    await update.message.reply_text(response)

# ─── TRADE MONITOR ──────────────────────────────────────────

async def monitor_trades(context: ContextTypes.DEFAULT_TYPE):
    open_signals = [s for s in trade_data["signals"] if s["status"] == "OPEN"]

    for signal in open_signals:
        outcome = check_signal_outcome(signal)

        if outcome == "WIN":
            signal["status"] = "WIN"
            trade_data["wins"] += 1
            save_data(trade_data)
            msg = (
                f"✅ TRADE WIN!\n\n"
                f"Pair: {signal['symbol']}\n"
                f"Direction: {signal['direction']}\n"
                f"Entry: ${signal['entry']:,.4f}\n"
                f"TP Hit: ${signal['tp']:,.4f}\n"
                f"Score was: {signal['score']}/8\n\n"
                f"🏆 Wins today: {trade_data['wins']} | Losses: {trade_data['losses']}"
            )
            await broadcast(context.bot, msg)
            print(f"✅ WIN: {signal['symbol']}")

        elif outcome == "LOSS":
            signal["status"] = "LOSS"
            trade_data["losses"] += 1
            save_data(trade_data)
            msg = (
                f"❌ TRADE LOSS\n\n"
                f"Pair: {signal['symbol']}\n"
                f"Direction: {signal['direction']}\n"
                f"Entry: ${signal['entry']:,.4f}\n"
                f"SL Hit: ${signal['sl']:,.4f}\n\n"
                f"Losses today: {trade_data['losses']}/{MAX_DAILY_LOSSES}"
            )
            await broadcast(context.bot, msg)
            print(f"❌ LOSS: {signal['symbol']}")

            if trade_data["losses"] >= MAX_DAILY_LOSSES:
                await broadcast(
                    context.bot,
                    "⚠️ 3 losses reached today.\n"
                    "KAI is pausing signals for the rest of the day.\n"
                    "Stay safe. Come back tomorrow 💪"
                )
                print("⚠️ Max losses reached. Signals paused.")

# ─── SIGNAL SCANNER ─────────────────────────────────────────

async def scan_and_send(context: ContextTypes.DEFAULT_TYPE):
    if trade_data["losses"] >= MAX_DAILY_LOSSES:
        print("Max daily losses reached. Scanning paused.")
        return

    if len(trade_data["signals"]) >= 2:
        print("Max daily signals reached.")
        return

    print("🔍 Scanning markets for signals...")

    try:
        pairs = get_volatile_pairs()
        for pair in pairs:
            symbol = pair["symbol"]
            signal = analyze_pair(symbol)

            if signal:
                existing = [s["symbol"] for s in trade_data["signals"]]
                if symbol in existing:
                    continue

                trade_data["signals"].append(signal)
                save_data(trade_data)

                # Send signal text
                msg = format_signal(signal)
                await broadcast(context.bot, msg)

                # Send chart image
                try:
                    chart_path = generate_chart(signal)
                    if chart_path:
                        await broadcast_photo(context.bot, chart_path)
                except Exception as e:
                    print(f"Chart error: {e}")

                print(f"✅ Signal sent: {symbol}")

                if len(trade_data["signals"]) >= 2:
                    break

    except Exception as e:
        print(f"Scanner error: {e}")

def format_signal(signal):
    direction_emoji = "🟢 LONG" if signal["direction"] == "LONG" else "🔴 SHORT"
    spike = "⚡ Yes" if signal["vol_spike"] else "No"

    return (
        f"{'='*30}\n"
        f"📡 KAI SIGNAL\n"
        f"{'='*30}\n"
        f"Pair: {signal['symbol']}\n"
        f"Direction: {direction_emoji}\n"
        f"Entry: ${signal['entry']:,.4f}\n"
        f"Take Profit: ${signal['tp']:,.4f}\n"
        f"Stop Loss: ${signal['sl']:,.4f}\n"
        f"{'─'*20}\n"
        f"Setup: {signal['setup']}\n"
        f"RSI: {signal['rsi']}\n"
        f"Volume Spike: {spike}\n"
        f"Confidence: {signal['score']}/8\n"
        f"{'='*30}\n"
        f"⚠️ Not financial advice. Manage your risk."
    )

# ─── BOT STARTUP ────────────────────────────────────────────

def run_bot(chat_id):
    app = ApplicationBuilder().token(TELEGRAM_TOKEN).build()

    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("help", help_command))
    app.add_handler(CommandHandler("pairs", pairs_command))
    app.add_handler(CommandHandler("signals", signals_command))
    app.add_handler(CommandHandler("analyze", analyze_command))
    app.add_handler(CommandHandler("status", status_command))

    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))

    app.job_queue.run_repeating(
        scan_and_send,
        interval=SCAN_INTERVAL,
        first=10,
        name="market_scanner"
    )

    app.job_queue.run_repeating(
        monitor_trades,
        interval=120,
        first=30,
        name="trade_monitor"
    )

    print("🤖 KAI Bot is running...")
    app.run_polling()