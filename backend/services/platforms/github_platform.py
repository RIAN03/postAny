"""GitHub platform connector — search issues, comment, delete via PyGitHub."""

from typing import List, Optional
from github import Github
from datetime import datetime, timedelta

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


class GitHubConnector(PlatformConnector):
    platform_name = "github"
    daily_limit = 100

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("api_key", self.credentials.get("access_token", ""))
            self._client = Github(token)
            self._client.get_user().login
            return True
        except Exception as e:
            print(f"GitHub auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, recency_hours: int = 24,
               location: Optional[str] = None, language: Optional[str] = None,
               trending_only: bool = False) -> List[DiscoveredPost]:
        results = []
        try:
            query = topic
            if language and language != "all" and language != "en":
                query += f" language:{language}"
            sort = "reactions" if trending_only else "created"
            issues = self._client.search_issues(query, sort=sort, order="desc")
            for issue in list(issues[:limit]):
                results.append(DiscoveredPost(
                    platform="github", post_id=f"{issue.repository.full_name}/{issue.number}",
                    title=issue.title, text=issue.body[:300] if issue.body else "",
                    url=issue.html_url, author=issue.user.login if issue.user else "",
                    created_at=issue.created_at.isoformat() if issue.created_at else "",
                    score=float(issue.comments), language=language,
                ))
        except Exception as e:
            print(f"GitHub search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            parts = target_id.rsplit("/", 1)
            repo = self._client.get_repo(parts[0])
            issue = repo.get_issue(int(parts[1]))
            comment = issue.create_comment(text)
            return PostResult(success=True, post_id=str(comment.id), post_url=comment.html_url)
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            # post_id is comment_id, need to find it
            user = self._client.get_user()
            # Search through recent comments — not ideal but works
            for event in user.get_events()[:100]:
                if event.type == "IssueCommentEvent":
                    pass  # Would need more context
            return DeleteResult(success=False, error="GitHub delete requires repo context")
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 65536:
            return False, "GitHub comments must be under 65,536 characters"
        return True, None
