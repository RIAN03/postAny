"""
Remaining platform connectors — Slack, Disqus, GitLab, Dev.to, Hashnode,
WordPress, Notion, Tumblr, Trello, Stack Overflow, Hacker News.
All follow the same PlatformConnector interface.
"""

from typing import List, Optional
import requests

from services.platform_base import (
    PlatformConnector, DiscoveredPost, PostResult, DeleteResult
)


# ─── Slack ──────────────────────────────────────────────

class SlackConnector(PlatformConnector):
    platform_name = "slack"
    daily_limit = 500

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("bot_token", self.credentials.get("api_key", ""))
            r = requests.get("https://slack.com/api/auth.test",
                             headers={"Authorization": f"Bearer {token}"})
            self._token = token
            self._headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json"}
            return r.json().get("ok", False)
        except Exception as e:
            print(f"Slack auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://slack.com/api/search.messages",
                             headers=self._headers, params={"query": topic, "count": limit})
            for msg in r.json().get("messages", {}).get("matches", []):
                results.append(DiscoveredPost(
                    platform="slack", post_id=f"{msg['channel']['id']}/{msg.get('ts', '')}",
                    title=msg["channel"].get("name", ""), text=msg.get("text", "")[:300],
                    url=msg.get("permalink", ""), author=msg.get("username", ""),
                    created_at=msg.get("ts", ""),
                ))
        except Exception as e:
            print(f"Slack search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            channel = target_id.split("/")[0] if "/" in target_id else target_id
            thread_ts = target_id.split("/")[1] if "/" in target_id else None
            body = {"channel": channel, "text": text}
            if thread_ts:
                body["thread_ts"] = thread_ts
            r = requests.post("https://slack.com/api/chat.postMessage",
                              headers=self._headers, json=body)
            data = r.json()
            if data.get("ok"):
                return PostResult(success=True, post_id=f"{channel}/{data.get('ts', '')}")
            return PostResult(success=False, error=data.get("error", ""))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            parts = post_id.split("/")
            r = requests.post("https://slack.com/api/chat.delete",
                              headers=self._headers,
                              json={"channel": parts[0], "ts": parts[1]})
            return DeleteResult(success=r.json().get("ok", False))
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 40000:
            return False, "Slack messages must be under 40,000 characters"
        return True, None


# ─── Disqus ─────────────────────────────────────────────

class DisqusConnector(PlatformConnector):
    platform_name = "disqus"
    daily_limit = 800

    def __init__(self, credentials: dict, api_key: str = "", api_secret: str = ""):
        super().__init__(credentials)
        self.api_key = api_key
        self.api_secret = api_secret

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("access_token", "")
            r = requests.get("https://disqus.com/api/3.0/users/details.json",
                             params={"api_key": self.api_key, "access_token": token})
            self._token = token
            return r.status_code == 200
        except Exception as e:
            print(f"Disqus auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://disqus.com/api/3.0/threads/list.json",
                             params={"api_key": self.api_key, "limit": limit,
                                     "related": "forum"})
            for thread in r.json().get("response", []):
                results.append(DiscoveredPost(
                    platform="disqus", post_id=str(thread["id"]),
                    title=thread.get("title", ""), text=thread.get("message", "")[:300],
                    url=thread.get("link", ""), author=thread.get("author", {}).get("name", ""),
                    created_at=thread.get("createdAt", ""),
                ))
        except Exception as e:
            print(f"Disqus search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post("https://disqus.com/api/3.0/posts/create.json", data={
                "api_key": self.api_key, "access_token": self._token,
                "thread": target_id, "message": text,
            })
            data = r.json()
            if data.get("code") == 0:
                post = data["response"]
                return PostResult(success=True, post_id=str(post["id"]))
            return PostResult(success=False, error=str(data))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.post("https://disqus.com/api/3.0/posts/remove.json", data={
                "api_key": self.api_key, "access_token": self._token, "post": post_id,
            })
            return DeleteResult(success=r.json().get("code") == 0)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── GitLab ─────────────────────────────────────────────

