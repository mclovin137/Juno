#!/usr/bin/env bash
# architecture-review: fronteiras declaradas em docs/arquitetura/restricoes.json.
set -euo pipefail
python3 -I scripts/ci/verificar-arquitetura.py --raiz .
# Prova que o verificador pega violação: com --semear, a saída 1 quer dizer "todas detectadas".
codigo=0
python3 -I scripts/ci/verificar-arquitetura.py --raiz . --semear || codigo=$?
test "$codigo" -eq 1
