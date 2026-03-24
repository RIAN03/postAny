"""Authentication router — Google OAuth login."""

from fastapi import APIRouter, HTTPException, Depends
from sqlalchemy.orm import Session
from google.oauth2 import id_token
from google.auth.transport import requests as google_requests
from jose import jwt
from datetime import datetime, timedelta

from database import get_db
from config import settings
from models import User
from schemas import GoogleLoginRequest, AuthResponse, UserResponse

router = APIRouter(prefix="/api/auth", tags=["Authentication"])


def create_access_token(user_id: int) -> str:
    """Create a JWT token for the authenticated user."""
    payload = {
        "sub": str(user_id),
        "exp": datetime.utcnow() + timedelta(days=30),
        "iat": datetime.utcnow(),
    }
    return jwt.encode(payload, settings.secret_key, algorithm="HS256")


def get_current_user(token: str = None, db: Session = None) -> User:
    """Decode JWT and get user from DB. Used as a FastAPI dependency."""
    # This will be expanded into a proper dependency
    pass


@router.post("/google", response_model=AuthResponse)
async def google_login(request: GoogleLoginRequest, db: Session = Depends(get_db)):
    """
    Login with Google. Accepts a Google ID token, verifies it,
    creates or retrieves the user, and returns a JWT.
    """
    try:
        # Verify Google ID token
        idinfo = id_token.verify_oauth2_token(
            request.id_token,
            google_requests.Request(),
            settings.google_client_id,
        )

        google_id = idinfo["sub"]
        email = idinfo["email"]
        name = idinfo.get("name", email.split("@")[0])
        avatar = idinfo.get("picture", None)

    except ValueError:
        raise HTTPException(status_code=401, detail="Invalid Google token")

    # Find or create user
    user = db.query(User).filter(User.google_id == google_id).first()
    if not user:
        user = User(
            google_id=google_id,
            email=email,
            name=name,
            avatar_url=avatar,
        )
        db.add(user)
        db.commit()
        db.refresh(user)
    else:
        # Update name/avatar if changed
        user.name = name
        user.avatar_url = avatar
        db.commit()

    # Create JWT
    access_token = create_access_token(user.id)

    return AuthResponse(
        user=UserResponse.model_validate(user),
        access_token=access_token,
    )


@router.get("/me", response_model=UserResponse)
async def get_me(db: Session = Depends(get_db)):
    """Get current user info. Requires JWT in Authorization header."""
    # Placeholder — will be wired up with proper auth dependency
    raise HTTPException(status_code=401, detail="Not authenticated")
