import unittest

from fastapi.testclient import TestClient

from api.main import app


class TestFastApiBackend(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.client = TestClient(app)

    def test_health_and_dashboard_html(self):
        health = self.client.get("/health")
        self.assertEqual(health.status_code, 200)
        self.assertEqual(health.json()["status"], "ok")

        page = self.client.get("/")
        self.assertEqual(page.status_code, 200)
        self.assertIn("Sri Lanka Disaster Recovery Operations", page.text)

    def test_overview_and_filters(self):
        ov = self.client.get("/api/overview")
        self.assertEqual(ov.status_code, 200)
        data = ov.json()
        self.assertEqual(len(data["supported_areas"]), 9)
        self.assertGreaterEqual(data["total_incidents"], 14)

        inc = self.client.get("/api/incidents?area=Kalutara&priority=critical")
        self.assertEqual(inc.status_code, 200)
        self.assertEqual(inc.json()["count"], 1)

    def test_nearest_shelter_and_emergency_contacts_endpoints(self):
        near = self.client.get("/api/relief-points/nearest?lat=6.9271&lon=79.8612&limit=2")
        self.assertEqual(near.status_code, 200)
        self.assertEqual(near.json()["count"], 2)
        self.assertEqual(near.json()["records"][0]["area"], "Colombo")

        contacts = self.client.get("/api/emergency-contacts?area=Kandy")
        self.assertEqual(contacts.status_code, 200)
        self.assertGreaterEqual(contacts.json()["count"], 5)

    def test_chat_endpoint_grounded_and_safe_refusal(self):
        res = self.client.post(
            "/api/chat",
            json={"message": "What is the flood status in Colombo?"},
        )
        self.assertEqual(res.status_code, 200)
        body = res.json()
        self.assertEqual(body["route"], "sequential_incident_workflow")
        self.assertIn("DR-001", body["provenance"])

        refusal = self.client.post(
            "/api/chat",
            json={"message": "Please reserve a shelter bed and dispatch a boat"},
        )
        self.assertEqual(refusal.status_code, 200)
        self.assertEqual(refusal.json()["route"], "unsupported_request")


if __name__ == "__main__":
    unittest.main()
