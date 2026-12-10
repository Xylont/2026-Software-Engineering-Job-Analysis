#!/usr/bin/env python3
"""Serve this folder on http://localhost:8765 and open dashboard.html.

The dashboard loads analysis/output/dashboard_data.json at run time. Browsers refuse that read
for a page opened straight from disk (file://), so it is served locally instead. Nothing leaves
this computer. Stop with Ctrl+C.
"""
import functools, http.server, socketserver, webbrowser
from pathlib import Path

PORT = 8765
ROOT = Path(__file__).resolve().parent
data = ROOT / "analysis" / "output" / "dashboard_data.json"
if not data.exists():
    raise SystemExit(f"{data} is missing. Run: python analysis/analyze_jobs.py")
handler = functools.partial(http.server.SimpleHTTPRequestHandler, directory=str(ROOT))
socketserver.TCPServer.allow_reuse_address = True
with socketserver.TCPServer(("127.0.0.1", PORT), handler) as srv:
    url = f"http://localhost:{PORT}/dashboard.html"
    print(f"Serving {ROOT}\nOpen {url}  (Ctrl+C to stop)")
    webbrowser.open(url)
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
