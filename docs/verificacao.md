# Comandos de verificação

Guarda comandos e alcance, não resultados. Precisa de uv, Java 21 e Node 22.18 ou mais novo.

| Comando, na raiz | O que comprova | Limite |
|---|---|---|
| `uv run --extra cli pytest` | Regras, API, páginas, terminal e todas as soluções do acervo | Usa SQLite, não o D1 |
| `scripts/testar-d1.sh` | API e páginas no motor real do D1, com o adaptador de produção | Não roda o Python dentro do Worker |
| `scripts/ci/lint.sh` | Lint e formato | — |
| `scripts/ci/architecture-review.sh` | Fronteiras RA-001 e RA-002 | Só imports |
| `scripts/ci/security-review.sh` | Bandit e vulnerabilidades nas dependências | Precisa de internet |
| `python scripts/medir-cpu.py <endereço>` | CPU por requisição no Worker publicado | Só depois de publicar |
| `uv run --extra cli juno demo` | As telas com dados fictícios | Conferência visual |

A CI rápida (PR para `dev`) roda segredos, sintaxe, fronteiras, tamanho do PR, lint e testes. A completa (PR para `main`) roda code, security, test e architecture review. O job `gate` reprova se algum faltar.
