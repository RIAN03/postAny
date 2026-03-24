"""Campaign router — create, list, view, cancel campaigns."""

from fastapi import APIRouter, HTTPException, Depends, Query
from sqlalchemy.orm import Session
from datetime import datetime, timedelta
from math import ceil

from database import get_db
from models import Campaign, CampaignStatus, ExpiryMode, PlatformConnection, PostRecord
from schemas import (
    CampaignCreateRequest,
    CampaignResponse,
    CampaignListResponse,
    PostRecordResponse,
    DistributionPreview,
)

router = APIRouter(prefix="/api/campaigns", tags=["Campaigns"])


# ─── Platform daily limits ──────────────────────────────

DAILY_LIMITS = {
    "reddit": 150, "twitter": 300, "youtube": 150,
    "discord": 500, "telegram": 400, "github": 100,
    "linkedin": 50, "mastodon": 300, "bluesky": 300,
    "devto": 50, "hashnode": 50, "gitlab": 100,
    "slack": 500, "disqus": 800, "wordpress": 200,
    "notion": 100, "tumblr": 200, "trello": 100,
    "stackoverflow": 50, "hackernews": 30,
}

DEFAULT_SHARES = {
    "disqus": 0.25, "reddit": 0.15, "discord": 0.12,
    "twitter": 0.10, "youtube": 0.08, "telegram": 0.08,
    "mastodon": 0.05, "bluesky": 0.05, "linkedin": 0.03,
    "github": 0.03, "devto": 0.02, "tumblr": 0.02,
    "wordpress": 0.02,
}


def compute_distribution(target_count: int, connected_platforms: list, manual_dist: dict = None):
    """
    Compute smart distribution with overflow redistribution.
    Returns dict of platform -> allocated count.
    """
    if manual_dist:
        # User specified manual distribution — validate limits
        distribution = {}
        overflow = 0
        for platform, count in manual_dist.items():
            limit = DAILY_LIMITS.get(platform, 50)
            if count > limit:
                overflow += count - limit
                distribution[platform] = limit
            else:
                distribution[platform] = count
        # Redistribute overflow
        if overflow > 0:
            spare = {p: DAILY_LIMITS.get(p, 50) - distribution.get(p, 0)
                     for p in connected_platforms if distribution.get(p, 0) < DAILY_LIMITS.get(p, 50)}
            total_spare = sum(spare.values())
            if total_spare > 0:
                for p, capacity in spare.items():
                    extra = int(overflow * (capacity / total_spare))
                    distribution[p] = distribution.get(p, 0) + extra
        return distribution

    # Auto-distribute based on default shares
    distribution = {}
    remaining_platforms = [p for p in connected_platforms if p in DEFAULT_SHARES]
    
    # Fallback: if connected platforms not in DEFAULT_SHARES, distribute evenly
    if not remaining_platforms:
        remaining_platforms = connected_platforms

    # First pass: allocate by share
    for platform in remaining_platforms:
        share = DEFAULT_SHARES.get(platform, 1.0 / len(remaining_platforms))
        allocated = int(target_count * share)
        limit = DAILY_LIMITS.get(platform, 50)
        distribution[platform] = min(allocated, limit)

    # Check if we're short
    allocated_total = sum(distribution.values())
    shortfall = target_count - allocated_total

    if shortfall > 0:
        # Redistribute shortfall to platforms with spare capacity
        for platform in remaining_platforms:
            if shortfall <= 0:
                break
            limit = DAILY_LIMITS.get(platform, 50)
            spare = limit - distribution.get(platform, 0)
            if spare > 0:
                add = min(spare, shortfall)
                distribution[platform] = distribution.get(platform, 0) + add
                shortfall -= add

    return distribution


