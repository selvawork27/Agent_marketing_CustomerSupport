import os
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from config import get_settings
from db.mysql_client import init_db
from api.routes import router

settings = get_settings()

app = FastAPI(
    title="Customer Support Agent",
    description="AI-powered hospital software support powered by CrewAI",
    version="0.1.0",
)

# Static files
app.mount("/static", StaticFiles(directory="static"), name="static")

# Routers
app.include_router(router)


@app.on_event("startup")
async def startup_event():
    print("🚀 Initialising MySQL schema …")
    try:
        init_db()
        print("✅ MySQL ready.")
    except Exception as exc:
        print(f"⚠️  MySQL init failed (check .env): {exc}")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host=settings.app_host,
        port=settings.app_port,
        reload=settings.debug,
    )