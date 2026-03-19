import os
import mplfinance as mpf
import matplotlib.pyplot as plt
import matplotlib.patches as mpatches
import pandas as pd
from scanner import get_klines

CHARTS_DIR = os.path.join(os.path.dirname(__file__), "..", "data", "charts")

def generate_chart(signal):
    try:
        os.makedirs(CHARTS_DIR, exist_ok=True)

        symbol = signal["symbol"]
        direction = signal["direction"]
        entry = signal["entry"]
        tp = signal["tp"]
        sl = signal["sl"]
        setup = signal["setup"]

        # Fetch 1H candles
        df = get_klines(symbol, "60m", limit=60)
        if df is None or len(df) < 10:
            return None

        # Prepare dataframe for mplfinance
        df = df.set_index("open_time")
        df.index = pd.DatetimeIndex(df.index)
        df = df[["open", "high", "low", "close", "volume"]].astype(float)

        # Color scheme
        mc = mpf.make_marketcolors(
            up="#00ff88",
            down="#ff4444",
            wick={"up": "#00ff88", "down": "#ff4444"},
            volume={"up": "#00ff8855", "down": "#ff444455"},
        )

        style = mpf.make_mpf_style(
            marketcolors=mc,
            facecolor="#0d0d0d",
            figcolor="#0d0d0d",
            gridcolor="#1a1a1a",
            gridstyle="--",
            y_on_right=True,
            rc={
                "font.size": 8,
                "text.color": "white",
                "axes.labelcolor": "white",
                "xtick.color": "white",
                "ytick.color": "white",
            }
        )

        # Horizontal lines for entry, TP, SL
        hlines = dict(
            hlines=[entry, tp, sl],
            colors=["#ffffff", "#00ff88", "#ff4444"],
            linestyle=["--", "-", "-"],
            linewidths=[1, 1.5, 1.5]
        )

        # Save path
        chart_path = os.path.join(CHARTS_DIR, f"{symbol}.png")

        # Generate chart
        fig, axes = mpf.plot(
            df,
            type="candle",
            style=style,
            title=f"{symbol} | {'LONG' if direction == 'LONG' else 'SHORT'} | {setup}",
            ylabel="Price (USDT)",
            volume=True,
            hlines=hlines,
            figsize=(12, 7),
            returnfig=True
        )

        # Add legend
        entry_patch = mpatches.Patch(color="white", label=f"Entry: ${entry:,.4f}")
        tp_patch = mpatches.Patch(color="#00ff88", label=f"TP: ${tp:,.4f}")
        sl_patch = mpatches.Patch(color="#ff4444", label=f"SL: ${sl:,.4f}")
        axes[0].legend(
            handles=[entry_patch, tp_patch, sl_patch],
            loc="upper left",
            facecolor="#1a1a1a",
            edgecolor="#333333",
            labelcolor="white",
            fontsize=9
        )

        fig.savefig(chart_path, dpi=150, bbox_inches="tight", facecolor="#0d0d0d")
        plt.close(fig)

        return chart_path

    except Exception as e:
        print(f"Chart generation error: {e}")
        return None