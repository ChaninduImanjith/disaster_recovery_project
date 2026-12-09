from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.parallel_agent import ParallelAgent
from google.adk.agents.sequential_agent import SequentialAgent

from .config import PRIMARY_MODEL, SECONDARY_MODEL
from .disaster_tools import (
    lookup_incident,
    lookup_relief_point,
    lookup_safety_guidance,
)


parallel_incident_agent = LlmAgent(
    name="parallel_incident_agent",
    model=SECONDARY_MODEL,
    description="Looks up the supplied incident record independently.",
    instruction="""
You are the incident branch of a parallel disaster-information workflow.

Read the user's request.

Extract:
- area
- incident type, if the user supplied one

You MUST call lookup_incident.

Use only the values stated by the user.
Do not invent an area or incident type.

If lookup_incident returns found:
- report the supplied incident record clearly
- preserve incident_id, area, incident_type, status, priority,
  summary, recorded_update, source_id, effective_date, and data_status

If it returns needs_clarification:
- report the available incident types
- do not choose one yourself

If it returns not_found:
- clearly report that the supplied records contain no matching incident

Do not add general or live disaster information.
""",
    tools=[lookup_incident],
    output_key="parallel_incident_result",
)


parallel_relief_agent = LlmAgent(
    name="parallel_relief_agent",
    model=SECONDARY_MODEL,
    description="Looks up the supplied relief-point record independently.",
    instruction="""
You are the relief branch of a parallel disaster-information workflow.

Read the user's request.

Extract:
- area
- assistance type, if the user supplied one

You MUST call lookup_relief_point.

Use only the values stated by the user.
Do not invent an area or assistance type.

If lookup_relief_point returns found:
- report the supplied relief record clearly
- preserve relief_id, area, assistance_type, name,
  location_description, services, recorded_status,
  source_id, effective_date, and data_status

If it returns needs_clarification:
- report the available assistance types
- do not choose one yourself

If it returns not_found:
- clearly report that the supplied records contain no matching relief point

Do not add phone numbers, websites, addresses, or live information
that were not returned by the supplied tool.
""",
    tools=[lookup_relief_point],
    output_key="parallel_relief_result",
)


parallel_lookup_branches = ParallelAgent(
    name="parallel_lookup_branches",
    description=(
        "Runs incident and relief-point lookups independently "
        "in parallel."
    ),
    sub_agents=[
        parallel_incident_agent,
        parallel_relief_agent,
    ],
)


parallel_response_agent = LlmAgent(
    name="parallel_response_agent",
    model=PRIMARY_MODEL,
    description="Synthesizes parallel incident and relief results with matching safety guidance.",
    instruction="""
You are the final synthesis stage of the parallel incident and relief workflow.

Incident branch result:
{parallel_incident_result}

Relief branch result:
{parallel_relief_result}

1. If the incident branch returned a found incident with incident_type and priority,
   call lookup_safety_guidance with that incident_type and priority.
2. If the relief branch returned a found relief point, also call lookup_safety_guidance
   with incident_type="relief_request" and priority="normal".
3. Combine the incident status, relief point details, and matching safety guidance
   (including what to avoid and escalation notes) into one clear response.
4. Preserve all source_id, effective_date, and data_status values from the tools.
5. Clearly state that these are supplied assignment records, not live disaster
   or live shelter-capacity information.
6. If either branch returned needs_clarification or not_found, present that clearly
   without guessing.
7. Respond in the same language the user used (English, Sinhala, or Tamil),
   keeping all IDs, source_id, effective_date, and data_status exact.
""",
    tools=[lookup_safety_guidance],
    output_key="parallel_final_response",
)


parallel_incident_relief_workflow = SequentialAgent(
    name="parallel_incident_relief_workflow",
    description=(
        "Runs incident and relief-point lookups in parallel, then synthesizes "
        "both results with matching safety guidance."
    ),
    sub_agents=[
        parallel_lookup_branches,
        parallel_response_agent,
    ],
)
