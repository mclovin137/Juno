# Roadmap

“Código” quer dizer mesclado em `dev` com a CI rápida verde. “Aceite” depende do uso real e só o dono pode dar.

## O que falta para finalizar · situação em 24/12/2026

O código das etapas 0 a 6 está em `dev`, com a CI completa verde. Falta publicar, preencher os dados pessoais e usar. O projeto termina quando as quatro listas abaixo estiverem marcadas.

### 1. Revisar e publicar · dono

Siga nesta ordem: cada passo depende do anterior.

- [ ] Decidir o login: token próprio, como está, ou Cloudflare Access ([ADR 0001](adr/0001-token-unico-em-vez-de-cloudflare-access.md)).
- [ ] Decidir a meta de tamanho: aceitar cerca de 2.300 linhas ou cortar função para chegar a 1.200.
- [ ] Revisar e mesclar o PR 13 (`dev → main`) e criar a tag `v0.1.0`. O Puck exige revisão humana na promoção.
- [ ] Publicar: `npx wrangler login` e `scripts/publicar.sh`. O script ainda não rodou contra a Cloudflare.
- [ ] Conferir que as páginas abrem no endereço público. É o primeiro teste do Python dentro do Worker; até aqui só o SQL e o adaptador rodaram no D1 local.
- [ ] Medir a CPU: `python scripts/medir-cpu.py <endereço>`. O p95 precisa ficar abaixo de 10 ms.
- [ ] Só se passar de 10 ms: trocar o FastAPI por rotas simples ([ADR 0002](adr/0002-fastapi-e-o-limite-de-cpu.md)). Essa parte é código.
- [ ] Ligar o terminal à nuvem: `juno configurar <endereço>` e `juno publicar`. Fecha a **etapa 0**.

### 2. Completar o código · concluído em 24/12/2026

Requisitos no [PRD 0006](prd/0006-desenho-leitura-e-experiencias.md).

- [x] Perguntas de JSF, SOAP, webhooks e PHP, uma de cada.
- [x] Desenho de sistema em 20 minutos: 4 enunciados.
- [x] Leitura de código com defeito: 6 trechos.
- [x] Revisão independente (Neo e Patrick Jane) das conversas de entrevista, da página Estudar e dos itens acima.

### 3. Dados pessoais · dono

Ficam fora do Git.

- [ ] Confirmar os 8 itens comentados em `acervo/perfil.local.toml`: TypeScript, DDD, Clean Architecture, JUnit, Mockito, SonarQube, TensorFlow e Angular.
- [ ] Trocar cada `[confirme]` de `acervo/respostas.local.toml` pelo que aconteceu de verdade, com números iguais aos do currículo.
- [ ] Preparar um fluxo real com saga, passo a passo.

### 4. Aceite pelo uso · dono

Já dá para começar com `juno servir`, sem publicar.

- [ ] **Etapa 1:** treinar 5 dias seguidos, em até 45 minutos por dia.
- [ ] **Etapa 3, fecha o MVP:** cadastrar 8 histórias com evidência e número real.
- [ ] **Etapa 4:** fazer três simulados completos.
- [ ] **Etapa 5:** outra pessoa instalar e treinar só com o README, depois do merge em `main`.

### Não bloqueia

- Ligação direta com a Íris: depende de ela oferecer uma API. Até lá, `juno curriculo` usa um modelo local, testado só com um servidor simulado.

## v0.1.0 — do primeiro problema ao projeto aberto · status: em revisão

- **Requisitos:** [PRD 0001](prd/0001-juno.md)
- **Superfícies de risco:** login, gravação no banco, execução de código local e CI
- **Testes:** propriedades no núcleo; API e páginas sobre banco real; soluções do acervo nas duas linguagens

| Etapa | Código | Aceite | Situação do aceite |
|---|---|---|---|
| 0. Um problema, ponta a ponta | concluído | O problema passa em Python e Java, aparece na URL pública e a CPU foi medida | Falta publicar e medir ([ADR 0002](adr/0002-fastapi-e-o-limite-de-cpu.md)) |
| 1. Hoje | concluído | A rotina cabe em 45 minutos por 5 dias seguidos | Falta usar por 5 dias |
| 2. Perfil completo | concluído | Todo item com pergunta e toda solução passando na CI | **Atendido:** 42 itens do perfil e 4 das experiências, 160 perguntas, 24 problemas |
| 3. Entrevista | concluído | 8 histórias com evidência e número real | Faltam as histórias do dono |
| 4. Simulado | concluído | Três simulados completos registrados | Falta fazer os três |
| 5. Projeto aberto | concluído | Outra pessoa instala e treina sem ajuda | Falta alguém testar |
| 6. Extensões | concluído | Cada uma com o próprio PRD | **Atendido:** PRDs [0002](prd/0002-revisao-de-curriculo.md), [0003](prd/0003-sql-e-typescript.md), [0004](prd/0004-python-no-navegador.md), [0005](prd/0005-conversa-de-entrevista.md) e [0006](prd/0006-desenho-leitura-e-experiencias.md) |

A especificação previa duas semanas de uso, sem programar, entre as etapas 1 e 2. Em 24/12/2026 o dono pediu o desenvolvimento até o fim do roadmap, então a pausa passa para depois da v0.1.0. O que atrapalhar nesse período vira a v0.2.0.

### Revisões feitas em 24/12/2026

| Revisor | Achou | Situação |
|---|---|---|
| Neo (segurança), rodada 1 | 2 bloqueantes, 4 médias, 4 baixas | Corrigidas; corrida na agenda aceita e documentada |
| Neo (segurança), rodada 2 | Nenhum bloqueante, 5 médias, 9 baixas | Corrigidas as do código e da CI |
| Neo, itens novos (conversas, Estudar, desenho e leitura) | Nenhum bloqueante, 2 médias, 5 baixas | Corrigidas 5; 2 baixas aceitas |
| Patrick Jane, itens novos | Nenhum bloqueante, 4 médias, 6 baixas | Corrigidas |
| Patrick Jane (QA) | 2 bloqueantes, 8 médias, 9 baixas | Corrigidas, com `tests/test_casos.py` para soluções erradas |

As correções da última rodada têm teste, mas não passaram por nova revisão: o Puck limita a duas rodadas. A revisão humana ainda não aconteceu.

Baixas aceitas: `/api/acervo` não valida o conteúdo de cada cartão, porque só o dono publica e publicar de novo corrige; e a busca de Estudar vai na URL, então fica no histórico do navegador. Não busque por nome de empresa.

## v0.2.0 — o que o uso mostrar · status: planejado

| # | Task | Dependência | Critério |
|---|---|---|---|
| 1 | Resolver a CPU, se passar de 10 ms | Medição | p95 abaixo de 10 ms ou plano B do ADR 0002 |
| 2 | Ajustar tempos e notas ao uso | 2 semanas de uso | Lista do dono |
| 3 | Adiantar IA e front-end na rotina | Uso | Hoje quase não aparecem em 90 dias; o foco por vaga contorna |
