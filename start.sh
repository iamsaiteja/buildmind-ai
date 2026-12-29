#!/bin/bash
set -euo pipefail
gunicorn --bind 127.0.0.1:8000 --workers 1 --threads 3 --timeout 100 app:app &
streamlit run dashboard.py --server.address 127.0.0.1 --server.baseUrlPath lab --server.port 8501 --server.headless true --browser.gatherUsageStats false --server.fileWatcherType none &
caddy run --config /work/Caddyfile --adapter caddyfile &
trap 'kill $(jobs -p) 2>/dev/null || true' EXIT
wait -n
