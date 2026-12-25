import json
import unittest
from pathlib import Path

from disaster_assistant.disaster_tools import route_request


class TestEvalSet(unittest.TestCase):
    def test_evalset_cases_match_deterministic_routing(self):
        eval_path = Path(__file__).resolve().parent.parent / "evals" / "disaster_evalset.json"
        self.assertTrue(eval_path.is_file(), "evals/disaster_evalset.json must exist")

        data = json.loads(eval_path.read_text(encoding="utf-8"))
        self.assertGreaterEqual(len(data["cases"]), 5)

        for case in data["cases"]:
            routed = route_request(case["query"])
            self.assertEqual(
                routed["route"],
                case["expected_route"],
                f"Eval case {case['eval_id']} routed to {routed['route']} instead of {case['expected_route']}",
            )


if __name__ == "__main__":
    unittest.main()
