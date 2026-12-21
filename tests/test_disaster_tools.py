import unittest

from disaster_assistant.disaster_tools import (
    classify_issue,
    lookup_incident,
    lookup_relief_point,
    lookup_safety_guidance,
)


class TestDisasterTools(unittest.TestCase):
    def test_classify_issue_categories(self):
        danger = classify_issue("A person is trapped in a collapsed structure")
        self.assertEqual(danger["status"], "found")
        self.assertEqual(danger["category"], "immediate_danger")
        self.assertEqual(danger["priority"], "critical")

        flood = classify_issue("Heavy floodwater on the street")
        self.assertEqual(flood["status"], "found")
        self.assertEqual(flood["category"], "flood")

        empty = classify_issue("   ")
        self.assertEqual(empty["status"], "missing_information")

        unknown = classify_issue("What is the weather forecast tomorrow?")
        self.assertEqual(unknown["status"], "not_found")

    def test_lookup_incident_found_and_clarification(self):
        found = lookup_incident("Colombo", "flood")
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["record"]["incident_id"], "INC-001")

        sinhala_area = lookup_incident("කොළඹ", "flood")
        self.assertEqual(sinhala_area["status"], "found")
        self.assertEqual(sinhala_area["record"]["incident_id"], "INC-001")

        clarify = lookup_incident("Ratnapura")
        self.assertEqual(clarify["status"], "needs_clarification")
        self.assertEqual(clarify["incident_types"], ["flood", "landslide"])

        missing = lookup_incident("")
        self.assertEqual(missing["status"], "missing_information")

        not_found = lookup_incident("Jaffna", "flood")
        self.assertEqual(not_found["status"], "not_found")

    def test_lookup_safety_guidance(self):
        found = lookup_safety_guidance("flood", "high")
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["record"]["guidance_id"], "SG-001")

        clarify = lookup_safety_guidance("flood")
        self.assertEqual(clarify["status"], "needs_clarification")
        self.assertEqual(clarify["priorities"], ["critical", "high"])

        danger = lookup_safety_guidance("immediate_danger", "critical")
        self.assertEqual(danger["status"], "found")
        self.assertEqual(danger["record"]["guidance_id"], "SG-005")

    def test_lookup_relief_point(self):
        found = lookup_relief_point("Colombo", "temporary_shelter")
        self.assertEqual(found["status"], "found")
        self.assertEqual(found["record"]["relief_id"], "RP-001")

        clarify = lookup_relief_point("Kegalle")
        self.assertEqual(clarify["status"], "needs_clarification")
        self.assertIn("first_aid_information", clarify["assistance_types"])


if __name__ == "__main__":
    unittest.main()

