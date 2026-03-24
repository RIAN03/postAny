"""FastAPI application entry point."""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from apscheduler.schedulers.background import BackgroundScheduler

from config import settings
from database import init_db
from schemas import HealthResponse
from routers import auth, platforms, campaigns

# ─── App Setup ──────────────────────────────────────────

app = FastAPI(
    title="AI Social Poster",
    description="AI-powered tool to post across 20+ platforms with topic targeting, AI variations, and auto-delete.",
    version="1.0.0",
)

# CORS — allow frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=[settings.frontend_url, "http://localhost:5173", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ─── Routers ────────────────────────────────────────────

app.include_router(auth.router)
app.include_router(platforms.router)
app.include_router(campaigns.router)

# ─── Background Scheduler (Auto-Delete) ────────────────

scheduler = BackgroundScheduler()


def start_delete_scheduler():
    """Start the auto-delete scheduler that runs every hour."""
    from services.scheduler import run_delete_cycle

    scheduler.add_job(
        run_delete_cycle,
        "interval",
        hours=1,
        id="auto_delete",
        name="Auto-delete expired posts",
        replace_existing=True,
    )
    scheduler.start()


# ─── Events ─────────────────────────────────────────────

@app.on_event("startup")
async def startup():
    """Initialize database and start schedulers."""
    init_db()
    
    # Seed a default dev user (user_id=1) if not exists
    from database import SessionLocal
    from models import User
    db = SessionLocal()
    try:
        user = db.query(User).filter(User.id == 1).first()
        if not user:
            user = User(
                id=1,
                google_id="dev-user",
                email="dev@socialpost.local",
                name="Dev User",
            )
            db.add(user)
            db.commit()
            print("Created default dev user (id=1)")
    except Exception as e:
        print(f"Note: Could not seed dev user: {e}")
        db.rollback()
    finally:
        db.close()
    
    start_delete_scheduler()
    print("AI Social Poster is running!")
    print(f"API docs: http://localhost:8000/docs")
    print(f"Frontend: {settings.frontend_url}")


@app.on_event("shutdown")
async def shutdown():
    """Clean up schedulers."""
    scheduler.shutdown()


# ─── Health Check ───────────────────────────────────────

@app.get("/api/health", response_model=HealthResponse, tags=["Health"])
async def health_check():
    return HealthResponse()


@app.get("/", tags=["Root"])
async def root():
    return {
        "app": "AI Social Poster",
        "version": "1.0.0",
        "docs": "/docs",
        "health": "/api/health",
    }


# ─── Run ────────────────────────────────────────────────

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("main:app", host="0.0.0.0", port=8000, reload=True)
