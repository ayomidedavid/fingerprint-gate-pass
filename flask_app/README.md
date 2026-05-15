Flask app for Fingerprint Gate Pass

This scaffold provides a minimal Flask web app that mirrors the existing PHP `register` and `verify` pages and integrates with a local fingerprint agent (mocked by default).

Files:
- `app.py` - Flask application (routes: /register, /verify)
- `templates/` - Jinja2 HTML templates for enrollment and verification
- `static/main.js` - client JS that calls the local agent to capture fingerprints
- `requirements.txt` - Python dependencies

Quick start (Windows PowerShell):

1. Create a virtual environment and install dependencies

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

2. Start the mock local agent (in a new terminal)

```powershell
python ..\flask_agent\agent.py
```

3. Run the Flask app

```powershell
$env:FLASK_APP = "app.py"
$env:FLASK_ENV = "development"
python app.py
```

4. Open http://127.0.0.1:5000/register and http://127.0.0.1:5000/verify

Switching to the real SDK:
- The local agent now includes `flask_agent/sdk_wrapper.py`, which can load a Python SDK wrapper or a Windows DLL.
- Set `AGENT_USE_MOCK=1` to force mock mode, or set `AGENT_USE_MOCK=0` and `FTR_DLL_PATH` to the vendor DLL path.
- Use `AGENT_FALLBACK_TO_MOCK=0` to fail when the SDK is unavailable instead of falling back to mock output.
- Start the real agent with a one-line command:

PowerShell:
```powershell
$env:AGENT_USE_MOCK = "0"; $env:AGENT_FALLBACK_TO_MOCK = "0"; $env:FTR_DLL_PATH = "C:\wamp64\www\fingerprint_gate_pass\flask_agent\ftrScanAPI.dll"; python agent.py
```

CMD:
set AGENT_USE_MOCK=0 && set AGENT_FALLBACK_TO_MOCK=0 && set FTR_DLL_PATH=C:\wamp64\www\fingerprint_gate_pass\flask_agent\ftrScanAPI.dll && python agent.py

- The agent also exposes `/status` for health checks and SDK load diagnostics.
- Ensure the agent runs as a service and binds only to `localhost`.

DB connection:
- The app uses MySQL with default credentials matching your current WAMP setup. Edit `app.py` or set environment variables (`DB_HOST`, `DB_USER`, `DB_PASSWORD`, `DB_NAME`).
