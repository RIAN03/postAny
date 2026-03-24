"""Reddit platform connector — search, post, delete via PRAW."""

from typing import List, Optional
import praw
from datetime import datetime, timedelta

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class RedditConnector(PlatformConnector):
    platform_name = "reddit"
    daily_limit = 150

    def __init__(self, credentials: dict, client_id: str = "", client_secret: str = ""):
        super().__init__(credentials)
        self.client_id = client_id
        self.client_secret = client_secret

    def authenticate(self) -> bool:
        try:
            self._client = praw.Reddit(
                client_id=self.client_id,
                client_secret=self.client_secret,
                refresh_token=self.credentials.get("refresh_token"),
                user_agent="AI-Social-Poster/1.0",
            )
            # Test auth
            self._client.user.me()
            return True
        except Exception as e:
            print(f"Reddit auth failed: {e}")
            return False

    def search(
        self,
        topic: str,
        limit: int = 50,
        recency_hours: int = 24,
        location: Optional[str] = None,
        language: Optional[str] = None,
        trending_only: bool = False,
    ) -> List[DiscoveredPost]:
        results = []
        try:
            sort = "hot" if trending_only else "new"
            time_filter = "day" if recency_hours <= 24 else "week"

            # Search subreddit-specific if location given
            subreddit = "all"
            if location:
                location_subs = {
                    "india": "india+mumbai+delhi+bangalore",
                    "usa": "usa+nyc+losangeles+sanfrancisco",
                    "uk": "unitedkingdom+london+manchester",
                    "germany": "germany+berlin+munich",
                }
                subreddit = location_subs.get(location.lower(), "all")

            for submission in self._client.subreddit(subreddit).search(
                topic, sort=sort, time_filter=time_filter, limit=limit
            ):
                results.append(DiscoveredPost(
                    platform="reddit",
                    post_id=submission.id,
                    title=submission.title,
                    text=submission.selftext[:500] if submission.selftext else "",
                    url=f"https://reddit.com{submission.permalink}",
                    author=str(submission.author) if submission.author else "[deleted]",
                    created_at=datetime.fromtimestamp(submission.created_utc).isoformat(),
                    score=float(submission.score),
                    language=language,
                    location=location,
                ))
        except Exception as e:
            print(f"Reddit search error: {e}")

        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            submission = self._client.submission(id=target_id)
            comment = submission.reply(text)
            return PostResult(
                success=True,
                post_id=comment.id,
                post_url=f"https://reddit.com{comment.permalink}",
            )
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            comment = self._client.comment(id=post_id)
            comment.delete()
            return DeleteResult(success=True)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 10000:
            return False, "Reddit comments must be under 10,000 characters"
        return True, None