class GitLabConnector(PlatformConnector):
    platform_name = "gitlab"
    daily_limit = 100

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("api_key", self.credentials.get("access_token", ""))
            self._headers = {"PRIVATE-TOKEN": token}
            r = requests.get("https://gitlab.com/api/v4/user", headers=self._headers)
            return r.status_code == 200
        except Exception as e:
            print(f"GitLab auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://gitlab.com/api/v4/issues",
                             headers=self._headers,
                             params={"search": topic, "per_page": limit, "scope": "all"})
            for issue in r.json():
                results.append(DiscoveredPost(
                    platform="gitlab", post_id=f"{issue.get('project_id', '')}/{issue.get('iid', '')}",
                    title=issue.get("title", ""), text=issue.get("description", "")[:300],
                    url=issue.get("web_url", ""), author=issue.get("author", {}).get("username", ""),
                    created_at=issue.get("created_at", ""),
                ))
        except Exception as e:
            print(f"GitLab search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            parts = target_id.split("/")
            project_id, issue_iid = parts[0], parts[1]
            r = requests.post(
                f"https://gitlab.com/api/v4/projects/{project_id}/issues/{issue_iid}/notes",
                headers=self._headers, json={"body": text})
            data = r.json()
            if r.status_code in (200, 201):
                return PostResult(success=True, post_id=str(data.get("id", "")))
            return PostResult(success=False, error=str(data))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            # Would need project/issue context
            return DeleteResult(success=False, error="Need project context for delete")
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── Dev.to ─────────────────────────────────────────────

class DevtoConnector(PlatformConnector):
    platform_name = "devto"
    daily_limit = 50

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("api_key", "")
            self._headers = {"api-key": token, "Content-Type": "application/json"}
            r = requests.get("https://dev.to/api/users/me", headers=self._headers)
            return r.status_code == 200
        except Exception as e:
            print(f"Dev.to auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://dev.to/api/articles", params={"tag": topic, "per_page": limit})
            for article in r.json():
                results.append(DiscoveredPost(
                    platform="devto", post_id=str(article["id"]),
                    title=article.get("title", ""), text=article.get("description", "")[:300],
                    url=article.get("url", ""), author=article.get("user", {}).get("username", ""),
                    created_at=article.get("published_at", ""),
                    score=float(article.get("positive_reactions_count", 0)),
                ))
        except Exception as e:
            print(f"Dev.to search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post("https://dev.to/api/comments",
                              headers=self._headers,
                              json={"comment": {"body_markdown": text, "commentable_id": int(target_id), "commentable_type": "Article"}})
            if r.status_code in (200, 201):
                data = r.json()
                return PostResult(success=True, post_id=str(data.get("id_code", "")))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.delete(f"https://dev.to/api/comments/{post_id}", headers=self._headers)
            return DeleteResult(success=r.status_code in (200, 204))
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── Hashnode ───────────────────────────────────────────

class HashnodeConnector(PlatformConnector):
    platform_name = "hashnode"
    daily_limit = 50

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("api_key", "")
            self._headers = {"Authorization": token, "Content-Type": "application/json"}
            r = requests.post("https://gql.hashnode.com/",
                              headers=self._headers,
                              json={"query": "{ me { id username } }"})
            return r.json().get("data", {}).get("me") is not None
        except Exception as e:
            print(f"Hashnode auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            query = '{ searchPostsOfPublication(first: %d, filter: { query: "%s" }) { edges { node { id title brief url author { username } publishedAt } } } }' % (limit, topic)
            r = requests.post("https://gql.hashnode.com/", headers=self._headers, json={"query": query})
            edges = r.json().get("data", {}).get("searchPostsOfPublication", {}).get("edges", [])
            for edge in edges:
                node = edge["node"]
                results.append(DiscoveredPost(
                    platform="hashnode", post_id=node["id"],
                    title=node.get("title", ""), text=node.get("brief", "")[:300],
                    url=node.get("url", ""), author=node.get("author", {}).get("username", ""),
                    created_at=node.get("publishedAt", ""),
                ))
        except Exception as e:
            print(f"Hashnode search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            mutation = 'mutation { addComment(input: { postId: "%s", contentMarkdown: "%s" }) { id } }' % (target_id, text.replace('"', '\\"'))
            r = requests.post("https://gql.hashnode.com/", headers=self._headers, json={"query": mutation})
            data = r.json()
            comment = data.get("data", {}).get("addComment", {})
            if comment:
                return PostResult(success=True, post_id=comment.get("id", ""))
            return PostResult(success=False, error=str(data))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            mutation = 'mutation { removeComment(input: { id: "%s" }) { id } }' % post_id
            r = requests.post("https://gql.hashnode.com/", headers=self._headers, json={"query": mutation})
            return DeleteResult(success=r.json().get("data", {}).get("removeComment") is not None)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── WordPress ──────────────────────────────────────────

class WordPressConnector(PlatformConnector):
    platform_name = "wordpress"
    daily_limit = 200

    def authenticate(self) -> bool:
        try:
            self._base_url = self.credentials.get("site_url", "https://public-api.wordpress.com/wp/v2")
            self._token = self.credentials.get("access_token", "")
            self._headers = {"Authorization": f"Bearer {self._token}", "Content-Type": "application/json"}
            r = requests.get(f"{self._base_url}/users/me", headers=self._headers)
            return r.status_code == 200
        except Exception as e:
            print(f"WordPress auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get(f"{self._base_url}/posts", params={"search": topic, "per_page": limit})
            for post in r.json():
                results.append(DiscoveredPost(
                    platform="wordpress", post_id=str(post["id"]),
                    title=post.get("title", {}).get("rendered", ""),
                    text=post.get("excerpt", {}).get("rendered", "")[:300],
                    url=post.get("link", ""), author=str(post.get("author", "")),
                    created_at=post.get("date", ""),
                ))
        except Exception as e:
            print(f"WordPress search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post(f"{self._base_url}/comments",
                              headers=self._headers,
                              json={"post": int(target_id), "content": text})
            if r.status_code in (200, 201):
                data = r.json()
                return PostResult(success=True, post_id=str(data.get("id", "")), post_url=data.get("link", ""))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.delete(f"{self._base_url}/comments/{post_id}",
                                headers=self._headers, params={"force": True})
            return DeleteResult(success=r.status_code in (200, 204))
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── Notion ─────────────────────────────────────────────

class NotionConnector(PlatformConnector):
    platform_name = "notion"
    daily_limit = 100

    def authenticate(self) -> bool:
        try:
            token = self.credentials.get("api_key", self.credentials.get("token", ""))
            self._headers = {"Authorization": f"Bearer {token}", "Content-Type": "application/json",
                             "Notion-Version": "2022-06-28"}
            r = requests.get("https://api.notion.com/v1/users/me", headers=self._headers)
            return r.status_code == 200
        except Exception as e:
            print(f"Notion auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.post("https://api.notion.com/v1/search",
                              headers=self._headers,
                              json={"query": topic, "page_size": limit})
            for page in r.json().get("results", []):
                title = ""
                props = page.get("properties", {})
                for prop in props.values():
                    if prop.get("type") == "title":
                        title = prop["title"][0]["plain_text"] if prop.get("title") else ""
                        break
                results.append(DiscoveredPost(
                    platform="notion", post_id=page["id"],
                    title=title, text="", url=page.get("url", ""),
                    author="", created_at=page.get("created_time", ""),
                ))
        except Exception as e:
            print(f"Notion search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post("https://api.notion.com/v1/comments",
                              headers=self._headers,
                              json={"parent": {"page_id": target_id},
                                    "rich_text": [{"text": {"content": text}}]})
            if r.status_code in (200, 201):
                return PostResult(success=True, post_id=r.json().get("id", ""))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.delete(f"https://api.notion.com/v1/blocks/{post_id}",
                                headers=self._headers)
            return DeleteResult(success=r.status_code == 200)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 2000:
            return False, "Notion comments must be under 2,000 characters"
        return True, None


# ─── Tumblr ─────────────────────────────────────────────

class TumblrConnector(PlatformConnector):
    platform_name = "tumblr"
    daily_limit = 200

    def authenticate(self) -> bool:
        try:
            self._token = self.credentials.get("access_token", "")
            self._headers = {"Authorization": f"Bearer {self._token}"}
            r = requests.get("https://api.tumblr.com/v2/user/info", headers=self._headers)
            return r.status_code == 200
        except Exception as e:
            print(f"Tumblr auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get(f"https://api.tumblr.com/v2/tagged",
                             params={"tag": topic, "limit": min(limit, 20), "api_key": self._token})
            for post in r.json().get("response", []):
                results.append(DiscoveredPost(
                    platform="tumblr", post_id=str(post.get("id", "")),
                    title=post.get("summary", ""), text=post.get("body", "")[:300],
                    url=post.get("post_url", ""), author=post.get("blog_name", ""),
                    created_at=post.get("date", ""),
                ))
        except Exception as e:
            print(f"Tumblr search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            # Tumblr uses reblog with comment as the comment mechanism
            r = requests.post(f"https://api.tumblr.com/v2/blog/self/post/reblog",
                              headers=self._headers,
                              json={"id": target_id, "comment": text})
            if r.status_code in (200, 201):
                data = r.json()
                return PostResult(success=True, post_id=str(data.get("response", {}).get("id", "")))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.post(f"https://api.tumblr.com/v2/blog/self/post/delete",
                              headers=self._headers, json={"id": int(post_id)})
            return DeleteResult(success=r.status_code == 200)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        return True, None


# ─── Trello ─────────────────────────────────────────────

class TrelloConnector(PlatformConnector):
    platform_name = "trello"
    daily_limit = 100

    def authenticate(self) -> bool:
        try:
            self._key = self.credentials.get("api_key", "")
            self._token = self.credentials.get("token", "")
            r = requests.get("https://api.trello.com/1/members/me",
                             params={"key": self._key, "token": self._token})
            return r.status_code == 200
        except Exception as e:
            print(f"Trello auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://api.trello.com/1/search",
                             params={"query": topic, "key": self._key, "token": self._token,
                                     "modelTypes": "cards", "cards_limit": limit})
            for card in r.json().get("cards", []):
                results.append(DiscoveredPost(
                    platform="trello", post_id=card["id"],
                    title=card.get("name", ""), text=card.get("desc", "")[:300],
                    url=card.get("url", ""), author="",
                    created_at=card.get("dateLastActivity", ""),
                ))
        except Exception as e:
            print(f"Trello search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post(f"https://api.trello.com/1/cards/{target_id}/actions/comments",
                              params={"key": self._key, "token": self._token, "text": text})
            if r.status_code == 200:
                return PostResult(success=True, post_id=r.json().get("id", ""))
            return PostResult(success=False, error=r.text[:200])
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.delete(f"https://api.trello.com/1/actions/{post_id}",
                                params={"key": self._key, "token": self._token})
            return DeleteResult(success=r.status_code == 200)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) > 16384:
            return False, "Trello comments must be under 16,384 characters"
        return True, None


# ─── Stack Overflow ─────────────────────────────────────

class StackOverflowConnector(PlatformConnector):
    platform_name = "stackoverflow"
    daily_limit = 50

    def authenticate(self) -> bool:
        try:
            self._token = self.credentials.get("access_token", "")
            self._key = self.credentials.get("api_key", "")
            r = requests.get("https://api.stackexchange.com/2.3/me",
                             params={"site": "stackoverflow", "access_token": self._token, "key": self._key})
            return r.json().get("items") is not None
        except Exception as e:
            print(f"StackOverflow auth failed: {e}")
            return False

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://api.stackexchange.com/2.3/search",
                             params={"intitle": topic, "site": "stackoverflow",
                                     "pagesize": min(limit, 50), "sort": "activity"})
            for q in r.json().get("items", []):
                results.append(DiscoveredPost(
                    platform="stackoverflow", post_id=str(q["question_id"]),
                    title=q.get("title", ""), text="",
                    url=q.get("link", ""), author=q.get("owner", {}).get("display_name", ""),
                    created_at=str(q.get("creation_date", "")),
                    score=float(q.get("score", 0)),
                ))
        except Exception as e:
            print(f"StackOverflow search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            r = requests.post(f"https://api.stackexchange.com/2.3/posts/{target_id}/comments/add",
                              data={"body": text, "site": "stackoverflow",
                                    "access_token": self._token, "key": self._key})
            items = r.json().get("items", [])
            if items:
                return PostResult(success=True, post_id=str(items[0].get("comment_id", "")))
            return PostResult(success=False, error=r.json().get("error_message", ""))
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        try:
            r = requests.post(f"https://api.stackexchange.com/2.3/comments/{post_id}/delete",
                              data={"site": "stackoverflow", "access_token": self._token, "key": self._key})
            return DeleteResult(success=r.status_code == 200)
        except Exception as e:
            return DeleteResult(success=False, error=str(e))

    def validate_text(self, text: str) -> tuple:
        if len(text) < 15:
            return False, "StackOverflow comments must be at least 15 characters"
        if len(text) > 600:
            return False, "StackOverflow comments must be under 600 characters"
        return True, None


# ─── Hacker News ────────────────────────────────────────

class HackerNewsConnector(PlatformConnector):
    platform_name = "hackernews"
    daily_limit = 30

    def authenticate(self) -> bool:
        # HN doesn't have a formal API for auth — uses session cookie
        self._cookie = self.credentials.get("session_cookie", "")
        return bool(self._cookie)

    def search(self, topic: str, limit: int = 50, **kwargs) -> List[DiscoveredPost]:
        results = []
        try:
            r = requests.get("https://hn.algolia.com/api/v1/search",
                             params={"query": topic, "hitsPerPage": min(limit, 50), "tags": "story"})
            for hit in r.json().get("hits", []):
                results.append(DiscoveredPost(
                    platform="hackernews", post_id=str(hit.get("objectID", "")),
                    title=hit.get("title", ""), text=hit.get("story_text", "")[:300],
                    url=f"https://news.ycombinator.com/item?id={hit.get('objectID', '')}",
                    author=hit.get("author", ""),
                    created_at=hit.get("created_at", ""),
                    score=float(hit.get("points", 0)),
                ))
        except Exception as e:
            print(f"HN search error: {e}")
        return results

    def post_comment(self, target_id: str, text: str) -> PostResult:
        try:
            # HN requires browser-like form submission
            r = requests.post("https://news.ycombinator.com/comment",
                              cookies={"user": self._cookie},
                              data={"parent": target_id, "text": text})
            if r.status_code in (200, 302):
                return PostResult(success=True, post_id=target_id, post_url=f"https://news.ycombinator.com/item?id={target_id}")
            return PostResult(success=False, error=f"HTTP {r.status_code}")
        except Exception as e:
            return PostResult(success=False, error=str(e))

    def delete_post(self, post_id: str) -> DeleteResult:
        # HN only allows delete within 2 hours
        return DeleteResult(success=False, error="HN only allows deletion within 2 hours of posting")

    def validate_text(self, text: str) -> tuple:
        return True, None
