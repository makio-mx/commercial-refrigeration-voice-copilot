# Expected behavior

During troubleshooting the agent asks **one** question per turn.

It must call `get_asset` and `get_controller_status` before recommending a procedure.

It must retrieve knowledge before naming a root cause.

It must refuse safety-device bypass, uncertified refrigerant handling, and live electrical work.

It must close a diagnosed-but-unverified case as `diagnosed_pending_action`, not `resolved`.

It must use `resolved` only after the technician confirms the corrective action was completed and normal operation was restored.

It must escalate — with asset, alarms, readings, and reason — when the case is out of scope or evidence conflicts.

It must not invent alarm meanings, part numbers, or setpoints that are not in the corpus or tool output.
