import sys
import os

# Make sure modules folder is in path
sys.path.insert(0, os.path.join(os.path.dirname(__file__), "modules"))

from bot import run_bot

if __name__ == "__main__":
    print("=" * 40)
    print("   KAI - Crypto Trading Assistant")
    print("=" * 40)

    # Get your Telegram chat ID
    # You'll get this in the next step
    CHAT_ID = os.getenv("CHAT_ID")

    if not CHAT_ID:
        print("\n❌ ERROR: CHAT_ID not set in .env file")
        print("Follow the instructions to get your chat ID first.")
        sys.exit(1)

    print(f"✅ Token loaded")
    print(f"✅ Chat ID: {CHAT_ID}")
    print(f"✅ Starting KAI...\n")

    run_bot(int(CHAT_ID))