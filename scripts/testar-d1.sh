#!/usr/bin/env bash
# Roda os testes da API e das páginas no motor real do D1, na máquina local. Exige Node.
set -euo pipefail
cd "$(dirname "$0")/.."
wrangler=(npx --yes wrangler@4.177.0)
porta=${PORTA_D1:-8799}
estado=$(mktemp -d)
"${wrangler[@]}" d1 migrations apply teste --local --persist-to "$estado" --config tests/d1/wrangler.jsonc
"${wrangler[@]}" dev --local --persist-to "$estado" --config tests/d1/wrangler.jsonc --port "$porta" >"$estado/log" 2>&1 &
processo=$!
trap 'kill "$processo" 2>/dev/null; wait "$processo" 2>/dev/null; rm -rf "$estado"' EXIT
for _ in $(seq 60); do
  if curl --noproxy '*' -s -o /dev/null "http://127.0.0.1:$porta" -d '{"ler":["SELECT 1",null]}'; then break; fi
  sleep 1
done
JUNO_D1="http://127.0.0.1:$porta" "${PYTHON:-.venv/bin/python}" -m pytest -q tests/test_api.py tests/test_paginas.py
