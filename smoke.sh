#!/usr/bin/env bash
set -euo pipefail

API="http://localhost:${API_PORT:-8000}"
TEI="http://localhost:${TEI_PORT:-8090}"

echo "🩺 API /health"
curl -sfS "$API/health" && echo

echo "🧠 TEI readiness (fallback sur /embed)"
if curl -sfS "$TEI/ready" >/dev/null 2>&1; then
  echo "ready OK"
else
  echo "ready 404 (attendu sur cette image) → test /embed"
  curl -sfS -X POST "$TEI/embed" -H 'Content-Type: application/json' -d '{"inputs":"ping"}' | head -c 120; echo
fi

echo "🔐 token"
TOKEN=$(
  docker compose exec -T api python - <<'PY' | tr -d '\r\n'
import os,time
from jose import jwt
print(jwt.encode({"sub":"demo","exp":int(time.time())+3600},
                 os.getenv("JWT_SECRET","change-me"), algorithm="HS256"))
PY
)
echo "ok"

echo "🧪 API /debug/embed"
curl -sfS "$API/debug/embed?q=bonjour" -H "Authorization: Bearer $TOKEN" | python3 -m json.tool