def validate_expiry(campaign_data: CampaignCreateRequest, distribution: dict):
    """
    Validate that expiry date is after all posts will be delivered.
    Returns (is_valid, estimated_completion_days, error_message).
    """
    total = campaign_data.target_post_count
    daily_capacity = sum(DAILY_LIMITS.get(p, 50) for p in distribution.keys())
    days_to_post = ceil(total / daily_capacity) if daily_capacity > 0 else 999

    if campaign_data.expiry_mode == "fixed_date" and campaign_data.expiry_date:
        posting_ends = datetime.utcnow() + timedelta(days=days_to_post)
        if campaign_data.expiry_date < posting_ends:
            return False, days_to_post, (
                f"Posts will finish on {posting_ends.strftime('%Y-%m-%d')}. "
                f"Set expiry to at least {(posting_ends + timedelta(days=1)).strftime('%Y-%m-%d')}."
            )

    return True, days_to_post, None


@router.post("/", response_model=CampaignResponse)
async def create_campaign(
    request: CampaignCreateRequest,
    user_id: int = 1,  # TODO: get from JWT
    db: Session = Depends(get_db),
):
    """Create a new campaign with validation."""
    # Get user's connected platforms
    connections = (
        db.query(PlatformConnection)
        .filter(PlatformConnection.user_id == user_id, PlatformConnection.is_active == True)
        .all()
    )
    connected_platforms = [c.platform.value if hasattr(c.platform, 'value') else c.platform for c in connections]

    if not connected_platforms:
        raise HTTPException(
            status_code=400,
            detail="No platforms connected. Connect at least one platform first.",
        )

    # Compute distribution
    distribution = compute_distribution(
        request.target_post_count,
        connected_platforms,
        request.platform_distribution,
    )

    # Validate expiry
    is_valid, days_needed, error_msg = validate_expiry(request, distribution)
    if not is_valid:
        raise HTTPException(status_code=400, detail=error_msg)

    # Calculate estimated completion
    estimated_completion = datetime.utcnow() + timedelta(days=days_needed)

    # Create campaign
    campaign = Campaign(
        user_id=user_id,
        original_text=request.text,
        topic=request.topic,
        location=request.location,
        language=request.language,
        recency_hours=request.recency_hours,
        trending_only=request.trending_only,
        min_relevance_score=request.min_relevance_score,
        ai_variations_enabled=request.ai_variations_enabled,
        target_post_count=request.target_post_count,
        platform_distribution=distribution,
        expiry_mode=request.expiry_mode,
        expiry_value=request.expiry_value,
        expiry_date=request.expiry_date,
        status=CampaignStatus.DRAFT,
        estimated_completion_date=estimated_completion,
    )
    db.add(campaign)
    db.commit()
    db.refresh(campaign)

    return CampaignResponse.model_validate(campaign)


@router.get("/", response_model=CampaignListResponse)
async def list_campaigns(
    user_id: int = 1,
    status: str = None,
    db: Session = Depends(get_db),
):
    """List all campaigns for the user, optionally filtered by status."""
    query = db.query(Campaign).filter(Campaign.user_id == user_id)
    if status:
        query = query.filter(Campaign.status == status)
    campaigns = query.order_by(Campaign.created_at.desc()).all()

    return CampaignListResponse(
        campaigns=[CampaignResponse.model_validate(c) for c in campaigns],
        total=len(campaigns),
    )


