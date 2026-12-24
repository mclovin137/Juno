#!/usr/bin/env bash
# code-review (Python): o mesmo lint fixado por hash da CI rápida.
set -euo pipefail
exec scripts/ci/lint.sh
