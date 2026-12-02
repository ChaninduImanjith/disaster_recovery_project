"""Structured logging configuration for the Disaster Recovery Assistant."""

import logging
import os


def get_logger(name: str) -> logging.Logger:
    """Return a configured logger using DISASTER_LOG_LEVEL (default INFO)."""
    logger = logging.getLogger(name)
    if not logger.handlers:
        handler = logging.StreamHandler()
        formatter = logging.Formatter(
            "%(asctime)s [%(levelname)s] %(name)s: %(message)s"
        )
        handler.setFormatter(formatter)
        logger.addHandler(handler)

    level_name = os.getenv("DISASTER_LOG_LEVEL", "INFO").upper()
    level = getattr(logging, level_name, logging.INFO)
    logger.setLevel(level)
    return logger
