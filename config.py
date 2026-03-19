import os
from dotenv import load_dotenv

load_dotenv()

# Telegram
TELEGRAM_TOKEN = os.getenv("TELEGRAM_TOKEN")

# MEXC API
MEXC_BASE_URL = "https://api.mexc.com"

# Trading pairs — expanded to top 50
TOP_PAIRS = [
    # Major
    "BTCUSDT", "ETHUSDT", "BNBUSDT", "SOLUSDT", "XRPUSDT",
    "ADAUSDT", "DOGEUSDT", "AVAXUSDT", "LINKUSDT", "DOTUSDT",
    "LTCUSDT", "UNIUSDT", "ATOMUSDT", "XLMUSDT", "TRXUSDT",
    "ETCUSDT", "FILUSDT", "AAVEUSDT", "APTUSDT", "MATICUSDT",
    # Mid cap high volume
    "NEARUSDT", "OPUSDT", "ARBUSDT", "INJUSDT", "SUIUSDT",
    "SEIUSDT", "TIAUSDT", "STXUSDT", "RUNEUSDT", "FLOWUSDT",
    "MINAUSDT", "SANDUSDT", "MANAUSDT", "GALAUSDT", "APEUSDT",
    "GMTUSDT", "ENJUSDT", "CHZUSDT", "ZILUSDT", "KAVAUSDT",
    "BANDUSDT", "IOTAUSDT", "ONTUSDT", "ZECUSDT", "DASHUSDT",
    "WAVESUSDT", "XTZUSDT", "NEOUSDT", "QTUMUSDT", "IOSTUSDT"
]

# Signal filters
MIN_VOLATILITY = 0.03        # 3% minimum daily volatility
MIN_VOLUME_USDT = 1_000_000  # $1M minimum 24h volume
MIN_SIGNAL_SCORE = 6         # Minimum score to send signal
MAX_DAILY_LOSSES = 3         # Stop after 3 losses

# Timeframes — swing trading
TIMEFRAME_TREND = "4h"       # 4H for trend direction
TIMEFRAME_ENTRY = "1h"       # 1H for entry confirmation

# MA period
MA_PERIOD = 200

# Swing trading settings
TP_PERCENT = 0.04            # 4% take profit
SL_PERCENT = 0.02            # 2% stop loss
SETUP_WINDOW = 50            # 50 candles for setup detection

# Scanning interval — every 2 hours
SCAN_INTERVAL = 7200

# Max signals per day
MAX_DAILY_SIGNALS = 2