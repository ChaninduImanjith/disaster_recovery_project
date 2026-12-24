import unittest

from disaster_assistant.disaster_tools import lookup_incident, lookup_relief_point
from disaster_assistant.localization import suggest_closest_area


class TestFuzzyAndMultiRecord(unittest.TestCase):
    def test_suggest_closest_area_for_typo(self):
        known = ["Colombo", "Ratnapura", "Kegalle", "Kalutara", "Nuwara Eliya"]
        self.assertEqual(suggest_closest_area("Colmbo", known), "Colombo")
        self.assertEqual(suggest_closest_area("Kaluthra", known), "Kalutara")
        self.assertIsNone(suggest_closest_area("Jaffna", known))

    def test_lookup_incident_returns_suggestion_on_typo(self):
        res = lookup_incident("Colmbo", "flood")
        self.assertEqual(res["status"], "not_found")
        self.assertEqual(res.get("suggested_area"), "Colombo")
        self.assertIn("Did you mean 'Colombo'", res["message"])

    def test_lookup_returns_records_list_and_expanded_districts(self):
        inc = lookup_incident("Kalutara", "flood")
        self.assertEqual(inc["status"], "found")
        self.assertEqual(inc["record"]["incident_id"], "INC-007")
        self.assertIsInstance(inc["records"], list)
        self.assertEqual(len(inc["records"]), 1)

        rel = lookup_relief_point("Nuwara Eliya", "temporary_shelter")
        self.assertEqual(rel["status"], "found")
        self.assertEqual(rel["record"]["relief_id"], "RP-012")
        self.assertIsInstance(rel["records"], list)


if __name__ == "__main__":
    unittest.main()
