"""Shared configuration for the Sri Lanka Disaster Recovery Assistant."""

import os
from pathlib import Path

DATA_DIR = Path(__file__).parent / "data_pack"

DEFAULT_MODEL = "gemini-3.5-flash-lite"
PRIMARY_MODEL = os.getenv("DISASTER_PRIMARY_MODEL", DEFAULT_MODEL)
SECONDARY_MODEL = os.getenv("DISASTER_SECONDARY_MODEL", DEFAULT_MODEL)

SUPPORTED_AREAS = (
    "Colombo",
    "Ratnapura",
    "Kegalle",
    "Kalutara",
    "Galle",
    "Matara",
    "Kandy",
    "Nuwara Eliya",
    "Badulla",
)
SUPPORTED_INCIDENT_TYPES = ("flood", "landslide", "blocked_route")
FUZZY_AREA_CUTOFF = 0.75
