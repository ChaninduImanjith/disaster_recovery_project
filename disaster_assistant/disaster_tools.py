from .config import SUPPORTED_INCIDENT_TYPES
from .data_provider import get_active_provider
from .localization import (
    contains_term,
    expand_localized_terms,
    normalize_area,
    normalize_token,
    suggest_closest_area,
)
from .logging_config import get_logger

logger = get_logger(__name__)


def _read_csv(filename: str) -> list[dict]:
    """Read records from the active data provider."""
    return get_active_provider().load_records(filename)


def classify_issue(description: str) -> dict:
    """
    Classify a reported disaster issue using only issue_rules.csv.

    Args:
        description: Short description of the user's problem.

    Returns:
        A dictionary containing the matched category, priority,
        recommended action, and supplied source information.
    """
    if not description or not description.strip():
        return {
            "status": "missing_information",
            "message": "A short description of the problem is required.",
        }

    user_text = expand_localized_terms(description.strip())
    rules = _read_csv("issue_rules.csv")

    for rule in rules:
        keywords = [
            keyword.strip().lower()
            for keyword in rule["keywords"].split("|")
            if keyword.strip()
        ]

        matched_keywords = [
            keyword for keyword in keywords
            if contains_term(user_text, keyword)
        ]

        if matched_keywords:
            logger.debug("Classified issue as %s (%s)", rule["category"], rule["rule_id"])
            return {
                "status": "found",
                "rule_id": rule["rule_id"],
                "category": rule["category"],
                "priority": rule["priority"],
                "recommended_action": rule["recommended_action"],
                "matched_keywords": matched_keywords,
                "source_id": rule["source_id"],
                "effective_date": rule["effective_date"],
                "data_status": rule["data_status"],
            }

    return {
        "status": "not_found",
        "message": "The supplied issue rules do not classify this description.",
    }


def lookup_incident(area: str, incident_type: str = "") -> dict:
    """
    Look up incident records using only incident_status.csv.

    Args:
        area: Area name such as Colombo, Ratnapura, or Kegalle.
        incident_type: Optional incident type such as flood,
            landslide, or blocked_route.

    Returns:
        Matching incident record(s), a clarification result when
        more than one incident type is possible, or a not-found result
        (with a fuzzy area suggestion if applicable).
    """
    if not area or not area.strip():
        return {
            "status": "missing_information",
            "message": "Area is required.",
        }

    records = _read_csv("incident_status.csv")
    normalized_area = normalize_area(area)

    area_matches = [
        row for row in records
        if normalize_area(row["area"]) == normalized_area
    ]

    if not area_matches:
        known_areas = sorted({row["area"] for row in records})
        suggestion = suggest_closest_area(area, known_areas)
        result: dict = {
            "status": "not_found",
            "message": f"No supplied incident record was found for area '{area}'.",
        }
        if suggestion:
            result["suggested_area"] = suggestion
            result["message"] += f" Did you mean '{suggestion}'?"
        return result

    if incident_type and incident_type.strip():
        normalized_type = normalize_token(incident_type)

        matches = [
            row for row in area_matches
            if normalize_token(row["incident_type"]) == normalized_type
        ]

        if not matches:
            return {
                "status": "not_found",
                "message": (
                    f"No supplied incident record was found for area "
                    f"'{area}' and incident type '{incident_type}'."
                ),
            }

        return {
            "status": "found",
            "record": matches[0],
            "records": matches,
        }

    incident_types = sorted(
        {row["incident_type"] for row in area_matches}
    )

    if len(area_matches) > 1:
        return {
            "status": "needs_clarification",
            "message": "More than one supplied incident exists for this area.",
            "area": area_matches[0]["area"],
            "incident_types": incident_types,
        }

    return {
        "status": "found",
        "record": area_matches[0],
        "records": area_matches,
    }


def lookup_safety_guidance(
    incident_type: str,
    priority: str = "",
) -> dict:
    """
    Look up recorded safety guidance using only safety_guidance.csv.

    Args:
        incident_type: Incident type such as flood, landslide,
            or blocked_route.
        priority: Optional priority such as high, urgent, or critical.

    Returns:
        Matching supplied safety guidance, a clarification result,
        or a not-found result.
    """
    if not incident_type or not incident_type.strip():
        return {
            "status": "missing_information",
            "message": "Incident type is required.",
        }

    records = _read_csv("safety_guidance.csv")
    normalized_type = normalize_token(incident_type)

    type_matches = [
        row for row in records
        if normalize_token(row["incident_type"]) == normalized_type
    ]

    if not type_matches:
        return {
            "status": "not_found",
            "message": (
                f"No supplied safety guidance was found for "
                f"incident type '{incident_type}'."
            ),
        }

    if priority and priority.strip():
        normalized_priority = normalize_token(priority)

        matches = [
            row for row in type_matches
            if normalize_token(row["priority"]) == normalized_priority
        ]

        if not matches:
            return {
                "status": "not_found",
                "message": (
                    f"No supplied safety guidance was found for "
                    f"incident type '{incident_type}' with priority "
                    f"'{priority}'."
                ),
            }

        return {
            "status": "found",
            "record": matches[0],
            "records": matches,
        }

    priorities = sorted(
        {row["priority"] for row in type_matches}
    )

    if len(type_matches) > 1:
        return {
            "status": "needs_clarification",
            "message": (
                "More than one supplied safety-guidance record "
                "matches this incident type."
            ),
            "incident_type": incident_type,
            "priorities": priorities,
        }

    return {
        "status": "found",
        "record": type_matches[0],
        "records": type_matches,
    }


