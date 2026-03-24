"""Abstract base class for all platform connectors.

Every platform (Reddit, Twitter, YouTube, etc.) implements this interface.
This ensures consistent behavior across all 20 platforms.
"""

from abc import ABC, abstractmethod
from dataclasses import dataclass
from typing import List, Optional


@dataclass
class DiscoveredPost:
    """A discussion/post/thread found by the discovery engine."""
    platform: str
    post_id: str
    title: str
    text: str
    url: str
    author: str
    created_at: str
    score: float = 0.0  # Engagement/popularity score
    relevance_score: float = 0.0  # AI-computed relevance to topic
    location: Optional[str] = None
    language: Optional[str] = None


@dataclass
class PostResult:
    """Result of posting a comment/reply on a platform."""
    success: bool
    post_id: Optional[str] = None
    post_url: Optional[str] = None
    error: Optional[str] = None


@dataclass
class DeleteResult:
    """Result of deleting a post/comment on a platform."""
    success: bool
    error: Optional[str] = None


class PlatformConnector(ABC):
    """Abstract base class for platform connectors."""

    platform_name: str = ""
    daily_limit: int = 50

    def __init__(self, credentials: dict):
        """Initialize with decrypted user credentials."""
        self.credentials = credentials
        self._client = None

    @abstractmethod
    def authenticate(self) -> bool:
        """Verify credentials are valid and set up the API client."""
        pass

    @abstractmethod
    def search(
        self,
        topic: str,
        limit: int = 50,
        recency_hours: int = 24,
        location: Optional[str] = None,
        language: Optional[str] = None,
        trending_only: bool = False,
    ) -> List[DiscoveredPost]:
        """Search the platform for discussions matching the topic."""
        pass

    @abstractmethod
    def post_comment(self, target_id: str, text: str) -> PostResult:
        """Post a comment/reply to a specific discussion."""
        pass

    @abstractmethod
    def delete_post(self, post_id: str) -> DeleteResult:
        """Delete a previously posted comment/reply."""
        pass

    def get_daily_limit(self) -> int:
        """Return the platform's daily posting limit."""
        return self.daily_limit

    def validate_text(self, text: str) -> tuple:
        """Validate text for platform-specific constraints (length, format, etc.)."""
        return True, None
