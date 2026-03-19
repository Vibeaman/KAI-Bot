import requests
import pandas as pd
from config import MEXC_BASE_URL, TOP_PAIRS, MIN_VOLATILITY, MIN_VOLUME_USDT

def get_ticker(symbol):
    """Get 24h ticker data for a symbol"""
    try:
        url = f"{MEXC_BASE_URL}/api/v3/ticker/24hr"
        params = {"symbol": symbol}
        response = requests.get(url, params=params, timeout=10)
        return response.json()
    except Exception as e:
        print(f"Error fetching ticker for {symbol}: {e}")
        return None

def get_klines(symbol, interval, limit=250):
    """Get candlestick data"""
    try:
        url = f"{MEXC_BASE_URL}/api/v3/klines"
        params = {
            "symbol": symbol,
            "interval": interval,
            "limit": limit
        }
        response = requests.get(url, params=params, timeout=10)
        data = response.json()

        if not data or not isinstance(data, list):
            return None

        df = pd.DataFrame(data)

        # MEXC returns varying columns, take first 6
        df = df.iloc[:, :6]
        df.columns = ["open_time", "open", "high", "low", "close", "volume"]

        for col in ["open", "high", "low", "close", "volume"]:
            df[col] = pd.to_numeric(df[col])

        df["open_time"] = pd.to_datetime(df["open_time"], unit="ms")
        return df

    except Exception as e:
        print(f"Error fetching klines for {symbol}: {e}")
        return None

def get_volatile_pairs():
    """Filter pairs by volume and volatility"""
    qualified = []

    for symbol in TOP_PAIRS:
        ticker = get_ticker(symbol)
        if not ticker:
            continue

        try:
            volume = float(ticker.get("quoteVolume", 0))
            high = float(ticker.get("highPrice", 0))
            low = float(ticker.get("lowPrice", 1))
            price = float(ticker.get("lastPrice", 0))

            # Calculate daily volatility
            volatility = (high - low) / low if low > 0 else 0

            if volume >= MIN_VOLUME_USDT and volatility >= MIN_VOLATILITY:
                qualified.append({
                    "symbol": symbol,
                    "price": price,
                    "volume": volume,
                    "volatility": round(volatility * 100, 2),
                    "high": high,
                    "low": low,
                    "change": float(ticker.get("priceChangePercent", 0))
                })

        except Exception as e:
            print(f"Error processing {symbol}: {e}")
            continue

    # Sort by volume descending
    qualified.sort(key=lambda x: x["volume"], reverse=True)
    return qualified
