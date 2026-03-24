"""YouTube platform connector — search, comment, delete via Google API."""

from typing import List, Optional
from googleapiclient.discovery import build
from google.oauth2.credentials import Credentials

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class YouTubeConnector(PlatformConnector):
    platform_name = "youtube"
    daily_limit = 150

    def __init__(self, credentials: dict, api_key: str = ""):
        super().__init__(credentials)
        self.api_key = api_key

    def authenticate(self) -> bool:
        try:
            creds = Credentials(
                token=self.credentials.get("access_token"),
                refresh_token=self.credentials.get("refresh_token"),
            )
            self._client = build("youtube", "v3", credentials=creds)
            return True
        except Exception as e:
            print(f"YouTube auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        results = []
        try:
            params = {"q": topic, "part": "snippet", "type": "video",
                      "maxResults": min(limit, 50),
                      "order": "viewCount" if trending_only else "date"}
            if language and language != "all":
                params["relevanceLanguage"] = language

            response = self._client.search().list(**params).execute()
            for item in response.get("items", []):
                snippet = item["snippet"]
                video_id = item["id"].get("videoId", "")
                results.append(DiscoveredPost(
                    platform="youtube", post_id=video_id,
                    title=snippet.get("title", ""), text=snippet.get("description", "")[:300],
                    url=f"https://youtube.com/watch?v={video_id}",
                    author=snippet.get("channelTitle", ""),
                    created_at=snippet.get("publishedAt", ""),
                    language=language, location=location,
                ))
        except Exception as e:
            print(f"YouTube search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            body = {"snippet": {"videoId": target_id,
                                "topLevelComment": {"snippet": {"textOriginal": text}}}}
            response = self._client.commentThreads().insert(part="snippet", body=body).execute()
            comment_id = response["id"]
            return PostResult(success=True, post_id=comment_id,
                              post_url=f"https://youtube.com/watch?v={target_id}")
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            self._client.comments().delete(id=post_id).execute()
            return DeleteResult(success=True)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 10000:
            return False, "YouTube comments must be under 10,000 characters"
        return True, None
