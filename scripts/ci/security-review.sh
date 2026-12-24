#!/usr/bin/env bash
# security-review (Python): bandit no código e vulnerabilidades nas dependências fixadas.
set -euo pipefail
venv=$(mktemp -d "${RUNNER_TEMP:-${TMPDIR:-/tmp}}/venv-seguranca.XXXXXX")
trap 'rm -rf "$venv"' EXIT
python3 -I -m venv "$venv"
"$venv/bin/python" -I -m pip install -q --disable-pip-version-check --require-hashes --only-binary :all: -r scripts/ci/requisitos-seguranca.txt
"$venv/bin/bandit" -q -r src
"$venv/bin/pip-audit" --require-hashes --disable-pip -r requirements-dev.txt
