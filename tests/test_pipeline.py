import time

import cv2
import numpy as np
from fastapi.testclient import TestClient

from cctv_ai import pipeline as pipeline_module
from cctv_ai.app import create_app
from cctv_ai.config import AppConfig
from cctv_ai.detections import BBox, Detection
from cctv_ai.pipeline import CCTVPipeline
from cctv_ai.state import RuntimeState
from cctv_ai.tracker import Track
from cctv_ai.zones import Zone

ZONE = Zone([(0, 0), (100, 0), (100, 100), (0, 100)])


def make_config(tmp_path, **overrides):
    values = {
        "alert_history_path": str(tmp_path / "alerts.jsonl"),
        "evidence_dir": str(tmp_path / "evidence"),
        "state_path": str(tmp_path / "state.json"),
        "log_dir": str(tmp_path / "logs"),
        "camera_reconnect_seconds": 0.05,
        "failed_read_reconnect_frames": 1,
        "stream_fps": 200,
    }
    return AppConfig(**{**values, **overrides})


def make_pipeline(tmp_path, **overrides):
    config = make_config(tmp_path, **overrides)
    return CCTVPipeline(config, RuntimeState(config.state_path, config.initial_zone))


def inside_track():
    return Track(id=1, bbox=BBox(40, 10, 60, 50), confidence=0.9)


def test_leaving_zone_alerts_once_after_persistence(tmp_path):
    pipeline = make_pipeline(tmp_path, leave_persistence_frames=2)
    track = inside_track()
    for _ in range(3):
        assert pipeline._evaluate_tracks([track], [], ZONE) == []

    track.bbox = BBox(140, 10, 160, 50)
    alerts = [alert.kind for _ in range(5) for alert in pipeline._evaluate_tracks([track], [], ZONE)]

    assert alerts == ["left_zone"]


def test_undetected_person_does_not_advance_counters(tmp_path):
    pipeline = make_pipeline(tmp_path)
    track = inside_track()
    track.missed = 1

    for _ in range(10):
        assert pipeline._evaluate_tracks([track], [], ZONE) == []

    assert track.inside_zone_frames == 0


def test_brief_zone_visits_do_not_add_up(tmp_path):
    pipeline = make_pipeline(tmp_path)
    track = inside_track()
    for _ in range(4):
        track.bbox = BBox(40, 10, 60, 50)
        pipeline._evaluate_tracks([track], [], ZONE)
        track.bbox = BBox(140, 10, 160, 50)
        pipeline._evaluate_tracks([track], [], ZONE)

    assert not track.was_confirmed_inside_zone


def test_cooldown_does_not_leave_orphan_evidence(tmp_path):
    pipeline = make_pipeline(tmp_path, alert_cooldown_seconds=60)
    alert = pipeline_module.PendingAlert("phone_use", 1, "phone")
    frame = np.zeros((20, 20, 3), dtype=np.uint8)

    pipeline._save_alerts([alert], frame)
    pipeline._save_alerts([alert], frame)

    assert len(list((tmp_path / "evidence").iterdir())) == 1


def test_unavailable_camera_is_retried(tmp_path, monkeypatch):
    attempts = []

    class ClosedCapture:
        def isOpened(self):
            return False

        def release(self):
            pass

    monkeypatch.setattr(pipeline_module, "YoloDetector", lambda *args, **kwargs: None)
    monkeypatch.setattr(
        pipeline_module, "open_video_capture", lambda *args: attempts.append(1) or ClosedCapture()
    )
    pipeline = make_pipeline(tmp_path, camera_source="rtsp://user:secret@192.0.2.10/stream")
    pipeline.start()
    wait_for(lambda: len(attempts) >= 3)
    snapshot = pipeline.snapshot()
    pipeline.stop()

    assert snapshot.running
    assert "secret" not in snapshot.error


def test_video_file_reaches_dashboard_api(tmp_path, monkeypatch):
    """Run a real video through capture, tracking, alerts and the HTTP API."""
    video = tmp_path / "clip.avi"
    writer = cv2.VideoWriter(str(video), cv2.VideoWriter_fourcc(*"MJPG"), 20, (320, 240))
    assert writer.isOpened()
    frame = np.zeros((240, 320, 3), dtype=np.uint8)
    frame[:, 160:] = 255
    for _ in range(20):
        writer.write(frame)
    writer.release()

    class FakeDetector:
        def __init__(self, *args, **kwargs):
            pass

        def detect(self, frame):
            return [
                Detection("person", 0.9, BBox(120, 40, 200, 200)),
                Detection("cell phone", 0.8, BBox(150, 70, 160, 85)),
            ]

    monkeypatch.setattr(pipeline_module, "YoloDetector", FakeDetector)
    config = make_config(tmp_path, camera_source=str(video))
    with TestClient(create_app(config)) as client:
        wait_for(lambda: client.get("/api/status").json()["alerts"])
        status = client.get("/api/status").json()
        alert = status["alerts"][0]

        assert alert["kind"] == "phone_use"
        assert status["tracks"][0]["inside_zone"]
        assert client.get(alert["evidence_url"]).headers["content-type"] == "image/jpeg"
        assert client.post(f"/api/alerts/{alert['id']}/ack").status_code == 200
        assert client.get("/").status_code == 200
        assert client.get("/static/app.js").status_code == 200


def wait_for(condition, timeout=10):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        if condition():
            return
        time.sleep(0.02)
    raise AssertionError("condition was not met in time")
