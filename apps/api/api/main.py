"""FastAPI application entry point."""
import structlog
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from api.middleware.correlation import CorrelationIdMiddleware
from api.middleware.logging import configure_logging
from api.routes import health_router, policy_router

# Configure structured logging
configure_logging(json_format=True)
logger = structlog.get_logger()

app = FastAPI(
    title="Secure Policy API",
    version="0.1.0",
    description="Policy evaluation and evidence tracking API",
)

# Add middleware
app.add_middleware(CorrelationIdMiddleware)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Configure properly in production
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include routers
app.include_router(health_router)
app.include_router(policy_router)


@app.on_event("startup")
async def startup_event() -> None:
    """Log application startup."""
    logger.info("application_started", version="0.1.0")
