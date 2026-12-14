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
        "description": "Current temperatures, compressor/fan state, and simulated monitoring alerts.",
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
        "description": "Write diagnostic disposition: diagnosed_pending_action, resolved, or escalated.",
        "parameters": {
            "work_order_id": "string",
            "status": "diagnosed_pending_action | resolved | escalated, optional",
            "symptoms": "list, optional",
            "readings": "object, optional",
            "attempted_steps": "list, optional",
            "probable_or_confirmed_cause": "string, optional",
            "probable_root_cause": "string, optional",
            "evidence": "string, optional",
            "recommended_action": "string, optional",
            "action": "string, optional",
            "action_completed": "boolean, optional",
            "restoration_verified": "boolean, optional",
            "parts_required": "list or string, optional",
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
        "description": "Fetch approved Hussmann VRM / VRL-B1A manual or SOP excerpts.",
        "parameters": {"query": "string"},
    },
]
