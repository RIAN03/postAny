"""Platform connections router — connect/disconnect/list user platform accounts."""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from cryptography.fernet import Fernet
import json
from datetime import datetime

from database import get_db
from config import settings
from models import PlatformConnection, PlatformName
from schemas import (
    PlatformConnectRequest,
    PlatformConnectionResponse,
    PlatformListResponse,
)

router = APIRouter(prefix="/api/platforms", tags=["Platform Connections"])


# ─── Encryption helpers ─────────────────────────────────

def _get_cipher():
    """Get Fernet cipher for encrypting/decrypting platform tokens."""
    key = settings.encryption_key
    if not key or key == "your-fernet-key-here":
        # Auto-generate a key if not configured
        key = Fernet.generate_key().decode()
        print(f"WARNING: No valid ENCRYPTION_KEY set. Generated temporary key. Add this to .env: ENCRYPTION_KEY={key}")
    try:
        # Make sure key is properly padded base64
        return Fernet(key.encode() if isinstance(key, str) else key)
    except Exception:
        # Key is malformed — generate a new one
        key = Fernet.generate_key().decode()
        print(f"WARNING: ENCRYPTION_KEY is invalid. Generated temporary key. Add this to .env: ENCRYPTION_KEY={key}")
        return Fernet(key.encode())


def encrypt_credentials(credentials: dict) -> str:
    """Encrypt platform credentials before storing in DB."""
    cipher = _get_cipher()
    return cipher.encrypt(json.dumps(credentials).encode()).decode()


def decrypt_credentials(encrypted: str) -> dict:
    """Decrypt platform credentials from DB."""
    cipher = _get_cipher()
    return json.loads(cipher.decrypt(encrypted.encode()).decode())


# ─── Platform info ──────────────────────────────────────

PLATFORM_INFO = {
    "reddit": {"name": "Reddit", "auth_type": "oauth2", "daily_limit": 150},
    "twitter": {"name": "Twitter/X", "auth_type": "oauth2", "daily_limit": 300},
    "youtube": {"name": "YouTube", "auth_type": "oauth2", "daily_limit": 150},
    "discord": {"name": "Discord", "auth_type": "token", "daily_limit": 500},
    "telegram": {"name": "Telegram", "auth_type": "token", "daily_limit": 400},
    "github": {"name": "GitHub", "auth_type": "token", "daily_limit": 100},
    "linkedin": {"name": "LinkedIn", "auth_type": "oauth2", "daily_limit": 50},
    "mastodon": {"name": "Mastodon", "auth_type": "oauth2", "daily_limit": 300},
    "bluesky": {"name": "Bluesky", "auth_type": "password", "daily_limit": 300},
    "devto": {"name": "Dev.to", "auth_type": "token", "daily_limit": 50},
    "hashnode": {"name": "Hashnode", "auth_type": "token", "daily_limit": 50},
    "gitlab": {"name": "GitLab", "auth_type": "token", "daily_limit": 100},
    "slack": {"name": "Slack", "auth_type": "oauth2", "daily_limit": 500},
    "disqus": {"name": "Disqus", "auth_type": "oauth2", "daily_limit": 800},
    "wordpress": {"name": "WordPress", "auth_type": "password", "daily_limit": 200},
    "notion": {"name": "Notion", "auth_type": "token", "daily_limit": 100},
    "tumblr": {"name": "Tumblr", "auth_type": "oauth2", "daily_limit": 200},
    "trello": {"name": "Trello", "auth_type": "token", "daily_limit": 100},
    "stackoverflow": {"name": "Stack Overflow", "auth_type": "oauth2", "daily_limit": 50},
    "hackernews": {"name": "Hacker News", "auth_type": "cookie", "daily_limit": 30},
}


@router.get("/available")
async def list_available_platforms():
    """List all 20 supported platforms with their auth type and daily limits."""
    return {"platforms": PLATFORM_INFO}


@router.get("/connected", response_model=PlatformListResponse)
async def list_connected_platforms(
    user_id: int = 1,  # TODO: get from JWT
    db: Session = Depends(get_db),
):
    """List all platforms the user has connected."""
    connections = (
        db.query(PlatformConnection)
        .filter(
            PlatformConnection.user_id == user_id,
            PlatformConnection.is_active == True,
        )
        .all()
    )
    return PlatformListResponse(
        connections=[PlatformConnectionResponse.model_validate(c) for c in connections],
        total=len(connections),
    )


@router.post("/connect", response_model=PlatformConnectionResponse)
async def connect_platform(
    request: PlatformConnectRequest,
    user_id: int = 1,  # TODO: get from JWT
    db: Session = Depends(get_db),
):
    """Connect a platform account. Credentials are encrypted before storage."""
    import traceback
    try:
        # Validate platform name
        if request.platform not in PLATFORM_INFO:
            raise HTTPException(
                status_code=400,
                detail=f"Unknown platform: {request.platform}. Supported: {list(PLATFORM_INFO.keys())}",
            )

        # Check if already connected
        existing = (
            db.query(PlatformConnection)
            .filter(
                PlatformConnection.user_id == user_id,
                PlatformConnection.platform == request.platform,
                PlatformConnection.is_active == True,
            )
            .first()
        )
        if existing:
            raise HTTPException(
                status_code=400,
                detail=f"Platform {request.platform} is already connected. Disconnect first to reconnect.",
            )

        # Encrypt and store credentials
        encrypted = encrypt_credentials(request.credentials)
        connection = PlatformConnection(
            user_id=user_id,
            platform=request.platform,
            encrypted_credentials=encrypted,
            platform_username=request.platform_username or "",
        )
        db.add(connection)
        db.commit()
        db.refresh(connection)

        return PlatformConnectionResponse.model_validate(connection)
    except HTTPException:
        raise
    except Exception as e:
        traceback.print_exc()
        db.rollback()
        raise HTTPException(status_code=500, detail=f"Failed to connect: {str(e)}")



@router.delete("/disconnect/{platform}")
async def disconnect_platform(
    platform: str,
    user_id: int = 1,  # TODO: get from JWT
    db: Session = Depends(get_db),
):
    """Disconnect a platform (soft delete — marks as inactive)."""
    connection = (
        db.query(PlatformConnection)
        .filter(
            PlatformConnection.user_id == user_id,
            PlatformConnection.platform == platform,
            PlatformConnection.is_active == True,
        )
        .first()
    )
    if not connection:
        raise HTTPException(status_code=404, detail=f"Platform {platform} is not connected")

    connection.is_active = False
    db.commit()

    return {"message": f"{platform} disconnected successfully"}
