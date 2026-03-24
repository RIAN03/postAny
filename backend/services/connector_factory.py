"""Connector factory — maps platform names to connector classes and creates instances."""

from typing import Optional
from config import settings
from services.platform_base import PlatformConnector

# Import all connectors
from services.platforms.reddit import RedditConnector
from services.platforms.twitter import TwitterConnector
from services.platforms.youtube import YouTubeConnector
from services.platforms.discord_platform import DiscordConnector
from services.platforms.telegram_platform import TelegramConnector
from services.platforms.github_platform import GitHubConnector
from services.platforms.linkedin import LinkedInConnector
from services.platforms.mastodon_platform import MastodonConnector
from services.platforms.bluesky import BlueskyConnector
from services.platforms.other_platforms import (
    SlackConnector, DisqusConnector, GitLabConnector,
    DevtoConnector, HashnodeConnector, WordPressConnector,
    NotionConnector, TumblrConnector, TrelloConnector,
    StackOverflowConnector, HackerNewsConnector,
)


# Registry of all platform connectors
CONNECTOR_REGISTRY = {
    "reddit": RedditConnector,
    "twitter": TwitterConnector,
    "youtube": YouTubeConnector,
    "discord": DiscordConnector,
    "telegram": TelegramConnector,
    "github": GitHubConnector,
    "linkedin": LinkedInConnector,
    "mastodon": MastodonConnector,
    "bluesky": BlueskyConnector,
    "slack": SlackConnector,
    "disqus": DisqusConnector,
    "gitlab": GitLabConnector,
    "devto": DevtoConnector,
    "hashnode": HashnodeConnector,
    "wordpress": WordPressConnector,
    "notion": NotionConnector,
    "tumblr": TumblrConnector,
    "trello": TrelloConnector,
    "stackoverflow": StackOverflowConnector,
    "hackernews": HackerNewsConnector,
}


def create_connector(platform: str, credentials: dict) -> Optional[PlatformConnector]:
    """
    Factory: creates a platform connector with the right credentials
    and any developer-level API keys from settings.
    """
    cls = CONNECTOR_REGISTRY.get(platform)
    if not cls:
        print(f"No connector for platform: {platform}")
        return None

    # Some connectors need developer-level keys alongside user credentials
    extra_kwargs = _get_platform_kwargs(platform)

    try:
        connector = cls(credentials, **extra_kwargs)
        if connector.authenticate():
            return connector
        else:
            print(f"Auth failed for {platform}")
            return None
    except Exception as e:
        print(f"Failed to create {platform} connector: {e}")
        return None


def _get_platform_kwargs(platform: str) -> dict:
    """Get developer-level API keys from settings for platforms that need them."""
    kwargs = {
        "reddit": {
            "client_id": settings.reddit_client_id,
            "client_secret": settings.reddit_client_secret,
        },
        "twitter": {
            "api_key": settings.twitter_api_key,
            "api_secret": settings.twitter_api_secret,
        },
        "youtube": {
            "api_key": settings.youtube_api_key,
        },
        "mastodon": {
            "instance_url": settings.mastodon_instance_url,
        },
        "disqus": {
            "api_key": settings.disqus_api_key,
            "api_secret": settings.disqus_api_secret,
        },
    }
    return kwargs.get(platform, {})


def get_all_connectors(user_connections: list) -> dict:
    """
    Given a list of PlatformConnection ORM objects,
    create and authenticate all connectors.
    Returns {platform_name: connector_instance}
    """
    from routers.platforms import decrypt_credentials

    connectors = {}
    for conn in user_connections:
        platform = conn.platform.value if hasattr(conn.platform, 'value') else conn.platform
        credentials = decrypt_credentials(conn.encrypted_credentials)
        connector = create_connector(platform, credentials)
        if connector:
            connectors[platform] = connector

    return connectors
