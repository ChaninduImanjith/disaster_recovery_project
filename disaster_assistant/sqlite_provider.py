"""SQLite-backed live data provider with CSV seeding and operator CRUD."""

import csv
import sqlite3
from datetime import datetime, timezone
from pathlib import Path

from .config import DATA_DIR


class SqliteDataProvider:
    """Persistent SQLite DataProvider seeded from the supplied CSV data pack."""

    TABLES = ("incident_status", "issue_rules", "relief_points", "safety_guidance", "emergency_contacts")

    def __init__(self, db_path: Path, data_dir: Path = DATA_DIR) -> None:
        self.db_path = db_path
        self.data_dir = data_dir
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self._init_and_seed()

    def _connect(self) -> sqlite3.Connection:
        conn = sqlite3.connect(str(self.db_path))
        conn.row_factory = sqlite3.Row
        return conn

    def _init_and_seed(self) -> None:
        with self._connect() as conn:
            for table in self.TABLES:
                csv_path = self.data_dir / f"{table}.csv"
                if not csv_path.is_file():
                    continue
                with csv_path.open("r", encoding="utf-8-sig", newline="") as f:
                    reader = csv.DictReader(f)
                    columns = reader.fieldnames or []
                    rows = list(reader)

                if not columns:
                    continue

                col_defs = ", ".join(f'"{col}" TEXT' for col in columns)
                pk = columns[0]
                conn.execute(
                    f'CREATE TABLE IF NOT EXISTS "{table}" ({col_defs}, PRIMARY KEY ("{pk}"))'
                )

                existing = conn.execute(f'SELECT COUNT(*) FROM "{table}"').fetchone()[0]
                if existing == 0 and rows:
                    placeholders = ", ".join("?" for _ in columns)
                    col_list = ", ".join(f'"{col}"' for col in columns)
                    conn.executemany(
                        f'INSERT OR IGNORE INTO "{table}" ({col_list}) VALUES ({placeholders})',
                        [[row.get(col, "") for col in columns] for row in rows],
                    )
            conn.commit()

    def load_records(self, dataset_name: str) -> list[dict]:
        table = dataset_name.removesuffix(".csv")
        if table not in self.TABLES:
            return []
        with self._connect() as conn:
            rows = conn.execute(f'SELECT * FROM "{table}"').fetchall()
            return [dict(row) for row in rows]

    def upsert_incident(
        self,
        incident_id: str,
        area: str,
        incident_type: str,
        status: str,
        priority: str,
        summary: str,
        source_id: str = "LIVE-EOC",
    ) -> dict:
        now_iso = datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M")
        effective_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        record = {
            "incident_id": incident_id,
            "area": area,
            "incident_type": incident_type,
            "status": status,
            "priority": priority,
            "summary": summary,
            "recorded_update": now_iso,
            "source_id": source_id,
            "effective_date": effective_date,
            "data_status": "LIVE-RECORD",
        }
        with self._connect() as conn:
            conn.execute(
                """
                INSERT INTO incident_status (
                    incident_id, area, incident_type, status, priority,
                    summary, recorded_update, source_id, effective_date, data_status
                ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                ON CONFLICT(incident_id) DO UPDATE SET
                    area = excluded.area,
                    incident_type = excluded.incident_type,
                    status = excluded.status,
                    priority = excluded.priority,
                    summary = excluded.summary,
                    recorded_update = excluded.recorded_update,
                    source_id = excluded.source_id,
                    effective_date = excluded.effective_date,
                    data_status = excluded.data_status
                """,
                tuple(record.values()),
            )
            conn.commit()
        return record

    def update_relief_point_status(self, relief_id: str, recorded_status: str) -> dict | None:
        effective_date = datetime.now(timezone.utc).strftime("%Y-%m-%d")
        with self._connect() as conn:
            cur = conn.execute(
                """
                UPDATE relief_points
                SET recorded_status = ?, effective_date = ?, data_status = 'LIVE-RECORD'
                WHERE relief_id = ?
                """,
                (recorded_status, effective_date, relief_id),
            )
            conn.commit()
            if cur.rowcount == 0:
                return None
            row = conn.execute(
                "SELECT * FROM relief_points WHERE relief_id = ?",
                (relief_id,),
            ).fetchone()
            return dict(row) if row else None
