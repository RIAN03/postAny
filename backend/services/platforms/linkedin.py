"""LinkedIn platform connector — post, comment, delete via REST API."""

from typing import List, Optional
import requests

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)

BASE = "https://api.linkedin.com/v2"


class LinkedInConnector(PlatformConnector):
    platform_name = "linkedin"
    daily_limit = 50

    def authenticate(self) -> bool:
        try:
            headers = {"Authorization": f"Bearer {self.credentials.get('access_token', '')}"}
            r = requests.get(f"{BASE}/userinfo", headers=headers)
            self._headers = headers
            self._user_id = r.json().get("sub", "")
            return r.status_code == 200
        except Exception as e:
            print(f"LinkedIn auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        # LinkedIn's content search API is very restricted
        # Return empty — LinkedIn posts will be targeted by URN if provided
        return []

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            body = {
                "actor": f"urn:li:person:{self._user_id}",
                "message": {"text": text},
            }
            r = requests.post(f"{BASE}/socialActions/{target_id}/comments",
                              headers=self._headers, json=body)
            if r.status_code in (200, 201):
                data = r.json()
                return PostResult(success=True, post_id=data.get("$URN", ""))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.delete(f"{BASE}/socialActions/{post_id}",
                                headers=self._headers)
            return DeleteResult(success=r.status_code in (200, 204))
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 1250:
            return False, "LinkedIn comments must be under 1,250 characters"
        return True, None
