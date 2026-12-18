import csv
import unittest

from disaster_assistant.config import DATA_DIR


class TestDataPack(unittest.TestCase):
    EXPECTED_FILES = (
        "incident_status.csv",
        "issue_rules.csv",
        "relief_points.csv",
        "safety_guidance.csv",
        "knowledge_base.md",
        "source_register.md",
    )

    def test_all_expected_files_exist(self):
        for filename in self.EXPECTED_FILES:
            self.assertTrue((DATA_DIR / filename).is_file(), f"Missing {filename}")

    def test_csv_provenance_columns_non_empty(self):
        csv_files = (
            "incident_status.csv",
            "issue_rules.csv",
            "relief_points.csv",
            "safety_guidance.csv",
        )
        for filename in csv_files:
            with (DATA_DIR / filename).open("r", encoding="utf-8-sig", newline="") as f:
                rows = list(csv.DictReader(f))
            self.assertGreater(len(rows), 0, f"{filename} should not be empty")
            for row in rows:
                self.assertTrue(row.get("source_id"), f"Missing source_id in {filename}")
                self.assertTrue(row.get("effective_date"), f"Missing effective_date in {filename}")
                self.assertEqual(row.get("data_status"), "SUPPLIED-RECORD")


if __name__ == "__main__":
    unittest.main()
