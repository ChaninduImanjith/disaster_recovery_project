"""FastAPI backend and static dashboard server for Sri Lanka Disaster Recovery Assistant."""

import os
from pathlib import Path

from fastapi import FastAPI, Header, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from disaster_assistant.config import SUPPORTED_AREAS
from disaster_assistant.data_provider import get_active_provider, set_active_provider
from disaster_assistant.disaster_tools import (
    classify_issue,
    find_nearest_relief_point,
    lookup_emergency_contact,
    lookup_incident,
    lookup_relief_point,
    lookup_safety_guidance,
    route_request,
)
from disaster_assistant.live_weather import fetch_live_weather
from disaster_assistant.localization import (
    AREA_ALIASES,
    expand_localized_terms,
    normalize_area,
    normalize_token,
)
from disaster_assistant.logging_config import get_logger
from disaster_assistant.sqlite_provider import SqliteDataProvider

from .schemas import (
    ChatRequest,
    ChatResponse,
    IncidentUpsertRequest,
    ReliefStatusUpdateRequest,
)

logger = get_logger(__name__)
WEB_DIR = Path(__file__).resolve().parent.parent / "web"
DEFAULT_DB_PATH = Path(__file__).resolve().parent.parent / "disaster_assistant" / ".adk" / "live_disaster.db"

if os.getenv("DISASTER_DATA_BACKEND", "csv").lower() == "sqlite":
    db_path = Path(os.getenv("DISASTER_DB_PATH", str(DEFAULT_DB_PATH)))
    set_active_provider(SqliteDataProvider(db_path=db_path))

app = FastAPI(
    title="Sri Lanka Disaster Recovery Assistant API",
    description=(
        "Grounded multi-agent & deterministic API for disaster incident status, "
        "safety guidance, emergency contacts, and nearest relief shelter geolocation."
    ),
    version="0.2.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["GET", "POST", "PATCH"],
    allow_headers=["*"],
)


def _require_admin_key(x_admin_key: str | None) -> None:
    expected = os.getenv("DISASTER_ADMIN_KEY", "dev-eoc-key")
    if not x_admin_key or x_admin_key != expected:
        raise HTTPException(status_code=401, detail="Invalid or missing X-Admin-Key header.")


def _extract_area_from_text(text: str) -> str:
    lowered = text.lower()
    for alias, canonical in AREA_ALIASES.items():
        if alias in lowered:
            return canonical
    return ""


def _extract_incident_type(expanded_text: str) -> str:
    if "landslide" in expanded_text:
        return "landslide"
    if "blocked route" in expanded_text or "blocked_route" in expanded_text or "road blocked" in expanded_text:
        return "blocked_route"
    if "flood" in expanded_text:
        return "flood"
    return ""


@app.get("/health")
def health_check() -> dict:
    """DevOps health check endpoint."""
    return {
        "status": "ok",
        "service": "sri-lanka-disaster-recovery-api",
        "version": "0.2.0",
    }


@app.get("/api/overview")
def get_overview() -> dict:
    """Return high-level summary metrics for the operations dashboard."""
    provider = get_active_provider()
    incidents = provider.load_records("incident_status.csv")
    relief_points = provider.load_records("relief_points.csv")
    contacts = provider.load_records("emergency_contacts.csv")

    critical_count = sum(1 for row in incidents if row.get("priority") == "critical")
    urgent_count = sum(1 for row in incidents if row.get("priority") == "urgent")

    has_live = any(row.get("data_status") == "LIVE-RECORD" for row in incidents + relief_points)
    return {
        "total_incidents": len(incidents),
        "critical_incidents": critical_count,
        "urgent_incidents": urgent_count,
        "total_relief_points": len(relief_points),
        "total_emergency_contacts": len(contacts),
        "supported_areas": list(SUPPORTED_AREAS),
        "effective_date": incidents[-1]["effective_date"] if incidents else "2026-08-19",
        "data_status": "LIVE-FEED" if has_live else "SUPPLIED-RECORD",
    }


@app.get("/api/incidents")
def list_incidents(
    area: str = Query(default="", description="District name filter"),
    incident_type: str = Query(default="", description="flood, landslide, or blocked_route"),
    priority: str = Query(default="", description="critical, urgent, or high"),
) -> dict:
    """List supplied disaster incident records with optional filters."""
    records = get_active_provider().load_records("incident_status.csv")
    if area.strip():
        target = normalize_area(area)
        records = [r for r in records if normalize_area(r["area"]) == target]
    if incident_type.strip():
        target_type = normalize_token(incident_type)
        records = [r for r in records if normalize_token(r["incident_type"]) == target_type]
    if priority.strip():
        target_prio = normalize_token(priority)
        records = [r for r in records if normalize_token(r["priority"]) == target_prio]
    return {"count": len(records), "records": records}


@app.get("/api/live-weather")
def get_live_weather() -> dict:
    """Return live Open-Meteo rainfall and temperature across all 9 districts."""
    return fetch_live_weather()


