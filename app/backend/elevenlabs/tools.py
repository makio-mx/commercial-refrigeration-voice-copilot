TOOL_DEFINITIONS = [
    {
        "name": "get_asset",
        "description": "Look up the asset and site for a work order or asset id.",
        "parameters": {
            "work_order_id": "string, optional",
            "asset_id": "string, optional",
        },
    },
    {
        "name": "get_controller_status",
        "description": "Current FX-200 alarms, temperatures, compressor and fan states.",
        "parameters": {"asset_id": "string", "scenario": "string, optional"},
    },
    {
        "name": "get_temperature_history",
        "description": "Last 24 hours of cabinet temperature.",
        "parameters": {"asset_id": "string"},
    },
    {
        "name": "get_service_history",
        "description": "Recent visits, parts, and recommendations.",
        "parameters": {"asset_id": "string"},
    },
    {
        "name": "check_parts_inventory",
        "description": "Search mocked warehouse stock by part number or component.",
        "parameters": {"query": "string"},
    },
    {
        "name": "create_or_update_work_order",
        "description": "Write symptoms, readings, cause, action, and summary.",
        "parameters": {
            "work_order_id": "string",
            "status": "string, optional",
            "symptoms": "list, optional",
            "readings": "object, optional",
            "attempted_steps": "list, optional",
            "probable_root_cause": "string, optional",
            "action": "string, optional",
            "follow_up": "string, optional",
            "summary": "string, optional",
        },
    },
    {
        "name": "escalate_to_expert",
        "description": "Build a structured senior-tech escalation package.",
        "parameters": {
            "work_order_id": "string, optional",
            "asset_id": "string, optional",
            "current_issue": "string",
            "uncertainty_reason": "string",
            "safety_related": "boolean, optional",
        },
    },
    {
        "name": "retrieve_knowledge",
        "description": "Fetch approved manual / SOP excerpts for this controller family.",
        "parameters": {"query": "string"},
    },
]
