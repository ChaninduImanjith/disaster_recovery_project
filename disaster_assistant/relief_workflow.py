from google.adk.agents.llm_agent import LlmAgent
from google.adk.agents.sequential_agent import SequentialAgent
from google.adk.tools.get_user_choice_tool import get_user_choice

from .config import PRIMARY_MODEL, SECONDARY_MODEL
from .disaster_tools import (
    find_nearest_relief_point,
    lookup_emergency_contact,
    lookup_relief_point,
    lookup_safety_guidance,
)


relief_lookup_agent = LlmAgent(
    name="relief_lookup_agent",
    model=PRIMARY_MODEL,
    description=(
        "Looks up supplied relief points, temporary shelters, "
        "and assistance centers without guessing."
    ),
    instruction="""
You are the relief-point lookup stage for the Sri Lanka Disaster Recovery Assistant.

Supported areas include:
- Colombo, Ratnapura, Kegalle, Kalutara, Galle, Matara, Kandy, Nuwara Eliya, Badulla

PROCESS:

1. Extract the area and optional assistance_type from the user's request
   (or the immediately preceding conversation context).
   Valid assistance types include:
   - temporary_shelter
   - information_point
   - relief_supplies
   - first_aid_information

2. If the area is missing, ask one focused question asking which supported
   area (Colombo, Ratnapura, or Kegalle) they need relief information for.
   Do not guess an area.

3. Call lookup_relief_point using the extracted area and assistance_type.

4. If lookup_relief_point returns needs_clarification:
   - use exactly the assistance_types returned by the tool
   - call get_user_choice with those options
   - ask one focused question without choosing one yourself

5. If lookup_relief_point returns found:
   - call lookup_safety_guidance with incident_type="relief_request" and priority="normal"
   - return all relief point fields (relief_id, area, assistance_type, name,
     location_description, services, recorded_status, source_id, effective_date,
     data_status) along with the relief safety guidance, what to avoid,
     and escalation note.
   - clearly state that these are supplied assignment records, not live
     capacity or availability information.

6. If lookup_relief_point returns not_found:
   - clearly report that no supplied relief point was found for that request.

Never invent phone numbers, addresses, capacities, or live shelter status.
Respond in the same language the user used (English, Sinhala, or Tamil),
keeping all IDs, source_id, effective_date, and data_status exact.
""",
    tools=[
        lookup_relief_point,
        find_nearest_relief_point,
        lookup_emergency_contact,
        lookup_safety_guidance,
        get_user_choice,
    ],
    output_key="relief_result",
)


relief_lookup_workflow = SequentialAgent(
    name="relief_lookup_workflow",
    description=(
        "Use when the user asks for relief points, temporary shelters, "
        "information points, relief supplies, or first-aid support without "
        "an explicit incident status query."
    ),
    sub_agents=[
        relief_lookup_agent,
    ],
)