@app.post("/api/incidents", status_code=201)
def upsert_live_incident(
    payload: IncidentUpsertRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to report or update a live incident record."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.upsert_incident(
        incident_id=payload.incident_id,
        area=payload.area,
        incident_type=payload.incident_type,
        status=payload.status,
        priority=payload.priority,
        summary=payload.summary,
    )
    return {"status": "saved", "record": record}


@app.patch("/api/relief-points/{relief_id}")
def update_relief_status(
    relief_id: str,
    payload: ReliefStatusUpdateRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to update shelter operational status."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.update_relief_point_status(relief_id, payload.recorded_status)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Relief point '{relief_id}' not found.")
    return {"status": "updated", "record": record}


@app.get("/api/relief-points")
def list_relief_points(
    area: str = Query(default="", description="District name filter"),
    assistance_type: str = Query(default="", description="Relief assistance type filter"),
) -> dict:
    """List supplied relief points and shelters with coordinates."""
    records = get_active_provider().load_records("relief_points.csv")
    if area.strip():
        target = normalize_area(area)
        records = [r for r in records if normalize_area(r["area"]) == target]
    if assistance_type.strip():
        target_type = normalize_token(assistance_type)
        records = [r for r in records if normalize_token(r["assistance_type"]) == target_type]
    return {"count": len(records), "records": records}


@app.get("/api/live-weather")
def get_live_weather() -> dict:
    """Return live Open-Meteo rainfall and temperature across all 9 districts."""
    return fetch_live_weather()


@app.post("/api/incidents", status_code=201)
def upsert_live_incident(
    payload: IncidentUpsertRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to report or update a live incident record."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.upsert_incident(
        incident_id=payload.incident_id,
        area=payload.area,
        incident_type=payload.incident_type,
        status=payload.status,
        priority=payload.priority,
        summary=payload.summary,
    )
    return {"status": "saved", "record": record}


@app.patch("/api/relief-points/{relief_id}")
def update_relief_status(
    relief_id: str,
    payload: ReliefStatusUpdateRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to update shelter operational status."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.update_relief_point_status(relief_id, payload.recorded_status)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Relief point '{relief_id}' not found.")
    return {"status": "updated", "record": record}


@app.get("/api/relief-points/nearest")
def nearest_relief_points(
    lat: float = Query(..., ge=-90.0, le=90.0, description="Latitude"),
    lon: float = Query(..., ge=-180.0, le=180.0, description="Longitude"),
    assistance_type: str = Query(default="", description="Optional assistance type"),
    limit: int = Query(default=3, ge=1, le=10),
) -> dict:
    """Find the nearest relief shelters using Haversine distance."""
    result = find_nearest_relief_point(
        latitude=lat,
        longitude=lon,
        assistance_type=assistance_type,
        limit=limit,
    )
    if result["status"] != "found":
        raise HTTPException(status_code=404, detail=result["message"])
    return {"count": len(result["records"]), "records": result["records"]}


@app.get("/api/emergency-contacts")
def get_emergency_contacts(
    area: str = Query(default="", description="District name or National"),
    service_type: str = Query(default="", description="Service type filter"),
) -> dict:
    """Return verified national hotlines and district EOC contacts."""
    result = lookup_emergency_contact(area=area, service_type=service_type)
    if result["status"] != "found":
        raise HTTPException(status_code=404, detail=result["message"])
    return {"count": len(result["records"]), "records": result["records"]}


@app.get("/api/safety-guidance")
def get_safety_guidance(
    incident_type: str = Query(default=""),
    priority: str = Query(default=""),
) -> dict:
    """Return official supplied safety guidance records."""
    records = get_active_provider().load_records("safety_guidance.csv")
    if incident_type.strip():
        t_type = normalize_token(incident_type)
        records = [r for r in records if normalize_token(r["incident_type"]) == t_type]
    if priority.strip():
        t_prio = normalize_token(priority)
        records = [r for r in records if normalize_token(r["priority"]) == t_prio]
    return {"count": len(records), "records": records}


@app.get("/api/live-weather")
def get_live_weather() -> dict:
    """Return live Open-Meteo rainfall and temperature across all 9 districts."""
    return fetch_live_weather()


@app.post("/api/incidents", status_code=201)
def upsert_live_incident(
    payload: IncidentUpsertRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to report or update a live incident record."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.upsert_incident(
        incident_id=payload.incident_id,
        area=payload.area,
        incident_type=payload.incident_type,
        status=payload.status,
        priority=payload.priority,
        summary=payload.summary,
    )
    return {"status": "saved", "record": record}


@app.patch("/api/relief-points/{relief_id}")
def update_relief_status(
    relief_id: str,
    payload: ReliefStatusUpdateRequest,
    x_admin_key: str | None = Header(default=None),
) -> dict:
    """Operator endpoint to update shelter operational status."""
    _require_admin_key(x_admin_key)
    provider = get_active_provider()
    if not isinstance(provider, SqliteDataProvider):
        raise HTTPException(
            status_code=503,
            detail="Live writes require DISASTER_DATA_BACKEND=sqlite.",
        )
    record = provider.update_relief_point_status(relief_id, payload.recorded_status)
    if record is None:
        raise HTTPException(status_code=404, detail=f"Relief point '{relief_id}' not found.")
    return {"status": "updated", "record": record}


