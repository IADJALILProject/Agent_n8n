#!/usr/bin/env bash
set -euo pipefail

API_PORT="${API_PORT:-8000}"

# --- helpers ---
fail() { echo "❌ $*" >&2; exit 1; }
need() { command -v "$1" >/dev/null 2>&1 || fail "'$1' manquant"; }

need docker
need python3
need curl
need tr

# 0) Santé services
curl -fsS "http://localhost:${API_PORT}/health" >/dev/null || fail "API pas prête sur :${API_PORT}"

# 1) Token 24h (1 ligne, sans \r\n)
TOKEN=$(
  docker compose exec -T api python - <<'PY' | tr -d '\r\n'
import os,time
from jose import jwt
print(jwt.encode({"sub":"demo","exp":int(time.time())+86400},
                 os.getenv("JWT_SECRET","change-me"), algorithm="HS256"))
PY
) || fail "génération token"
echo "🔐 TOKEN OK"

# 2) (Optionnel) Unicité pour éviter les doublons à force d’ingérer
docker compose exec -T postgres psql -U agent -d agentdb \
  -c "CREATE UNIQUE INDEX IF NOT EXISTS uniq_documents_title_snippet ON documents (title, snippet);" >/dev/null \
  && echo "🧱 Index d'unicité OK (title, snippet)"

# 3) Ingestion KB (3 fiches)
ingest() {
  local title="$1" snippet="$2"
  curl -fsS -X POST "http://localhost:${API_PORT}/kb/ingest" \
    -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" \
    -d "{\"title\":\"${title}\",\"snippet\":\"${snippet}\"}" >/dev/null \
    && echo "📥 Ingest: ${title}"
}
ingest "Réinitialiser un mot de passe" "Paramètres > Sécurité > Réinitialiser. Un email est envoyé."
ingest "Mettre à jour un moyen de paiement" "Facturation > Moyens de paiement > Ajouter une carte."
ingest "Délai de réponse support" "Réponse du support sous 4h ouvrées (P2)."

# 4) Contrôle embeddings
docker compose exec -T postgres psql -U agent -d agentdb \
  -c "SELECT COUNT(*) total, COUNT(embedding) with_embedding FROM documents;" \
  || fail "SELECT documents"
echo "✅ Embeddings OK (voir lignes au-dessus)"

# 5) Smoke tests
echo "🔎 RAG search (mot de passe) :"
curl -fsS "http://localhost:${API_PORT}/kb/search?q=mot%20de%20passe" \
  -H "Authorization: Bearer ${TOKEN}" | python3 -m json.tool

echo "🤖 Agent invoke (stub):"
curl -fsS -X POST "http://localhost:${API_PORT}/agent/invoke" \
  -H "Authorization: Bearer ${TOKEN}" -H "Content-Type: application/json" \
  -d '{"prompt":"Comment réinitialiser mon mot de passe ?","client_id":"acme"}' | python3 -m json.tool
