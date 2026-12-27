# AI CCTV Monitor

Self-hosted camera monitoring that runs on your own computer. Point it at a webcam, a video file or an
RTSP recorder, draw a zone, and get an alert when:

- a tracked person **leaves the zone** you drew
- a person **appears to be using a phone**

Video is processed locally, and the app turns off Ultralytics usage reporting. A small web dashboard shows the annotated live feed, and each alert is saved with an
evidence image so it can be reviewed later.

> **Status: early prototype (0.1).** Detection is imperfect. Read [Limitations](#limitations) and
> [Responsible use](#responsible-use) before relying on it.

## Quick start

You need Python 3.10, 3.11 or 3.12. The first run downloads the YOLOv8n model (about 6 MB).

```bash
git clone https://github.com/karraraleshaiker-art/AI-CCTV.git
cd AI-CCTV
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e .
```

Copy `config.example.json` to `config.local.json` and set `camera_source`:

| Source | `camera_source` |
| --- | --- |
| Webcam | `"0"` |
| Video file | `"clip.mp4"` |
| Any RTSP or HTTP stream | `"rtsp://USER:PASSWORD@192.0.2.10:554/path"` |
| Recorder (NVR) | leave empty and fill in the `nvr_*` fields |

Then start it and open <http://127.0.0.1:8000>:

```bash
ai-cctv --config config.local.json
```

`config.local.json` is ignored by Git, so your camera password stays out of the repository.

### Windows launcher

Double-click `run_nvr_ai.bat`. It creates the Python environment, asks for the recorder address, channel and login,
and opens the dashboard. The password is not saved. `test_nvr_connection.bat` checks only the camera connection.

## Connecting a recorder

Set `nvr_host`, `nvr_username`, `nvr_password`, `nvr_channel` and `nvr_stream` (`main` or `sub`), then choose the
`nvr_url_style` that matches your recorder:

| Style | Path for channel 1, main stream |
| --- | --- |
| `hikvision` | `/Streaming/Channels/101` |
| `dahua` | `/cam/realmonitor?channel=1&subtype=0` |
| `generic` | `/0.1` |

For anything else, put the path in `nvr_path`. To test a stream without starting the dashboard:

```bash
ai-cctv-probe --config config.local.json
```

## Using the dashboard

Click **Edit Zone**, then **Clear**, click at least three points on the video, and click **Save Zone**.

A person must be seen inside the zone for three frames before leaving it can raise an alert. Alerts go to
`output/alerts/alerts.jsonl` and evidence images to `output/evidence/`. Nothing is deleted from the evidence folder
automatically.

## Tuning

| Setting | Effect |
| --- | --- |
| `model_imgsz` | Larger finds people further away, smaller runs faster |
| `confidence` | Lower finds more but makes more mistakes |
| `phone_persistence_frames` | Consecutive frames with a phone nearby before an alert |
| `leave_persistence_frames` | Consecutive frames outside the zone before an alert |
| `alert_cooldown_seconds` | Minimum gap between repeats of the same alert for one person |

If an H.265 stream shows grey frames, switch the camera to H.264.

## How it works

`camera → YOLOv8 detection → IoU tracker → zone and phone rules → alerts and dashboard`

| File | Purpose |
| --- | --- |
| `cctv_ai/pipeline.py` | Video loop, reconnects and alert rules |
| `cctv_ai/detector.py` | YOLO wrapper |
| `cctv_ai/tracker.py` | Frame-to-frame person tracking |
| `cctv_ai/zones.py` | Zone geometry |
| `cctv_ai/alerts.py` | Alert history and cooldown |
| `cctv_ai/app.py` | FastAPI server; the dashboard is in `cctv_ai/static/` |

## Limitations

- Phone use is a rule, not a trained behaviour model: it means a detected phone is near someone's upper body. Small,
  distant or hidden phones are missed, and a phone lying nearby can cause a false alert.
- Someone who disappears from view without first being seen outside the zone does not raise a zone alert.
- People who cross paths can swap track numbers. Track numbers do not identify anyone.
- One camera per running instance.
- Speed depends on your hardware. If the frame rate is low, especially without a GPU, try `model_imgsz` 640 or lower.
- No accuracy benchmark has been published yet.

## Responsible use

Monitoring people affects their privacy and may be regulated where you live. Tell people they are being monitored,
have a lawful reason, limit who can see the footage, and delete evidence you no longer need. Have a person review
every alert; do not use alerts as the only basis for discipline or any other decision about someone. This project
does not do face recognition.

The dashboard has **no login**. It listens only on your own computer by default. Do not expose it to a network
without putting authentication in front of it.

## Contributing

Bug reports and pull requests are welcome. See [CONTRIBUTING.md](CONTRIBUTING.md), and
[SECURITY.md](SECURITY.md) for vulnerabilities.

## License

[AGPL-3.0-or-later](LICENSE). The project depends on
[Ultralytics YOLO](https://github.com/ultralytics/ultralytics), which is also AGPL-3.0 unless you hold a commercial
licence from Ultralytics.
