"""Telegram platform connector — send/delete messages via Bot API."""

from typing import List, Optional
import requests

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class TelegramConnector(PlatformConnector):
    platform_name = "telegram"
    daily_limit = 400

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("bot_token", "")
            r = requests.get(f"https://api.telegram.org/bot{token}/getMe")
            self._token = token
            return r.json().get("ok", False)
        except Exception as e:
            print(f"Telegram auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        # Telegram bots can only interact with chats they're added to
        results = []
        try:
            r = requests.get(f"https://api.telegram.org/bot{self._token}/getUpdates", params={"limit": limit})
            data = r.json()
            seen = set()
            for update in data.get("result", []):
                msg = update.get("message") or update.get("channel_post")
                if msg and msg.get("chat", {}).get("id") not in seen:
                    chat = msg["chat"]
                    seen.add(chat["id"])
                    results.append(DiscoveredPost(
                        platform="telegram", post_id=str(chat["id"]),
                        title=chat.get("title", chat.get("username", "")),
                        text=msg.get("text", "")[:300],
                        url=f"https://t.me/{chat.get('username', '')}",
                        author=chat.get("title", ""), created_at="",
                    ))
        except Exception as e:
            print(f"Telegram search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post(f"https://api.telegram.org/bot{self._token}/sendMessage",
                              json={"chat_id": target_id, "text": text})
            data = r.json()
            if data.get("ok"):
                msg_id = str(data["result"]["message_id"])
                return PostResult(success=True, post_id=f"{target_id}/{msg_id}")
            return PostResult(success=False, error=data.get("description", "Unknown"))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            parts = post_id.split("/")
            chat_id, msg_id = parts[0], parts[1]
            r = requests.post(f"https://api.telegram.org/bot{self._token}/deleteMessage",
                              json={"chat_id": chat_id, "message_id": int(msg_id)})
            return DeleteResult(success=r.json().get("ok", False))
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 4096:
            return False, "Telegram messages must be under 4,096 characters"
        return True, None
