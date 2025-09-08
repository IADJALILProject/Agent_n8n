#!/usr/bin/env bash
set -euo pipefail

# Liste des ports à libérer (ajoute/enlève si besoin)
PORTS=(8000 8090 5678 5679 5432)

echo "=== ÉTAT AVANT ==="
for p in "${PORTS[@]}"; do
  echo -n "Port $p -> "
  ss -lptn 2>/dev/null | grep -q ":$p " && ss -lptn | grep ":$p " || echo "libre"
done
echo

# 1) Stopper conteneurs Docker qui publient ces ports
echo "=== DOCKER: stop des conteneurs qui utilisent ces ports ==="
docker ps --format '{{.ID}} {{.Ports}} {{.Names}}' | while read -r id ports name; do
  for p in "${PORTS[@]}"; do
    if echo "$ports" | grep -qE "0\.0\.0\.0:$p->|::$p->"; then
      echo "Stop $name ($id) car publie :$p"
      docker stop "$id" >/dev/null || true
    fi
  done
done

# 2) Tuer les processus Linux/WSL locaux sur ces ports
echo
echo "=== LINUX/WSL: kill des processus locaux sur ces ports ==="
for p in "${PORTS[@]}"; do
  if ss -lptn 2>/dev/null | grep -q ":$p "; then
    echo "Kill processus sur :$p"
    sudo fuser -k "${p}/tcp" || true
  else
    echo "Rien à tuer sur :$p"
  fi
done

echo
echo "=== ÉTAT APRÈS ==="
for p in "${PORTS[@]}"; do
  echo -n "Port $p -> "
  ss -lptn 2>/dev/null | grep -q ":$p " && ss -lptn | grep ":$p " || echo "libre"
done
