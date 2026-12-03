"""Pluggable data provider abstraction with CSV data-pack default."""

import csv
from pathlib import Path
from typing import Protocol

from .config import DATA_DIR


class DataProvider(Protocol):
    """Protocol for reading disaster recovery datasets."""

    def load_records(self, dataset_name: str) -> list[dict]:
        """Load records for a given dataset name (e.g., 'incident_status.csv')."""
        ...


class CsvDataProvider:
    """Default data provider backed by the local CSV data_pack directory."""

    def __init__(self, data_dir: Path = DATA_DIR) -> None:
        self.data_dir = data_dir

    def load_records(self, dataset_name: str) -> list[dict]:
        file_path = self.data_dir / dataset_name
        with file_path.open("r", encoding="utf-8-sig", newline="") as file:
            return list(csv.DictReader(file))


_active_provider: DataProvider = CsvDataProvider()


def get_active_provider() -> DataProvider:
    """Return the currently active DataProvider instance."""
    return _active_provider


def set_active_provider(provider: DataProvider) -> None:
    """Override the active DataProvider (useful for DB/API backends or tests)."""
    global _active_provider
    _active_provider = provider
