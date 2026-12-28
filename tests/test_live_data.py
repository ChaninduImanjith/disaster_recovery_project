import tempfile
import unittest
from pathlib import Path
from unittest.mock import MagicMock, patch

from fastapi.testclient import TestClient

from api.main import app
from disaster_assistant.data_provider import CsvDataProvider, set_active_provider
from disaster_assistant.live_weather import clear_weather_cache, fetch_live_weather
from disaster_assistant.sqlite_provider import SqliteDataProvider


class TestLiveDataAndWeather(unittest.TestCase):
    def setUp(self):
        self.tmp_dir = tempfile.TemporaryDirectory()
        self.db_path = Path(self.tmp_dir.name) / "test_live.db"
        self.provider = SqliteDataProvider(db_path=self.db_path)
        set_active_provider(self.provider)
        clear_weather_cache()
        self.client = TestClient(app)

    def tearDown(self):
        set_active_provider(CsvDataProvider())
        clear_weather_cache()
        self.tmp_dir.cleanup()

    def test_sqlite_provider_seeded_and_upsert(self):
        incidents = self.provider.load_records("incident_status.csv")
        self.assertGreaterEqual(len(incidents), 14)

        saved = self.provider.upsert_incident(
            incident_id="INC-LIVE-001",
            area="Colombo",
            incident_type="flood",
            status="active_alert",
            priority="critical",
            summary="Live gauge overflow reported",
        )
        self.assertEqual(saved["data_status"], "LIVE-RECORD")
        updated = self.provider.load_records("incident_status.csv")
        self.assertTrue(any(r["incident_id"] == "INC-LIVE-001" for r in updated))

    def test_operator_endpoints_auth_and_persistence(self):
        unauth = self.client.post(
            "/api/incidents",
            json={
                "incident_id": "INC-999",
                "area": "Galle",
                "incident_type": "flood",
                "status": "active",
                "priority": "high",
                "summary": "Unauthorized test",
            },
        )
        self.assertEqual(unauth.status_code, 401)

        ok_post = self.client.post(
            "/api/incidents",
            headers={"X-Admin-Key": "dev-eoc-key"},
            json={
                "incident_id": "INC-999",
                "area": "Galle",
                "incident_type": "flood",
                "status": "active",
                "priority": "critical",
                "summary": "Live coastal surge reported by EOC",
            },
        )
        self.assertEqual(ok_post.status_code, 201)
        self.assertEqual(ok_post.json()["record"]["data_status"], "LIVE-RECORD")

        ov = self.client.get("/api/overview")
        self.assertEqual(ov.json()["data_status"], "LIVE-FEED")

        ok_patch = self.client.patch(
            "/api/relief-points/RP-001",
            headers={"X-Admin-Key": "dev-eoc-key"},
            json={"recorded_status": "near_capacity"},
        )
        self.assertEqual(ok_patch.status_code, 200)
        self.assertEqual(ok_patch.json()["record"]["recorded_status"], "near_capacity")

    @patch("disaster_assistant.live_weather.httpx.Client")
    def test_live_weather_mocked_and_fallback(self, mock_client_cls):
        mock_resp = MagicMock()
        mock_resp.json.return_value = [
            {"current": {"temperature_2m": 29.4, "precipitation": 16.5, "time": "2026-12-28T12:00"}}
            for _ in range(9)
        ]
        mock_resp.raise_for_status.return_value = None
        mock_client = MagicMock()
        mock_client.__enter__.return_value = mock_client
        mock_client.get.return_value = mock_resp
        mock_client_cls.return_value = mock_client

        live = fetch_live_weather()
        self.assertEqual(live["status"], "live")
        self.assertEqual(len(live["districts"]), 9)
        self.assertEqual(live["districts"][0]["risk_level"], "high_rain_alert")

        clear_weather_cache()
        mock_client.get.side_effect = RuntimeError("network disabled")
        fallback = fetch_live_weather()
        self.assertEqual(fallback["status"], "fallback")
        self.assertEqual(len(fallback["districts"]), 9)


if __name__ == "__main__":
    unittest.main()
