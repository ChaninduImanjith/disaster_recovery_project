import unittest

from disaster_assistant.disaster_tools import (
    find_nearest_relief_point,
    lookup_emergency_contact,
    route_request,
)


class TestEmergencyAndGeo(unittest.TestCase):
    def test_lookup_emergency_contact_national_and_district(self):
        all_contacts = lookup_emergency_contact()
        self.assertEqual(all_contacts["status"], "found")
        self.assertGreaterEqual(len(all_contacts["records"]), 10)

        colombo = lookup_emergency_contact(area="Colombo")
        self.assertEqual(colombo["status"], "found")
        areas = {row["area"] for row in colombo["records"]}
        self.assertEqual(areas, {"National", "Colombo"})

        dmc = lookup_emergency_contact(service_type="disaster_management")
        self.assertEqual(dmc["status"], "found")
        self.assertEqual(dmc["record"]["phone_number"], "117")

    def test_find_nearest_relief_point_haversine_ordering(self):
        # Colombo Fort coordinates
        res = find_nearest_relief_point(6.9271, 79.8612, limit=3)
        self.assertEqual(res["status"], "found")
        self.assertEqual(len(res["records"]), 3)
        self.assertEqual(res["record"]["area"], "Colombo")
        self.assertLessEqual(
            res["records"][0]["distance_km"],
            res["records"][1]["distance_km"],
        )

    def test_find_nearest_relief_point_invalid_coords(self):
        bad = find_nearest_relief_point(120.0, 80.0)
        self.assertEqual(bad["status"], "invalid_input")

    def test_emergency_hotline_routes_to_relief_lookup(self):
        res = route_request("What is the 117 emergency contact hotline for Colombo?")
        self.assertEqual(res["route"], "relief_lookup_workflow")


if __name__ == "__main__":
    unittest.main()
