import sys
import os

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "modules"))

from bot import run_bot

if __name__ == "__main__":
    print("=" * 40)
    print("   KAI - Crypto Trading Assistant")
    print("=" * 40)
    print("✅ Starting KAI...\n")
    run_bot(None)