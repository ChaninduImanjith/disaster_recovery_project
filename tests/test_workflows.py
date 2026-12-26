import unittest

from disaster_assistant.agent import root_agent
from disaster_assistant.config import PRIMARY_MODEL
from disaster_assistant.parallel_workflow import parallel_incident_relief_workflow


class TestWorkflows(unittest.TestCase):
    def test_root_agent_has_all_four_workflows(self):
        sub_agent_names = {agent.name for agent in root_agent.sub_agents}
        self.assertEqual(
            sub_agent_names,
            {
                "sequential_incident_workflow",
                "parallel_incident_relief_workflow",
                "clarification_loop_workflow",
                "relief_lookup_workflow",
            },
        )
        self.assertEqual(root_agent.model, PRIMARY_MODEL)

    def test_parallel_workflow_has_synthesizer(self):
        sub_agent_names = [agent.name for agent in parallel_incident_relief_workflow.sub_agents]
        self.assertEqual(
            sub_agent_names,
            ["parallel_lookup_branches", "parallel_response_agent"],
        )


if __name__ == "__main__":
    unittest.main()
