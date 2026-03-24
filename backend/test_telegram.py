"""Quick test script for Telegram bot connectivity."""

import os
import sys
import requests
from dotenv import load_dotenv

# Fix Windows console encoding
sys.stdout.reconfigure(encoding='utf-8', errors='replace')

load_dotenv()

token = os.getenv("TELEGRAM_BOT_TOKEN", "")

if not token:
    print("[ERROR] TELEGRAM_BOT_TOKEN is not set in .env")
    sys.exit(1)

print(f"[INFO] Testing Telegram bot token: {token[:10]}...{token[-5:]}")
print()

# Test 1: Verify bot identity
print("=== Test 1: Bot Identity ===")
r = requests.get(f"https://api.telegram.org/bot{token}/getMe")
data = r.json()

if data.get("ok"):
    bot = data["result"]
    print(f"[PASS] Bot verified!")
    print(f"   Name:     {bot.get('first_name', '')}")
    print(f"   Username: @{bot.get('username', '')}")
    print(f"   Bot ID:   {bot.get('id', '')}")
else:
    print(f"[FAIL] Auth failed: {data.get('description', 'Unknown error')}")
    print("   Check your TELEGRAM_BOT_TOKEN in .env")
    sys.exit(1)

# Test 2: Check for recent messages/chats
print()
print("=== Test 2: Recent Chats ===")
r = requests.get(f"https://api.telegram.org/bot{token}/getUpdates", params={"limit": 10})
data = r.json()

if data.get("ok"):
    updates = data.get("result", [])
    if updates:
        print(f"[PASS] Found {len(updates)} recent updates")
        seen_chats = {}
        for update in updates:
            msg = update.get("message") or update.get("channel_post") or {}
            chat = msg.get("chat", {})
            chat_id = chat.get("id")
            if chat_id and chat_id not in seen_chats:
                seen_chats[chat_id] = {
                    "title": chat.get("title") or chat.get("first_name", ""),
                    "type": chat.get("type", ""),
                    "id": chat_id,
                }
        print(f"   Unique chats: {len(seen_chats)}")
        for cid, info in seen_chats.items():
            print(f"   -> [{info['type']}] {info['title']} (ID: {info['id']})")
        
        # Test 3: Send test message
        if seen_chats:
            first_chat = list(seen_chats.values())[0]
            print()
            print(f"=== Test 3: Send Test Message ===")
            print(f"   Sending to: {first_chat['title']} (ID: {first_chat['id']})")
            
            r = requests.post(f"https://api.telegram.org/bot{token}/sendMessage", json={
                "chat_id": first_chat["id"],
                "text": "Test from AI Social Poster - if you see this, the bot is working!",
            })
            send_data = r.json()
            if send_data.get("ok"):
                msg_id = send_data["result"]["message_id"]
                print(f"[PASS] Message sent! (message_id: {msg_id})")
                
                # Test 4: Delete the test message
                print()
                print(f"=== Test 4: Delete Test Message ===")
                r = requests.post(f"https://api.telegram.org/bot{token}/deleteMessage", json={
                    "chat_id": first_chat["id"],
                    "message_id": msg_id,
                })
                del_data = r.json()
                if del_data.get("ok"):
                    print(f"[PASS] Message deleted successfully!")
                else:
                    print(f"[WARN] Delete failed: {del_data.get('description', '')} (this is normal in some chats)")
            else:
                print(f"[FAIL] Send failed: {send_data.get('description', '')}")
    else:
        print("[WARN] No recent messages found.")
        print(f"   -> Send any message to your bot on Telegram first, then run this again.")
        print(f"   -> Open: https://t.me/{bot.get('username', '')}")
else:
    print(f"[FAIL] Failed: {data.get('description', '')}")

print()
print("===========================")
print("Done! If all tests show [PASS], Telegram is ready to use.")
