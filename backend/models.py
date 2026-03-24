"""SQLAlchemy ORM models for all core entities."""

import enum
from datetime import datetime
from sqlalchemy import (
    Column, Integer, String, Text, DateTime, Float,
    Boolean, Enum, ForeignKey, JSON
)
from sqlalchemy.orm import relationship
from database import Base


# ─── Enums ──────────────────────────────────────────────

class PlatformName(str, enum.Enum):
    REDDIT = "reddit"
    TWITTER = "twitter"
    YOUTUBE = "youtube"
    DISCORD = "discord"
    TELEGRAM = "telegram"
    GITHUB = "github"
    LINKEDIN = "linkedin"
    MASTODON = "mastodon"
    BLUESKY = "bluesky"
    DEVTO = "devto"
    HASHNODE = "hashnode"
    GITLAB = "gitlab"
    SLACK = "slack"
    DISQUS = "disqus"
    WORDPRESS = "wordpress"
    NOTION = "notion"
    TUMBLR = "tumblr"
    TRELLO = "trello"
    STACKOVERFLOW = "stackoverflow"
    HACKER_NEWS = "hackernews"


class CampaignStatus(str, enum.Enum):
    DRAFT = "draft"
    RUNNING = "running"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"


class PostStatus(str, enum.Enum):
    QUEUED = "queued"
    POSTED = "posted"
    FAILED = "failed"
    DELETED = "deleted"
    DELETE_FAILED = "delete_failed"


class ExpiryMode(str, enum.Enum):
    FIXED_DATE = "fixed_date"
    DAYS_AFTER_LAST_POST = "days_after_last_post"
    DAYS_AFTER_FIRST_POST = "days_after_first_post"
    NEVER = "never"


# ─── Models ─────────────────────────────────────────────

class User(Base):
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    google_id = Column(String(255), unique=True, index=True, nullable=False)
    email = Column(String(255), unique=True, index=True, nullable=False)
    name = Column(String(255), nullable=False)
    avatar_url = Column(String(500), nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    platform_connections = relationship("PlatformConnection", back_populates="user", cascade="all, delete-orphan")
    campaigns = relationship("Campaign", back_populates="user", cascade="all, delete-orphan")


class PlatformConnection(Base):
    __tablename__ = "platform_connections"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)
    platform = Column(Enum(PlatformName), nullable=False)
    
    # Encrypted tokens stored as JSON string
    encrypted_credentials = Column(Text, nullable=False)
    
    # Display info
    platform_username = Column(String(255), nullable=True)
    platform_user_id = Column(String(255), nullable=True)
    
    is_active = Column(Boolean, default=True)
    connected_at = Column(DateTime, default=datetime.utcnow)
    last_used_at = Column(DateTime, nullable=True)

    # Relationships
    user = relationship("User", back_populates="platform_connections")


class Campaign(Base):
    __tablename__ = "campaigns"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Content
    original_text = Column(Text, nullable=False)
    topic = Column(String(255), nullable=False)

    # Filters
    location = Column(String(255), nullable=True)
    language = Column(String(50), default="en")
    recency_hours = Column(Integer, default=24)  # Only discussions from last N hours
    trending_only = Column(Boolean, default=False)
    min_relevance_score = Column(Float, default=0.7)  # 0.0 - 1.0
    ai_variations_enabled = Column(Boolean, default=True)

    # Post count & distribution
    target_post_count = Column(Integer, nullable=False)
    platform_distribution = Column(JSON, nullable=True)  # e.g. {"reddit": 20, "youtube": 10}

    # Expiry
    expiry_mode = Column(Enum(ExpiryMode), default=ExpiryMode.DAYS_AFTER_LAST_POST)
    expiry_value = Column(Integer, default=7)  # days or specific date as timestamp
    expiry_date = Column(DateTime, nullable=True)  # for FIXED_DATE mode

    # Status
    status = Column(Enum(CampaignStatus), default=CampaignStatus.DRAFT)
    posts_completed = Column(Integer, default=0)
    posts_failed = Column(Integer, default=0)
    posts_deleted = Column(Integer, default=0)

    # Scheduling
    estimated_completion_date = Column(DateTime, nullable=True)
    started_at = Column(DateTime, nullable=True)
    completed_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    user = relationship("User", back_populates="campaigns")
    posts = relationship("PostRecord", back_populates="campaign", cascade="all, delete-orphan")


class PostRecord(Base):
    __tablename__ = "post_records"

    id = Column(Integer, primary_key=True, index=True)
    campaign_id = Column(Integer, ForeignKey("campaigns.id"), nullable=False)

    # Platform info
    platform = Column(Enum(PlatformName), nullable=False)
    target_url = Column(Text, nullable=True)  # URL of the discussion/post replied to
    target_id = Column(String(255), nullable=True)  # Platform-specific ID of target

    # Our post info
    posted_text = Column(Text, nullable=False)  # The actual variation posted
    post_id = Column(String(255), nullable=True)  # Platform ID of our post/comment
    post_url = Column(Text, nullable=True)  # URL to our posted comment

    # Timing
    status = Column(Enum(PostStatus), default=PostStatus.QUEUED)
    posted_at = Column(DateTime, nullable=True)
    delete_at = Column(DateTime, nullable=True)
    deleted_at = Column(DateTime, nullable=True)

    # Error tracking
    error_message = Column(Text, nullable=True)
    retry_count = Column(Integer, default=0)

    created_at = Column(DateTime, default=datetime.utcnow)

    # Relationships
    campaign = relationship("Campaign", back_populates="posts")
