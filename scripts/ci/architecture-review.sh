#!/usr/bin/env bash
# architecture-review: fronteiras declaradas em docs/arquitetura/restricoes.json.
set -euo pipefail
python3 -I scripts/ci/verificar-arquitetura.py --raiz .
python3 -I scripts/ci/verificar-arquitetura.py --raiz . --semear
