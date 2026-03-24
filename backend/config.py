"""Application configuration loaded from environment variables."""

import os
from pydantic_settings import BaseSettings
from dotenv import load_dotenv

load_dotenv()


class Settings(BaseSettings):
    # App
    app_name: str = "AI Social Poster"
    secret_key: str = os.getenv("SECRET_KEY", "dev-secret-key-change-in-production")
    database_url: str = os.getenv("DATABASE_URL", "sqlite:///./socialpost.db")
    frontend_url: str = os.getenv("FRONTEND_URL", "http://localhost:5173")

    # Encryption key for platform tokens
    encryption_key: str = os.getenv("ENCRYPTION_KEY", "")

    # Google OAuth
    google_client_id: str = os.getenv("GOOGLE_CLIENT_ID", "")
    google_client_secret: str = os.getenv("GOOGLE_CLIENT_SECRET", "")

    # AI
    openai_api_key: str = os.getenv("OPENAI_API_KEY", "")

    # Redis
    redis_url: str = os.getenv("REDIS_URL", "redis://localhost:6379/0")

    # Platform credentials (developer-level)
    reddit_client_id: str = os.getenv("REDDIT_CLIENT_ID", "")
    reddit_client_secret: str = os.getenv("REDDIT_CLIENT_SECRET", "")
    twitter_api_key: str = os.getenv("TWITTER_API_KEY", "")
    twitter_api_secret: str = os.getenv("TWITTER_API_SECRET", "")
    youtube_api_key: str = os.getenv("YOUTUBE_API_KEY", "")
    discord_bot_token: str = os.getenv("DISCORD_BOT_TOKEN", "")
    telegram_bot_token: str = os.getenv("TELEGRAM_BOT_TOKEN", "")
    github_client_id: str = os.getenv("GITHUB_CLIENT_ID", "")
    github_client_secret: str = os.getenv("GITHUB_CLIENT_SECRET", "")
    linkedin_client_id: str = os.getenv("LINKEDIN_CLIENT_ID", "")
    linkedin_client_secret: str = os.getenv("LINKEDIN_CLIENT_SECRET", "")
    mastodon_instance_url: str = os.getenv("MASTODON_INSTANCE_URL", "https://mastodon.social")
    disqus_api_key: str = os.getenv("DISQUS_API_KEY", "")
    disqus_api_secret: str = os.getenv("DISQUS_API_SECRET", "")

    class Config:
        env_file = ".env"


settings = Settings()
