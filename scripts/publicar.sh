#!/usr/bin/env bash
# Publica o Juno na Cloudflare (plano grátis). Antes: uv, Node e "npx wrangler login".
set -euo pipefail
cd "$(dirname "$0")/.."
wrangler() { uv run --quiet --group worker pywrangler "$@"; }

if ! grep -q '"database_id"' wrangler.jsonc; then
  echo "Primeira publicação: criando o Worker e o banco."
  # Sem o hash do token, o Worker responde 503 a tudo.
  wrangler deploy
fi
wrangler d1 migrations apply juno --remote
wrangler deploy
# Em variável: se a listagem falhar, o script para aqui em vez de pedir um segredo novo.
segredos=$(wrangler secret list)
if [[ "$segredos" != *JUNO_TOKEN_HASH* ]]; then
  echo "Rode 'juno token --novo', guarde o token e cole abaixo só o JUNO_TOKEN_HASH."
  wrangler secret put JUNO_TOKEN_HASH
fi
echo "Agora: juno configurar https://<endereço acima> e juno publicar"
