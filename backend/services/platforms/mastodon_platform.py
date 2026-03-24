"""Mastodon platform connector — search, post, delete via Mastodon.py."""

from typing import List, Optional
from mastodon import Mastodon

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class MastodonConnector(PlatformConnector):
    platform_name = "mastodon"
    daily_limit = 300

    def __init__(self, credentials: dict, instance_url: str = "https://mastodon.social"):
        super().__init__(credentials)
        self.instance_url = instance_url

    def authenticate(self) -> bool:
        try:
            self._client = Mastodon(
                access_token=self.credentials.get("access_token", ""),
                api_base_url=self.instance_url,
            )
            self._client.account_verify_credentials()
            return True
        except Exception as e:
            print(f"Mastodon auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        results = []
        try:
            statuses = self._client.search_v2(topic, result_type="statuses")
            for s in statuses.get("statuses", [])[:limit]:
                results.append(DiscoveredPost(
                    platform="mastodon", post_id=str(s["id"]),
                    title="", text=s.get("content", "")[:300],
                    url=s.get("url", ""), author=s["account"]["username"],
                    created_at=s.get("created_at", ""),
                    score=float(s.get("favourites_count", 0) + s.get("reblogs_count", 0)),
                    language=s.get("language"), location=location,
                ))
        except Exception as e:
            print(f"Mastodon search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            status = self._client.status_reply(self._client.status(target_id), text)
            return PostResult(success=True, post_id=str(status["id"]), post_url=status.get("url", ""))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            self._client.status_delete(post_id)
            return DeleteResult(success=True)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 500:
            return False, "Mastodon posts must be under 500 characters"
        return True, None
