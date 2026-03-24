"""Discord platform connector — search, send messages, delete via discord.py."""

from typing import List, Optional
import requests

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)

BASE_URL = "https://discord.com/api/v10"


class DiscordConnector(PlatformConnector):
    platform_name = "discord"
    daily_limit = 500

    def authenticate(self) -> bool:
        try:
            headers = {"Authorization": f"Bot {self.credentials.get('token', '')}"}
            r = requests.get(f"{BASE_URL}/users/@me", headers=headers)
            self._headers = headers
            return r.status_code == 200
        except Exception as e:
            print(f"Discord auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        # Discord doesn't have a public search API for messages
        # Instead, we list channels from guilds the bot is in
        results = []
        try:
            r = requests.get(f"{BASE_URL}/users/@me/guilds", headers=self._headers)
            guilds = r.json()[:10]  # Limit guilds
            for guild in guilds:
                ch_r = requests.get(f"{BASE_URL}/guilds/{guild['id']}/channels", headers=self._headers)
                for channel in ch_r.json()[:5]:
                    if channel.get("type") == 0:  # Text channel
                        results.append(DiscoveredPost(
                            platform="discord", post_id=channel["id"],
                            title=f"#{channel.get('name', '')}", text=f"Channel in {guild.get('name', '')}",
                            url=f"https://discord.com/channels/{guild['id']}/{channel['id']}",
                            author=guild.get("name", ""), created_at="",
                        ))
                        if len(results) >= limit:
                            break
        except Exception as e:
            print(f"Discord search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post(f"{BASE_URL}/channels/{target_id}/messages",
                              headers=self._headers, json={"content": text})
            data = r.json()
            if r.status_code in (200, 201):
                return PostResult(success=True, post_id=data.get("id", ""),
                                  post_url=f"https://discord.com/channels/@me/{target_id}/{data.get('id', '')}")
            return PostResult(success=False, error=data.get("message", "Unknown error"))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            # post_id format: "channel_id/message_id"
            parts = post_id.split("/") if "/" in post_id else [post_id, post_id]
            r = requests.delete(f"{BASE_URL}/channels/{parts[0]}/messages/{parts[-1]}",
                                headers=self._headers)
            return DeleteResult(success=r.status_code == 204)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 2000:
            return False, "Discord messages must be under 2,000 characters"
        return True, None
