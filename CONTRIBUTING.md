# Contributing

```bash
python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -e ".[dev]"
ruff check .
pytest
```

The tests need no camera, GPU or model download.

- For a bug, include your operating system, Python version, camera type and the relevant log lines from `runtime_logs/`.
- Add a test with each behaviour change, and keep pull requests to one topic.
- Never post camera passwords, private network addresses, or footage of people who have not agreed to it. Check a
  package made by `collect_logs.bat` before sharing it.

Helpful areas: a benchmark on openly licensed footage, support for several cameras, dashboard login, automatic
evidence deletion, and tests with more recorder brands.

Contributions are licensed under AGPL-3.0-or-later.
