# Roadmap

“Código” quer dizer mesclado em `dev` com a CI rápida verde. “Aceite” depende do uso real e só o dono pode dar.

## v0.1.0 — do primeiro problema ao projeto aberto · status: em revisão

- **Requisitos:** [PRD 0001](prd/0001-juno.md)
- **Superfícies de risco:** login, gravação no banco, execução de código local e CI
- **Testes:** propriedades no núcleo; API e páginas sobre banco real; soluções do acervo nas duas linguagens

| Etapa | Código | Aceite | Situação do aceite |
|---|---|---|---|
| 0. Um problema, ponta a ponta | concluído | O problema passa em Python e Java, aparece na URL pública e a CPU foi medida | Falta publicar e medir ([ADR 0002](adr/0002-fastapi-e-o-limite-de-cpu.md)) |
| 1. Hoje | concluído | A rotina cabe em 45 minutos por 5 dias seguidos | Falta usar por 5 dias |
| 2. Perfil completo | concluído | Todo item com pergunta e toda solução passando na CI | **Atendido:** 42 itens, 146 perguntas, 24 problemas |
| 3. Entrevista | concluído | 8 histórias com evidência e número real | Faltam as histórias do dono |
| 4. Simulado | concluído | Três simulados completos registrados | Falta fazer os três |
| 5. Projeto aberto | concluído | Outra pessoa instala e treina sem ajuda | Falta alguém testar |
| 6. Extensões | concluído | Cada uma com o próprio PRD | **Atendido:** PRDs [0002](prd/0002-revisao-de-curriculo.md), [0003](prd/0003-sql-e-typescript.md) [0004](prd/0004-python-no-navegador.md) e [0005](prd/0005-conversa-de-entrevista.md) |

A especificação previa duas semanas de uso, sem programar, entre as etapas 1 e 2. Em 24/12/2026 o dono pediu o desenvolvimento até o fim do roadmap, então a pausa passa para depois da v0.1.0. O que atrapalhar nesse período vira a v0.2.0.

### Revisões feitas em 24/12/2026

| Revisor | Achou | Situação |
|---|---|---|
| Neo (segurança), rodada 1 | 2 bloqueantes, 4 médias, 4 baixas | Corrigidas; corrida na agenda aceita e documentada |
| Neo (segurança), rodada 2 | Nenhum bloqueante, 5 médias, 9 baixas | Corrigidas as do código e da CI |
| Patrick Jane (QA) | 2 bloqueantes, 8 médias, 9 baixas | Corrigidas, com `tests/test_casos.py` para soluções erradas |

As correções da última rodada têm teste, mas não passaram por nova revisão: o Puck limita a duas rodadas. A revisão humana ainda não aconteceu.

A conversa de entrevista (PRD 0005) entrou depois dessas revisões e ainda não passou por elas.

### O que não pôde ser executado no desenvolvimento

| Item | Etapa | Por que não | Depende de | Como resolver |
|---|---|---|---|---|
| Publicar na URL pública | 0 | Exige login na conta Cloudflare | Conta do dono, Node e uv | `npx wrangler login` e `scripts/publicar.sh` |
| Rodar o Python dentro do Worker | 0 | A rede do ambiente bloqueou o runtime do Pyodide | Publicação | A primeira publicação é o teste. SQL e adaptador já passam no D1 local |
| Medir a CPU por requisição | 0 | Só existe no Worker publicado | Publicação | `python scripts/medir-cpu.py <endereço>` |
| 5 dias seguidos em até 45 minutos | 1 | É uso real | Dono | `juno hoje` todo dia |
| 8 histórias com evidência e número real | 3 | Inventar história ou número invalida o treino | Dono | Página Histórias |
| Três simulados completos | 4 | É treino real | Dono | Página Simulado |
| Outra pessoa instalar sem ajuda | 5 | Precisa de outra pessoa | Um convidado | Seguir só o README |
| Nível de uso de cada item | 2 | É dado pessoal, fora do Git | Dono | `acervo/perfil.local.toml` |
| Ligação direta com a Íris | 6 | A Íris ainda não oferece uma API conhecida | Projeto Íris | `juno curriculo --servidor` |
| Merge em `main` e tag | todas | O Puck exige revisão humana na promoção | Dono | PR `dev → main` |

**Ordem das dependências:** publicação → medição de CPU → decisão do ADR 0002 → uso no celular. Uso diário, histórias e simulados não dependem disso: já funcionam com `juno servir`.

## v0.2.0 — o que o uso mostrar · status: planejado

| # | Task | Dependência | Critério |
|---|---|---|---|
| 1 | Resolver a CPU, se passar de 10 ms | Medição | p95 abaixo de 10 ms ou plano B do ADR 0002 |
| 2 | Ajustar tempos e notas ao uso | 2 semanas de uso | Lista do dono |
| 3 | Decidir sobre a meta de linhas | — | Cortar função ou rever a meta |
