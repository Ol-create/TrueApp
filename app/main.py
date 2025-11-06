# app/main.py
from fastapi import FastAPI
from mangum import Mangum

from slowapi import Limiter
from slowapi import _rate_limit_exceeded_handler
from slowapi.util import get_remote_address
from slowapi.errors import RateLimitExceeded
from slowapi.middleware import SlowAPIMiddleware

from app.routes import company
from app.db import Base, get_engine

# Create engine for the main (admin) database
engine = get_engine()

# Create all tables in the main DB
Base.metadata.create_all(bind=engine)

# Initialize FastAPI app
app = FastAPI(
    title="TrueVoice Internal API",
    description="Internal API for managing company registration and credentials.",
    version="1.0.0"
)

limiter = Limiter(
    key_func=get_remote_address,
    default_limits=["3/minute"],  # 3 requests per minute per IP
)

app.state.limiter = limiter
app.add_exception_handler(RateLimitExceeded, _rate_limit_exceeded_handler)
app.add_middleware(SlowAPIMiddleware)

# Include company signup and key management routes
app.include_router(company.router, prefix="/v1", tags=["Company"])

# Health check route
@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "internal_api"}

# AWS Lambda handler (for serverless deployment)
handler = Mangum(app)
