"""
Initialize the FastAPI application.
"""

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api import generator_router
from app.logging_config import configure_logging

def create_app():
    """Create and configure the FastAPI application."""
    logger = configure_logging()
    logger.info("Creating FastAPI application")

    app = FastAPI(title="Bidding Estimator API")

    # Configure CORS
    app.add_middleware(
        CORSMiddleware,
        allow_origins=[
            "http://localhost:5173",
            "http://localhost:5174",
            "http://localhost:5175",
        ],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(generator_router, prefix="/api")

    return app
