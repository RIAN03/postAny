"""Pydantic schemas for API request/response validation."""

from datetime import datetime
from typing import Optional, Dict, List
from pydantic import BaseModel, Field


# ─── Auth ───────────────────────────────────────────────

class GoogleLoginRequest(BaseModel):
    id_token: str = Field(..., description="Google ID token from frontend")


class UserResponse(BaseModel):
    id: int
    email: str
    name: str
    avatar_url: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AuthResponse(BaseModel):
    user: UserResponse
    access_token: str
    token_type: str = "bearer"


# ─── Platform Connections ────────────────────────────────

class PlatformConnectRequest(BaseModel):
    platform: str = Field(..., description="Platform name (e.g. reddit, twitter)")
    credentials: Dict[str, str] = Field(..., description="Platform credentials (tokens, keys)")
    platform_username: Optional[str] = None


class PlatformConnectionResponse(BaseModel):
    id: int
    platform: str
    platform_username: Optional[str] = None
    is_active: bool
    connected_at: datetime

    class Config:
        from_attributes = True


class PlatformListResponse(BaseModel):
    connections: List[PlatformConnectionResponse]
    total: int


# ─── Campaigns ──────────────────────────────────────────

class CampaignCreateRequest(BaseModel):
    # Content
    text: str = Field(..., min_length=1, max_length=5000, description="Text to post")
    topic: str = Field(..., min_length=1, max_length=200, description="Topic filter (e.g. F1)")

    # Filters
    location: Optional[str] = Field(None, description="Location filter (e.g. India)")
    language: str = Field("en", description="Language code (e.g. en, hi)")
    recency_hours: int = Field(24, ge=1, le=720, description="Only discussions from last N hours")
    trending_only: bool = Field(False, description="Only target trending discussions")
    min_relevance_score: float = Field(0.7, ge=0.0, le=1.0, description="Min AI relevance score")
    ai_variations_enabled: bool = Field(True, description="Generate text variations per post")

    # Post count & distribution
    target_post_count: int = Field(..., ge=1, le=10000, description="Total posts to make")
    platform_distribution: Optional[Dict[str, int]] = Field(
        None, description="Manual per-platform distribution"
    )

    # Expiry
    expiry_mode: str = Field("days_after_last_post", description="Expiry calculation mode")
    expiry_value: int = Field(7, ge=1, le=365, description="Days until expiry")
    expiry_date: Optional[datetime] = Field(None, description="Fixed expiry date")


class CampaignResponse(BaseModel):
    id: int
    original_text: str
    topic: str
    location: Optional[str] = None
    language: str
    recency_hours: int
    trending_only: bool
    min_relevance_score: float
    ai_variations_enabled: bool
    target_post_count: int
    platform_distribution: Optional[Dict[str, int]] = None
    expiry_mode: str
    expiry_value: int
    status: str
    posts_completed: int
    posts_failed: int
    posts_deleted: int
    estimated_completion_date: Optional[datetime] = None
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    created_at: datetime

    class Config:
        from_attributes = True


class CampaignListResponse(BaseModel):
    campaigns: List[CampaignResponse]
    total: int


# ─── Posts ──────────────────────────────────────────────

class PostRecordResponse(BaseModel):
    id: int
    platform: str
    target_url: Optional[str] = None
    posted_text: str
    post_url: Optional[str] = None
    status: str
    posted_at: Optional[datetime] = None
    delete_at: Optional[datetime] = None
    deleted_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


# ─── General ────────────────────────────────────────────

class HealthResponse(BaseModel):
    status: str = "ok"
    version: str = "1.0.0"
    platforms_supported: int = 20


class ErrorResponse(BaseModel):
    detail: str


class DistributionPreview(BaseModel):
    """Shows how posts will be distributed before campaign starts."""
    platform: str
    allocated: int
    daily_limit: int
    days_needed: int
    overflow: int = 0
