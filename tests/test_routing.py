import unittest

from disaster_assistant.disaster_tools import route_request


class TestRouting(unittest.TestCase):
    def test_unsupported_actions(self):
        res = route_request("Please reserve 2 beds and dispatch a boat")
        self.assertEqual(res["route"], "unsupported_request")

    def test_word_boundary_avoids_false_unsupported(self):
        res = route_request("I saw on facebook there is a flood in Colombo")
        self.assertEqual(res["route"], "sequential_incident_workflow")

    def test_negation_does_not_trigger_explicit_incident(self):
        res = route_request("There is no flood, what is the status in Ratnapura?")
        self.assertEqual(res["route"], "clarification_loop_workflow")

    def test_immediate_danger_routes_to_sequential(self):
        res = route_request("Someone is trapped inside a house in Kegalle")
        self.assertEqual(res["route"], "sequential_incident_workflow")

    def test_relief_only_routes_to_relief_lookup_workflow(self):
        res = route_request("Where is a temporary shelter in Colombo?")
        self.assertEqual(res["route"], "relief_lookup_workflow")

    def test_incident_and_relief_routes_to_parallel(self):
        res = route_request("Is there a flood in Ratnapura and where is a shelter?")
        self.assertEqual(res["route"], "parallel_incident_relief_workflow")

    def test_ambiguous_status_routes_to_clarification_loop(self):
        res = route_request("What is the current status in Ratnapura?")
        self.assertEqual(res["route"], "clarification_loop_workflow")

    def test_clarification_reply_routes_to_clarification_loop(self):
        res = route_request("landslide")
        self.assertEqual(res["route"], "clarification_loop_workflow")

    def test_sinhala_flood_query_routes_to_sequential(self):
        res = route_request("කොළඹ ගංවතුර තත්ත්වය කොහොමද?")
        self.assertEqual(res["route"], "sequential_incident_workflow")


if __name__ == "__main__":
    unittest.main()