@app.post("/api/chat", response_model=ChatResponse)
def chat_endpoint(payload: ChatRequest) -> ChatResponse:
    """
    Deterministic grounded assistant endpoint.
    Routes the request, runs matching lookup tools, and returns structured
    records with full provenance (without inventing live facts).
    """
    routing = route_request(payload.message)
    route = routing["route"]
    expanded = expand_localized_terms(payload.message)
    area = _extract_area_from_text(payload.message)
    inc_type = _extract_incident_type(expanded)
    classification = classify_issue(payload.message)

    if route == "unsupported_request":
        contacts = lookup_emergency_contact(area=area).get("records", [])
        return ChatResponse(
            route=route,
            reason=routing["reason"],
            reply=(
                "I cannot book or reserve shelters, dispatch rescue units, or process payments. "
                "For urgent help, please contact the verified emergency hotlines (117 DMC, 119 Police, 1990 Ambulance)."
            ),
            area=area or None,
            emergency_contacts=contacts[:4],
            provenance=["DR-004"],
        )

    incidents: list[dict] = []
    relief_points: list[dict] = []
    guidance: list[dict] = []
    contacts = lookup_emergency_contact(area=area).get("records", [])
    provenance: set[str] = {"DR-004"}
    reply_parts: list[str] = []

    if classification.get("status") == "found" and classification.get("category") == "immediate_danger":
        sg = lookup_safety_guidance("immediate_danger", "critical")
        if sg.get("status") == "found":
            guidance.extend(sg["records"])
            provenance.add("DR-002")
        reply_parts.append(
            "IMMEDIATE DANGER DETECTED: Move to safe ground immediately if possible and call 117 (DMC) or 119 (Police)."
        )

    if area and route in ("sequential_incident_workflow", "parallel_incident_relief_workflow", "clarification_loop_workflow"):
        inc_res = lookup_incident(area, inc_type)
        if inc_res["status"] == "found":
            incidents.extend(inc_res["records"])
            provenance.add("DR-001")
            rec = inc_res["record"]
            reply_parts.append(
                f"Supplied Incident ({rec['incident_id']} - {rec['area']}): "
                f"{rec['incident_type']} [{rec['status']}, priority: {rec['priority']}]. {rec['summary']}."
            )
            sg = lookup_safety_guidance(rec["incident_type"], rec["priority"])
            if sg.get("status") == "found":
                guidance.extend(sg["records"])
                provenance.add("DR-002")
        elif inc_res["status"] == "needs_clarification":
            opts = ", ".join(inc_res["incident_types"])
            reply_parts.append(
                f"Multiple supplied incidents exist for {inc_res['area']} ({opts}). Please specify which incident type you need."
            )

    if route in ("relief_lookup_workflow", "parallel_incident_relief_workflow"):
        if payload.latitude is not None and payload.longitude is not None:
            near_res = find_nearest_relief_point(payload.latitude, payload.longitude, limit=3)
            if near_res["status"] == "found":
                relief_points.extend(near_res["records"])
                provenance.add("DR-003")
                top = near_res["record"]
                reply_parts.append(
                    f"Nearest Shelter: {top['name']} ({top['distance_km']} km away) — {top['location_description']}."
                )
        elif area:
            rel_res = lookup_relief_point(area)
            if rel_res["status"] == "found":
                relief_points.extend(rel_res["records"])
                provenance.add("DR-003")
                top = rel_res["record"]
                reply_parts.append(
                    f"Relief Point ({top['relief_id']} - {top['area']}): {top['name']} ({top['services']})."
                )
            elif rel_res["status"] == "needs_clarification":
                opts = ", ".join(rel_res["assistance_types"])
                reply_parts.append(
                    f"Multiple relief points exist in {rel_res['area']} ({opts}). Please specify the assistance type."
                )
        sg_rel = lookup_safety_guidance("relief_request", "normal")
        if sg_rel.get("status") == "found":
            guidance.extend(sg_rel["records"])
            provenance.add("DR-002")

    if not reply_parts:
        reply_parts.append(
            "Please specify a supported Sri Lankan district (Colombo, Ratnapura, Kegalle, Kalutara, "
            "Galle, Matara, Kandy, Nuwara Eliya, or Badulla) and whether you need incident status, "
            "relief shelter info, or emergency contacts."
        )

    reply_parts.append("Note: All records are from the supplied assignment dataset (effective 2026-08-19), not a live feed.")

    return ChatResponse(
        route=route,
        reason=routing["reason"],
        reply=" ".join(reply_parts),
        area=area or None,
        incidents=incidents,
        relief_points=relief_points,
        safety_guidance=guidance,
        emergency_contacts=contacts[:5],
        provenance=sorted(provenance),
    )


if WEB_DIR.is_dir():
    app.mount("/static", StaticFiles(directory=str(WEB_DIR)), name="static")


@app.get("/")
def serve_dashboard() -> FileResponse:
    """Serve the Web Operations Dashboard UI."""
    index_file = WEB_DIR / "index.html"
    if not index_file.is_file():
        raise HTTPException(status_code=404, detail="Dashboard UI not found.")
    return FileResponse(str(index_file))
