"""
Application entry point.
"""

import uvicorn

from app import create_app

from app.logging_config import configure_logging

# Configure logging first
logger = configure_logging("DEBUG")

# Create application
app = create_app()

if __name__ == "__main__":
    logger.info("Starting application")
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_config=None,
    )
