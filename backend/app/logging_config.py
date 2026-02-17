import logging
from logging.config import dictConfig


def configure_logging(level: str = "INFO"):
    log_config = {
        "version": 1,
        "disable_existing_loggers": False,
        "formatters": {
            "standard": {
                "format": "%(asctime)s - %(name)s - %(levelname)s - %(message)s",
                "datefmt": "%Y-%m-%d %H:%M:%S",
            },
        },
        "handlers": {
            "console": {
                "class": "logging.StreamHandler",
                "formatter": "standard",
                "level": level,
                "stream": "ext://sys.stdout",
            },
        },
        "loggers": {
            "": {  # root logger
                "handlers": ["console"],
                "level": level,
            },
            "uvicorn": {
                "handlers": ["console"],
                "level": level,
                "propagate": level == "DEBUG",
            },
            "uvicorn.error": {
                "handlers": ["console"],
                "level": level,
                "propagate": level == "DEBUG",
            },
            "uvicorn.access": {
                "handlers": ["console"],
                "level": level,
                "propagate": level == "DEBUG",
            },
            "app": {  # your app's logger
                "handlers": ["console"],
                "level": level,
                "propagate": level == "DEBUG",
            },
        },
    }
    dictConfig(log_config)
    return logging.getLogger("app")
