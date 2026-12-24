# Regras do projeto Juno

Contrato do projeto, apontado por `AGENTS.md` e `CLAUDE.md`. A política global está em `~/.agents/rules.md` (Puck). Estas regras só acrescentam ou restringem.

## Ordem de prioridades

Segurança > desempenho > qualidade de código > tempo de desenvolvimento. Em conflito, a prioridade maior vence e a escolha fica registrada no PR.

## Regras específicas

- **Superfícies críticas:** `src/juno/worker/acesso.py`, a conferência de origem, `src/juno/worker/banco.py`, `migrations/`, `src/juno/cli/executar.py`, `.github/` e `scripts/publicar.sh`.
- **O repositório é público.** Nunca versionar histórias, respostas de entrevista, currículo, exportação, token, `acervo/perfil.local.toml` ou nome de cliente e de empresa. Exemplos são fictícios e dizem isso.
- **Branches:** task em branch própria, PR para `dev` com a CI rápida verde e até 30 arquivos. `dev → main` só com revisão humana, seguida da revisão dos agentes. O dono faz o merge em `main`.
- **Fluxo:** Roadmap → PRD → tasks → casos de teste, com o teste que falha primeiro. Os gates ficam em `.puck/gates.json`.
- **Núcleo puro:** regra de agenda, dia, nota e simulado fica em `nucleo`, com data por parâmetro.
- **SQL:** um parâmetro JSON por consulta ([ADR 0003](adr/0003-um-parametro-json-por-consulta.md)). Migração já publicada não é editada; crie outra.
- **HTML:** só pela função `h()`, que escapa o texto. Sem script nem estilo embutido na página.
- **Dependências do Worker** ficam em `dependencies` e contam para o tamanho e a CPU. O que é do computador fica no extra `cli`.
- **Acervo:** enunciado próprio, com link para o original. Problema novo entra com solução e casos em todas as linguagens dele.
- **Idioma:** código, commits e documentos em português do Brasil.

## Arquivos padrão

Bibliotecas em [lib.md](lib.md), comandos em [verificacao.md](verificacao.md), entregas em [roadmap.md](roadmap.md) e fronteiras em [arquitetura](arquitetura/README.md). Existir documento não prova resultado.
