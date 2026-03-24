"""Auto-delete scheduler — checks for expired posts and deletes them."""

from datetime import datetime
from sqlalchemy.orm import Session

from database import SessionLocal
from models import PostRecord, PostStatus, PlatformConnection, Campaign
from routers.platforms import decrypt_credentials


def get_platform_connector(platform: str, credentials: dict):
    """Factory function to get the right connector for a platform."""
    from services.connector_factory import create_connector
    return create_connector(platform, credentials)


def run_delete_cycle():
    """
    Main scheduler function — runs every hour.
    Finds all posts where delete_at <= now and deletes them.
    """
    db: Session = SessionLocal()
    try:
        now = datetime.utcnow()

        # Find posts due for deletion
        posts_to_delete = (
            db.query(PostRecord)
            .filter(
                PostRecord.delete_at <= now,
                PostRecord.status == PostStatus.POSTED,
            )
            .limit(100)  # Process in batches
            .all()
        )

        if not posts_to_delete:
            return {"deleted": 0, "failed": 0}

        deleted_count = 0
        failed_count = 0

        # Group by campaign to get credentials
        campaign_ids = set(p.campaign_id for p in posts_to_delete)
        campaigns = db.query(Campaign).filter(Campaign.id.in_(campaign_ids)).all()
        campaign_user_map = {c.id: c.user_id for c in campaigns}

        for post in posts_to_delete:
            user_id = campaign_user_map.get(post.campaign_id)
            if not user_id:
                continue

            # Get platform connection for this user
            platform_name = post.platform.value if hasattr(post.platform, 'value') else post.platform
            connection = (
                db.query(PlatformConnection)
                .filter(
                    PlatformConnection.user_id == user_id,
                    PlatformConnection.platform == platform_name,
                    PlatformConnection.is_active == True,
                )
                .first()
            )

            if not connection:
                post.status = PostStatus.DELETE_FAILED
                post.error_message = "Platform not connected"
                failed_count += 1
                continue

            # Decrypt credentials and create connector
            credentials = decrypt_credentials(connection.encrypted_credentials)
            connector = get_platform_connector(platform_name, credentials)

            if not connector:
                post.status = PostStatus.DELETE_FAILED
                post.error_message = f"No connector for {platform_name}"
                failed_count += 1
                continue

            # Attempt deletion
            result = connector.delete_post(post.post_id)
            if result.success:
                post.status = PostStatus.DELETED
                post.deleted_at = datetime.utcnow()
                deleted_count += 1

                # Update campaign counter
                campaign = db.query(Campaign).filter(Campaign.id == post.campaign_id).first()
                if campaign:
                    campaign.posts_deleted = (campaign.posts_deleted or 0) + 1
            else:
                post.retry_count = (post.retry_count or 0) + 1
                if post.retry_count >= 3:
                    post.status = PostStatus.DELETE_FAILED
                    post.error_message = result.error
                    failed_count += 1
                # If under 3 retries, leave as POSTED for next cycle

        db.commit()
        return {"deleted": deleted_count, "failed": failed_count}

    except Exception as e:
        db.rollback()
        print(f"Delete cycle error: {e}")
        return {"deleted": 0, "failed": 0, "error": str(e)}
    finally:
        db.close()
