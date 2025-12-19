#!/usr/bin/env bash
set -e
resp=$(curl -s http://localhost:8000/health || true)
echo "$resp" | grep -q '"status": "ok"' && echo "API OK" || (echo "API FAIL"; exit 1)