def lookup_relief_point(
    area: str,
    assistance_type: str = "",
) -> dict:
    """
    Look up relief points using only relief_points.csv.

    Args:
        area: Area name such as Colombo, Ratnapura, or Kegalle.
        assistance_type: Optional assistance type such as
            temporary_shelter, information_point, or relief_supplies.

    Returns:
        Matching relief point(s), a clarification result when
        multiple choices exist, or a not-found result.
    """
    if not area or not area.strip():
        return {
            "status": "missing_information",
            "message": "Area is required.",
        }

    records = _read_csv("relief_points.csv")
    normalized_area = normalize_area(area)

    area_matches = [
        row for row in records
        if normalize_area(row["area"]) == normalized_area
    ]

    if not area_matches:
        known_areas = sorted({row["area"] for row in records})
        suggestion = suggest_closest_area(area, known_areas)
        result: dict = {
            "status": "not_found",
            "message": f"No supplied relief point was found for area '{area}'.",
        }
        if suggestion:
            result["suggested_area"] = suggestion
            result["message"] += f" Did you mean '{suggestion}'?"
        return result

    if assistance_type and assistance_type.strip():
        normalized_type = normalize_token(assistance_type)

        matches = [
            row for row in area_matches
            if normalize_token(row["assistance_type"]) == normalized_type
        ]

        if not matches:
            return {
                "status": "not_found",
                "message": (
                    f"No supplied relief point was found for area "
                    f"'{area}' and assistance type '{assistance_type}'."
                ),
            }

        return {
            "status": "found",
            "record": matches[0],
            "records": matches,
        }

    assistance_types = sorted(
        {row["assistance_type"] for row in area_matches}
    )

    if len(area_matches) > 1:
        return {
            "status": "needs_clarification",
            "message": "More than one supplied relief point exists for this area.",
            "area": area_matches[0]["area"],
            "assistance_types": assistance_types,
        }

    return {
        "status": "found",
        "record": area_matches[0],
        "records": area_matches,
    }


def route_request(user_message: str) -> dict:
    """
    Determine which workflow should handle the user's request.

    Args:
        user_message: The original user request.

    Returns:
        A dictionary containing the required workflow route.
    """
    if not user_message or not user_message.strip():
        return {
            "status": "missing_information",
            "route": "clarification_loop_workflow",
            "reason": "No request text was supplied.",
        }

    text = expand_localized_terms(user_message.strip())

    unsupported_action_terms = (
        "reserve",
        "book",
        "booking",
        "dispatch",
        "send rescue",
        "arrange transport",
        "process payment",
        "make payment",
        "official complaint",
    )

    if any(contains_term(text, term) for term in unsupported_action_terms):
        logger.info("Routed request to unsupported_request")
        return {
            "status": "unsupported",
            "route": "unsupported_request",
            "reason": (
                "The requested action is outside the assistant's "
                "supported capabilities."
            ),
        }

    immediate_danger_terms = (
        "trapped",
        "collapsed structure",
        "serious injury",
        "rising water inside",
        "active landslide",
        "immediate danger",
    )

    explicit_incident_types = (
        "flood",
        "floodwater",
        "landslide",
        "blocked route",
        "blocked_route",
        "route blocked",
        "road blocked",
        "bridge closed",
    )

    relief_terms = (
        "shelter",
        "relief",
        "relief centre",
        "relief center",
        "assistance point",
        "assistance",
        "temporary shelter",
        "information point",
        "relief supplies",
        "first aid",
        "first_aid_information",
        "drinking water",
    )

    incident_terms = (
        "incident",
        "status",
        "disaster",
    )

    normalized_message = normalize_token(user_message)

    if normalized_message in set(SUPPORTED_INCIDENT_TYPES):
        return {
            "status": "found",
            "route": "clarification_loop_workflow",
            "reason": (
                "The message contains only an incident type and is treated "
                "as a clarification response."
            ),
        }

    has_immediate_danger = any(
        contains_term(text, term) for term in immediate_danger_terms
    )
    has_explicit_incident = any(
        contains_term(text, term) for term in explicit_incident_types
    )
    has_relief_request = any(
        contains_term(text, term) for term in relief_terms
    )
    has_incident_request = any(
        contains_term(text, term) for term in incident_terms
    )

    if has_relief_request and (has_explicit_incident or has_immediate_danger):
        route = "parallel_incident_relief_workflow"
        reason = (
            "The request contains both explicit incident "
            "information and relief/assistance information."
        )
    elif has_relief_request and not has_incident_request:
        route = "relief_lookup_workflow"
        reason = (
            "The user is requesting relief, shelter, or assistance "
            "point information."
        )
    elif has_immediate_danger or has_explicit_incident:
        route = "sequential_incident_workflow"
        reason = (
            "The incident type or immediate danger indicator is "
            "explicitly stated."
        )
    elif has_incident_request:
        route = "clarification_loop_workflow"
        reason = (
            "The user asks for incident information without "
            "providing an explicit incident type."
        )
    else:
        route = "clarification_loop_workflow"
        reason = "The request requires clarification before lookup."

    logger.info("Routed request to %s", route)
    return {
        "status": "found",
        "route": route,
        "reason": reason,
    }
