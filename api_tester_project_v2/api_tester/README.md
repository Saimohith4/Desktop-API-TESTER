# Python API Testing Desktop Tool (Tkinter)

A lightweight, Postman-like desktop app to test REST APIs (GET/POST/PUT/DELETE) with a clean Tkinter GUI.

## Features
- Enter URL, method, headers, and body
- Send request using `requests` and view: status, time, headers, body
- Pretty-print JSON responses
- Save request/response history to `data/history.json`
- Export response to `.json` or `.txt`
- Clear fields quickly
- History viewer with re-run
- Basic error handling and URL validation hints

## Quick Start
```bash
python -m venv .venv
# Windows
.venv\Scripts\activate
# macOS/Linux
source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

## Packaging (optional)
Use PyInstaller to build an executable:

```bash
pip install pyinstaller
pyinstaller --noconfirm --onefile --windowed main.py
```
The executable will be in `dist/`.

## Notes
- History is stored in `data/history.json` (local only).
- The app tries to parse/format JSON automatically. If response is not JSON, raw text is shown.
- For safe testing, try public echo endpoints like https://httpbin.org.

### New in this build
- Query Params tab (key=value per line)
- Auth tab with Bearer token and Basic Auth
- History now saves params and minimal auth metadata
