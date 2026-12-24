# Bibliotecas e ferramentas do Juno

O manifest (`pyproject.toml`) e os arquivos com hash são a fonte da versão. Atualize esta lista na mesma alteração.

## No Worker

| Componente | Fonte | Finalidade |
|---|---|---|
| `fastapi` (com `starlette` e `pydantic`) | `dependencies` | Rotas e validação da entrada |
| `workers` | runtime da Cloudflare | Ponte entre o Worker e o FastAPI |

## No computador

| Componente | Fonte | Finalidade |
|---|---|---|
| `typer` | extra `cli` | Comandos |
| `httpx` | extra `cli` | Cliente da API e do modelo local |
| `uvicorn` | extra `cli` | Páginas locais e demonstração |
| Java 21 | instalado à parte | Problemas em Java |
| Node 22.18 ou mais novo | instalado à parte | Problemas em TypeScript e publicação |

## No navegador

| Componente | Fonte | Finalidade |
|---|---|---|
| Pyodide 0.28.3 | CDN, em `publico/static/executor.js` | Python na página do problema |

## Desenvolvimento e CI

| Ferramenta | Fonte | Finalidade |
|---|---|---|
| `pytest`, `pytest-cov`, `hypothesis` | `requirements-dev.txt`, com hash | Testes, cobertura e propriedades |
| `ruff` | `requirements-lint.txt`, com hash | Lint e formato |
| `bandit`, `pip-audit` | `scripts/ci/requisitos-seguranca.txt`, com hash | Análise de segurança e vulnerabilidades |
| `lizard` | `scripts/ci/requisitos-metricas.txt`, com hash | Métricas informativas |
| `gitleaks` | imagem fixada nos workflows | Segredos |
| `workers-py` | grupo `worker` | Publicação do Worker em Python |
| `wrangler` 4.177.0 | `scripts/testar-d1.sh` | D1 local para os testes |

Para refazer `requirements-dev.txt`:

```bash
uv pip compile --generate-hashes --universal --python-version 3.12 --no-header --no-annotate \
  pyproject.toml --extra cli --group dev -o requirements-dev.txt
```
