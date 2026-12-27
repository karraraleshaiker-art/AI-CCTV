from cctv_ai.tools.collect_diagnostics import sanitize_text


def test_sanitize_text_redacts_rtsp_password():
    text = "Opening rtsp://admin:secret123@192.0.2.10:554/Streaming/Channels/101"

    assert sanitize_text(text) == "Opening rtsp://admin:****@192.0.2.10:554/Streaming/Channels/101"


def test_sanitize_text_leaves_url_without_password():
    text = "Opening rtsp://192.0.2.10:554/Streaming/Channels/101"

    assert sanitize_text(text) == text
