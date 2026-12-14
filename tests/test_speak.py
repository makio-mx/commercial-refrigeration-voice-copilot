from elevenlabs.speak import speak_work_order_id


def test_speak_work_order_id_example():
    assert speak_work_order_id("WO-808041") == (
        "doble u, o, guion, ocho, cero, ocho, cero, cuatro, uno"
    )


def test_speak_demo_work_order():
    assert speak_work_order_id("WO-8841") == "doble u, o, guion, ocho, ocho, cuatro, uno"
