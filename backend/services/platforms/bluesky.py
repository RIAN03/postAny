"""Bluesky platform connector — search, post, delete via AT Protocol."""

from typing import List, Optional
from atproto import Client

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class BlueskyConnector(PlatformConnector):
    platform_name = "bluesky"
    daily_limit = 300

    def authenticate(self) -> bool:
        try:
            self._client = Client()
            self._client.login(
                self.credentials.get("username", ""),
                self.credentials.get("password", ""),
            )
            return True
        except Exception as e:
            print(f"Bluesky auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        results = []
        try:
            response = self._client.app.bsky.feed.search_posts({"q": topic, "limit": min(limit, 100)})
            for post in response.posts:
                record = post.record
                results.append(DiscoveredPost(
                    platform="bluesky", post_id=post.uri,
                    title="", text=record.text[:300] if hasattr(record, 'text') else "",
                    url=f"https://bsky.app/profile/{post.author.handle}/post/{post.uri.split('/')[-1]}",
                    author=post.author.handle,
                    created_at=record.created_at if hasattr(record, 'created_at') else "",
                    score=float(post.like_count or 0),
                    language=language, location=location,
                ))
        except Exception as e:
            print(f"Bluesky search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            # Create a reply to the target post
            parent = self._client.get_post(target_id)
            response = self._client.send_post(
                text=text,
                reply_to={"root": {"uri": target_id, "cid": parent.cid},
                           "parent": {"uri": target_id, "cid": parent.cid}},
            )
            return PostResult(success=True, post_id=response.uri, post_url="")
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            self._client.delete_post(post_id)
            return DeleteResult(success=True)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 300:
            return False, "Bluesky posts must be under 300 characters"
        return True, None
