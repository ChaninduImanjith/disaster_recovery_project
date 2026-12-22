import unittest

from disaster_assistant.data_provider import (
    CsvDataProvider,
    get_active_provider,
    set_active_provider,
)
from disaster_assistant.disaster_tools import lookup_incident


class _FakeProvider:
    def load_records(self, dataset_name: str) -> list[dict]:
        if dataset_name == "incident_status.csv":
            return [
                {
                    "incident_id": "INC-TEST",
                    "area": "Colombo",
                    "incident_type": "flood",
                    "status": "monitoring",
                    "priority": "high",
                    "summary": "Mocked test record",
                    "recorded_update": "2026-12-28T10:00",
                    "source_id": "DR-TEST",
                    "effective_date": "2026-12-28",
                    "data_status": "SUPPLIED-RECORD",
                }
            ]
        return []


class TestDataProvider(unittest.TestCase):
    def tearDown(self):
        set_active_provider(CsvDataProvider())

    def test_custom_provider_override_and_restore(self):
        original = get_active_provider()
        self.assertIsInstance(original, CsvDataProvider)

        set_active_provider(_FakeProvider())
        res = lookup_incident("Colombo", "flood")
        self.assertEqual(res["status"], "found")
        self.assertEqual(res["record"]["incident_id"], "INC-TEST")


if __name__ == "__main__":
    unittest.main()
