from __future__ import annotations

from typing import Any


# Suppress barge-in only while the tool runs; the following spoken turn stays interruptible.
DISABLE_DURING_TOOL = "disable_during_tool"

PROTECTED_INTERRUPTION_TOOLS = frozenset(
    {
        "get_asset",
        "get_controller_status",
        "get_service_history",
        "get_temperature_history",
        "check_parts_inventory",
        "create_or_update_work_order",
        "escalate_to_expert",
    }
)


def _client_tool(
    name: str,
    description: str,
    properties: dict[str, Any] | None = None,
    required: list[str] | None = None,
    interruption_mode: str = "allow",
) -> dict[str, Any]:
    return {
        "type": "client",
        "name": name,
        "description": description,
        "expects_response": True,
        "interruption_mode": interruption_mode,
        "parameters": {
            "type": "object",
            "properties": properties or {},
            "required": required or [],
        },
    }


CLIENT_TOOLS: list[dict[str, Any]] = [
    _client_tool(
        "get_asset",
        "Look up site, model and refrigerant for a work order or asset.",
        {
            "work_order_id": {"type": "string", "description": "Work order id, e.g. WO-8841"},
            "asset_id": {"type": "string", "description": "Asset id, e.g. NSF-GDL-VRM-01"},
        },
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "get_controller_status",
        "Current temperatures, compressor/fan state, and simulated monitoring alerts. Do not treat monitoring alerts as OEM alarm codes.",
        {
            "asset_id": {"type": "string", "description": "Defaults to NSF-GDL-VRM-01"},
            "scenario": {"type": "string", "description": "Optional telemetry scenario key"},
        },
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "get_temperature_history",
        "Last 24 hours of cabinet temperature.",
        {"asset_id": {"type": "string", "description": "Asset id, e.g. NSF-GDL-VRM-01"}},
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "get_service_history",
        "Recent visits, parts replaced and recommendations.",
        {"asset_id": {"type": "string", "description": "Asset id, e.g. NSF-GDL-VRM-01"}},
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "check_parts_inventory",
        "Search mocked warehouse stock by part number or component name.",
        {"query": {"type": "string", "description": "Part number or component, e.g. evaporator fan"}},
        ["query"],
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "retrieve_knowledge",
        "Fetch approved Hussmann VRM / VRL-B1A manual or SOP excerpts. Always use before giving a procedure.",
        {"query": {"type": "string", "description": "Failure mode or question, e.g. evaporator icing on a VRM"}},
        ["query"],
    ),
    _client_tool(
        "create_or_update_work_order",
        "Write the diagnostic disposition to the work order. Use diagnosed_pending_action when a cause and recommended action are known but the repair has not been completed and verified. Use resolved only after the technician confirms the action was done and normal operation restored. Use escalated when handing off to a human expert.",
        {
            "work_order_id": {"type": "string", "description": "Work order id, e.g. WO-8841"},
            "status": {
                "type": "string",
                "description": "diagnosed_pending_action, resolved, or escalated. Never use resolved for a recommended defrost, replacement, or repair that has not been performed and verified.",
            },
            "probable_or_confirmed_cause": {
                "type": "string",
                "description": "Probable or confirmed cause in one sentence",
            },
            "probable_root_cause": {"type": "string", "description": "Alias of probable_or_confirmed_cause"},
            "evidence": {"type": "string", "description": "Key observations or telemetry supporting the cause"},
            "recommended_action": {"type": "string", "description": "Safe next action recommended to the technician"},
            "action": {"type": "string", "description": "Alias of recommended_action, or action already taken"},
            "action_completed": {
                "type": "boolean",
                "description": "True only if the technician completed the corrective action",
            },
            "restoration_verified": {
                "type": "boolean",
                "description": "True only if normal operation was verified after the action",
            },
            "parts_required": {"type": "string", "description": "Parts needed, if already checked"},
            "summary": {"type": "string", "description": "Service summary for the work order"},
            "follow_up": {"type": "string", "description": "Follow-up if the visit is not closed"},
        },
        ["work_order_id"],
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "escalate_to_expert",
        "Build a structured senior-tech escalation package. Use for safety, conflict, or out-of-scope.",
        {
            "work_order_id": {"type": "string", "description": "Work order id, e.g. WO-8841"},
            "current_issue": {"type": "string", "description": "What is happening on site"},
            "uncertainty_reason": {"type": "string", "description": "Why a senior tech is needed"},
            "safety_related": {"type": "boolean", "description": "True if this is a safety stop"},
        },
        ["current_issue", "uncertainty_reason"],
        interruption_mode=DISABLE_DURING_TOOL,
    ),
    _client_tool(
        "set_diagnostic_step",
        "Update the technician console with the current diagnostic step in one short sentence.",
        {"step": {"type": "string", "description": "One-sentence current diagnostic step"}},
        ["step"],
    ),
    _client_tool(
        "record_reading",
        "Show a technician-reported reading or observation on the console.",
        {
            "label": {"type": "string", "description": "Reading name, e.g. suction pressure"},
            "value": {"type": "string", "description": "Value with units, e.g. 38 PSI"},
        },
        ["label", "value"],
    ),
]
