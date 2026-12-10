#!/usr/bin/env bash
# Serve this folder on http://localhost:8765 and open dashboard.html.
#
# The dashboard loads analysis/output/dashboard_data.json at run time. Browsers refuse that
# read for a page opened straight from disk (file://), so it is served locally instead.
# Nothing leaves this computer. Stop with Ctrl+C.
#
# Usage: ./serve_dashboard.sh [port]      (works in Git Bash, WSL, macOS and Linux)
set -euo pipefail

PORT="${1:-8765}"
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
DATA="$ROOT/analysis/output/dashboard_data.json"
URL="http://localhost:$PORT/dashboard.html"

if [[ ! -f "$DATA" ]]; then
  echo "$DATA is missing. Run: python analysis/analyze_jobs.py" >&2
  exit 1
fi

# Bash has no web server of its own, so use Python's built-in one.
PY=""
for candidate in python3 python py; do
  if command -v "$candidate" >/dev/null 2>&1 && "$candidate" -c "import http.server" >/dev/null 2>&1; then
    PY="$candidate"
    break
  fi
done
if [[ -z "$PY" ]]; then
  echo "Python 3 was not found on PATH (tried python3, python, py)." >&2
  exit 1
fi

open_browser() {
  if grep -qi microsoft /proc/version 2>/dev/null; then cmd.exe /c start "" "$URL" >/dev/null 2>&1   # WSL
  elif command -v xdg-open >/dev/null 2>&1; then xdg-open "$URL" >/dev/null 2>&1                    # Linux
  elif command -v open >/dev/null 2>&1; then open "$URL"                                            # macOS
  elif command -v start >/dev/null 2>&1 || [[ "${OSTYPE:-}" == msys* || "${OSTYPE:-}" == cygwin* ]]; then start "" "$URL"  # Git Bash
  else echo "Open $URL in your browser."
  fi
}

cd "$ROOT"
echo "Serving $ROOT"
echo "Open $URL  (Ctrl+C to stop)"
( sleep 1; open_browser || true ) &
exec "$PY" -m http.server "$PORT" --bind 127.0.0.1
