"""Campaign execution task — runs a full campaign from start to finish.

This is the main orchestration module that:
1. Gets user's connected platforms + credentials
2. Creates connectors via the factory
3. Discovers relevant discussions
4. Generates AI text variations
5. Posts with smart delays
6. Records all posts in the DB for auto-delete
"""

from datetime import datetime, timedelta
from sqlalchemy.orm import Session

from database import SessionLocal
from models import Campaign, CampaignStatus, PostRecord, PostStatus, PlatformConnection
from services.connector_factory import get_all_connectors
from services.ai_engine import AIEngine
from services.campaign_engine import CampaignEngine


def execute_campaign(campaign_id: int):
    """
    Main entry point — executes a full campaign.
    Called by the campaign start endpoint (will be a Celery task in production).
    """
    db: Session = SessionLocal()
    try:
        # 1. Load campaign
        campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
        if not campaign or campaign.status != CampaignStatus.RUNNING:
            return {"error": "Campaign not found or not running"}

        user_id = campaign.user_id

        # 2. Get user's connected platforms
        connections = (
            db.query(PlatformConnection)
            .filter(PlatformConnection.user_id == user_id, PlatformConnection.is_active == True)
            .all()
        )
        if not connections:
            campaign.status = CampaignStatus.CANCELLED
            db.commit()
            return {"error": "No platforms connected"}

        # 3. Create connectors
        connectors = get_all_connectors(connections)
        if not connectors:
            campaign.status = CampaignStatus.CANCELLED
            db.commit()
            return {"error": "Failed to authenticate any platform"}

        # 4. Initialize AI engine and campaign engine
        ai_engine = AIEngine()
        engine = CampaignEngine(connectors, ai_engine)

        # 5. Parse distribution
        distribution = campaign.platform_distribution or {}
        # Filter to only connected+authenticated platforms
        distribution = {p: c for p, c in distribution.items() if p in connectors}

        if not distribution:
            campaign.status = CampaignStatus.CANCELLED
            db.commit()
            return {"error": "No connected platforms match distribution"}

        # 6. Discover relevant discussions
        discovered = engine.discover(
            topic=campaign.topic,
            distribution=distribution,
            recency_hours=campaign.recency_hours,
            location=campaign.location,
            language=campaign.language,
            trending_only=campaign.trending_only,
            min_relevance=campaign.min_relevance_score,
        )

        total_targets = sum(len(posts) for posts in discovered.values())
        if total_targets == 0:
            campaign.status = CampaignStatus.COMPLETED
            campaign.completed_at = datetime.utcnow()
            db.commit()
            return {"message": "No relevant discussions found", "posts": 0}

        # 7. Generate text variations
        variations = engine.generate_variations(
            text=campaign.original_text,
            total_count=total_targets,
            topic=campaign.topic,
            enabled=campaign.ai_variations_enabled,
        )

        # 8. Post with callbacks to save each result
        def on_post_complete(post_data: dict):
            """Save each posted comment to the database."""
            delete_at = engine.calculate_delete_at(
                posted_at=datetime.utcnow(),
                expiry_mode=campaign.expiry_mode.value if hasattr(campaign.expiry_mode, 'value') else campaign.expiry_mode,
                expiry_value=campaign.expiry_value,
                campaign_started_at=campaign.started_at,
            )

            record = PostRecord(
                campaign_id=campaign.id,
                platform=post_data["platform"],
                target_url=post_data.get("target_url"),
                target_id=post_data.get("target_id"),
                posted_text=post_data.get("posted_text", ""),
                post_id=post_data.get("post_id"),
                post_url=post_data.get("post_url"),
                status=PostStatus.POSTED if post_data["success"] else PostStatus.FAILED,
                posted_at=datetime.utcnow() if post_data["success"] else None,
                delete_at=delete_at if post_data["success"] else None,
                error_message=post_data.get("error"),
            )
            db.add(record)

            # Update campaign counters
            if post_data["success"]:
                campaign.posts_completed = (campaign.posts_completed or 0) + 1
            else:
                campaign.posts_failed = (campaign.posts_failed or 0) + 1

            db.commit()

        # Execute all posts
        results = engine.execute_posts(discovered, variations, on_post_complete=on_post_complete)

        # 9. Mark campaign completed
        campaign.status = CampaignStatus.COMPLETED
        campaign.completed_at = datetime.utcnow()

        # Recalculate delete_at for "days_after_last_post" mode
        expiry_mode = campaign.expiry_mode.value if hasattr(campaign.expiry_mode, 'value') else campaign.expiry_mode
        if expiry_mode == "days_after_last_post":
            new_delete_at = datetime.utcnow() + timedelta(days=campaign.expiry_value)
            db.query(PostRecord).filter(
                PostRecord.campaign_id == campaign.id,
                PostRecord.status == PostStatus.POSTED,
            ).update({"delete_at": new_delete_at})

        db.commit()

        return {
            "message": "Campaign completed",
            "total_posted": campaign.posts_completed,
            "total_failed": campaign.posts_failed,
        }

    except Exception as e:
        import traceback
        traceback.print_exc()
        db.rollback()
        # Mark campaign as failed
        try:
            campaign = db.query(Campaign).filter(Campaign.id == campaign_id).first()
            if campaign:
                campaign.status = CampaignStatus.CANCELLED
                db.commit()
        except:
            pass
        print(f"Campaign execution error: {e}")
        return {"error": str(e)}
    finally:
        db.close()
