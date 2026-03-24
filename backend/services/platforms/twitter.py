"""Twitter/X platform connector — search, post, delete via Tweepy."""

from typing import List, Optional
import tweepy
from datetime import datetime

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class TwitterConnector(PlatformConnector):
    platform_name = "twitter"
    daily_limit = 300

    def __init__(self, credentials: dict, api_key: str = "", api_secret: str = ""):
        super().__init__(credentials)
        self.api_key = api_key
        self.api_secret = api_secret

    def authenticate(self) -> bool:
        try:
            self._client = tweepy.Client(
                consumer_key=self.api_key,
                consumer_secret=self.api_secret,
                access_token=self.credentials.get("access_token"),
                access_token_secret=self.credentials.get("access_token_secret"),
            )
            self._client.get_me()
            return True
        except Exception as e:
            print(f"Twitter auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        results = []
        try:
            query = topic
            if language and language != "all":
                query += f" lang:{language}"

            tweets = self._client.search_recent_tweets(
                query=query, max_results=min(limit, 100),
                tweet_fields=["created_at", "public_metrics", "author_id", "geo"],
                sort_order="relevancy" if not trending_only else "recency",
            )
            if tweets.data:
                for tweet in tweets.data:
                    metrics = tweet.public_metrics or {}
                    results.append(DiscoveredPost(
                        platform="twitter", post_id=str(tweet.id),
                        title="", text=tweet.text,
                        url=f"https://twitter.com/i/status/{tweet.id}",
                        author=str(tweet.author_id),
                        created_at=tweet.created_at.isoformat() if tweet.created_at else "",
                        score=float(metrics.get("like_count", 0) + metrics.get("retweet_count", 0)),
                        language=language, location=location,
                    ))
        except Exception as e:
            print(f"Twitter search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            response = self._client.create_tweet(text=text, in_reply_to_tweet_id=target_id)
            tweet_id = str(response.data["id"])
            return PostResult(success=True, post_id=tweet_id,
                              post_url=f"https://twitter.com/i/status/{tweet_id}")
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            self._client.delete_tweet(post_id)
            return DeleteResult(success=True)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 280:
            return False, "Tweets must be under 280 characters"
        return True, None