@router.get("/{campaign_id}", response_model=CampaignResponse)
async def get_campaign(campaign_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """Get campaign details."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    return CampaignResponse.model_validate(campaign)


@router.get("/{campaign_id}/posts")
async def get_campaign_posts(
    campaign_id: int,
    user_id: int = 1,
    status: str = None,
    db: Session = Depends(get_db),
):
    """Get all posts for a campaign."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    query = db.query(PostRecord).filter(PostRecord.campaign_id == campaign_id)
    if status:
        query = query.filter(PostRecord.status == status)
    posts = query.order_by(PostRecord.created_at.desc()).all()

    return {
        "posts": [PostRecordResponse.model_validate(p) for p in posts],
        "total": len(posts),
    }


@router.post("/{campaign_id}/start")
async def start_campaign(campaign_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """Start running a campaign (queue all posts)."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")
    if campaign.status != CampaignStatus.DRAFT:
        raise HTTPException(status_code=400, detail=f"Campaign is {campaign.status}, can only start DRAFT campaigns")

    campaign.status = CampaignStatus.RUNNING
    campaign.started_at = datetime.utcnow()
    db.commit()

    # Launch campaign execution in background thread
    # In production, this would be a Celery task
    import threading
    from services.campaign_task import execute_campaign
    thread = threading.Thread(target=execute_campaign, args=(campaign_id,), daemon=True)
    thread.start()

    return {"message": "Campaign started", "campaign_id": campaign_id}


@router.post("/{campaign_id}/cancel")
async def cancel_campaign(campaign_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """Cancel a running campaign."""
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    campaign.status = CampaignStatus.CANCELLED
    db.commit()

    return {"message": "Campaign cancelled", "campaign_id": campaign_id}


@router.post("/{campaign_id}/delete-posts")
async def manual_delete_posts(campaign_id: int, user_id: int = 1, db: Session = Depends(get_db)):
    """
    Manually delete ALL posts from a campaign immediately, before auto-expiry.
    This removes every posted comment across all platforms.
    """
    campaign = (
        db.query(Campaign)
        .filter(Campaign.id == campaign_id, Campaign.user_id == user_id)
        .first()
    )
    if not campaign:
        raise HTTPException(status_code=404, detail="Campaign not found")

    # Count posts that are still live
    from models import PostStatus
    live_posts = (
        db.query(PostRecord)
        .filter(PostRecord.campaign_id == campaign_id, PostRecord.status == PostStatus.POSTED)
        .count()
    )

    if live_posts == 0:
        return {"message": "No live posts to delete", "campaign_id": campaign_id}

    # Set all live posts to delete NOW by setting delete_at to the past
    db.query(PostRecord).filter(
        PostRecord.campaign_id == campaign_id,
        PostRecord.status == PostStatus.POSTED,
    ).update({"delete_at": datetime.utcnow()})
    db.commit()

    # Trigger immediate delete cycle in background
    import threading
    from services.scheduler import run_delete_cycle
    thread = threading.Thread(target=run_delete_cycle, daemon=True)
    thread.start()

    return {
        "message": f"Deleting {live_posts} posts now. This may take a few minutes.",
        "campaign_id": campaign_id,
        "posts_queued_for_deletion": live_posts,
    }


@router.get("/preview/distribution")
async def preview_distribution(
    target_count: int = Query(..., ge=1),
    user_id: int = 1,
    db: Session = Depends(get_db),
):
    """Preview how posts will be distributed across platforms before creating a campaign."""
    connections = (
        db.query(PlatformConnection)
        .filter(PlatformConnection.user_id == user_id, PlatformConnection.is_active == True)
        .all()
    )
    connected_platforms = [c.platform.value if hasattr(c.platform, 'value') else c.platform for c in connections]

    if not connected_platforms:
        raise HTTPException(status_code=400, detail="No platforms connected")

    distribution = compute_distribution(target_count, connected_platforms)
    daily_capacity = sum(DAILY_LIMITS.get(p, 50) for p in distribution.keys())
    days_needed = ceil(target_count / daily_capacity) if daily_capacity > 0 else 1

    preview = []
    for platform, allocated in distribution.items():
        limit = DAILY_LIMITS.get(platform, 50)
        preview.append(DistributionPreview(
            platform=platform,
            allocated=allocated,
            daily_limit=limit,
            days_needed=ceil(allocated / limit) if limit > 0 else 1,
        ))

    return {
        "distribution": preview,
        "total_allocated": sum(d.allocated for d in preview),
        "total_days_needed": days_needed,
        "estimated_completion": (datetime.utcnow() + timedelta(days=days_needed)).isoformat(),
    }
