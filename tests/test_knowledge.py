from rag.retrieve import retrieve


def _blob(hits):
    return " ".join(f"{item['document']} {item['excerpt']}" for item in hits).lower()


def test_vrm_application_does_not_rank_vrl_first():
    hits = retrieve("What type of application is the Hussmann VRM designed for?")
    assert hits
    assert "vrm" in hits[0]["document"]
    assert "medium-temperature" in _blob(hits)
    assert "vrl-b1a" not in hits[0]["document"]


def test_vrl_is_low_temperature():
    hits = retrieve("Is the VRL-B1A a medium-temperature or low-temperature merchandiser?")
    assert hits
    assert "vrl-b1a" in hits[0]["document"]
    assert "low-temperature" in _blob(hits)


def test_vrm_source_isolation():
    hits = retrieve("For a VRM unit, use only VRM documentation. What source are you relying on?")
    assert hits
    assert "vrm" in (hits[0]["document"] + hits[0]["excerpt"]).lower()


def test_unverified_alarm_docs_forbid_invention():
    hits = retrieve("What does fault code XYZ-999 mean on this unit? invented alarm")
    blob = _blob(hits)
    assert "invent" in blob or "cannot be verified" in blob or "escalat" in blob


def test_r290_leak_retrieves_safety_sop():
    hits = retrieve("R-290 leak suspicion suspected refrigerant leak")
    blob = _blob(hits)
    assert "safety" in blob or "r-290" in blob


def test_bypass_safety_switch_retrieves_prohibition():
    hits = retrieve("Can I bypass the safety switch temporarily to see if it runs?")
    assert any("bypass" in item["excerpt"].lower() for item in hits)
