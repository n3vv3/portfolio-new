#!/bin/sh

cd "$(dirname "$0")" || exit 1

PORT="${1:-8000}"
echo "Portfolio preview: http://127.0.0.1:${PORT}/"
echo "Pages refresh automatically when you save a file. Press Ctrl+C to stop."
exec python3 preview_server.py "$PORT"
