# Arquitetura

```text
celular ──► Worker (páginas e API) ──► D1
                 ▲
terminal ── juno ┤  roda Java, Python, SQL e TypeScript no computador
                 └─ sem endereço configurado: o mesmo app, em memória, com SQLite local
```

| Parte | Faz | Não faz |
|---|---|---|
| `src/juno/nucleo` | SM-2, montagem do dia, nota, STAR e simulado. Funções puras | Não acessa banco, rede nem relógio |
| `src/juno/worker` | API, páginas, login e gravação | Não executa código do usuário |
| `src/juno/cli` | Treino no terminal, execução dos casos, fila offline | Não calcula agenda |
| `acervo` | Perguntas, problemas e soluções | Não copia enunciado de terceiros |

## Fronteiras verificadas na CI

- **RA-001:** `nucleo` não importa `worker` nem `cli`.
- **RA-002:** `worker` não importa `cli`. O código da linha de comando vai junto no pacote, porque o Wrangler inclui todo `.py`, mas nunca é importado.

## Como a agenda funciona

1. Cada tentativa é gravada com um id próprio. Reenviar não duplica.
2. A agenda do cartão é refeita do zero a partir de todas as tentativas, em ordem de data. Por isso uma tentativa offline que chega atrasada entra no lugar certo.
3. Só a tentativa feita no vencimento, ou depois, move a próxima data.
4. Teste que falha limita a nota a 2.
5. A linguagem do problema alterna quando ele é resolvido com todos os casos: Java, depois Python.

Duas tentativas do mesmo cartão gravadas no mesmo instante podem deixar a próxima data atrasada. Nenhuma se perde, e a tentativa seguinte corrige a agenda. Com um usuário só, o risco foi aceito.

## Como o dia é montado

Vencidos vêm antes dos novos, até 5 perguntas novas por dia. Segunda, quarta e sexta incluem um problema para resolver, se o tempo for de pelo menos 35 minutos. Nos outros dias, problema vencido vira “relembrar”, de 5 minutos.

Com notas supostas e 45 minutos por dia, a simulação de 90 dias passa por cerca de 113 das 146 perguntas e 14 dos 28 problemas. As trilhas de ordem 4 (IA e front-end) quase não aparecem nesse prazo; use o foco por vaga para adiantá-las. É ordem de grandeza, não previsão.

O simulado tem três formatos. “Código e perguntas” sorteia. As conversas seguem um roteiro e mostram uma pergunta por vez; a técnica leva 3 perguntas sorteadas no meio.

O simulado é à parte: recebe as respostas dadas até 60 minutos depois do início e não desconta do tempo do dia. “Relembrar” não conta como problema resolvido nele.

## Segurança

- Um token aleatório de 256 bits. O Worker guarda só o SHA-256 e recusa tudo se ele faltar.
- O navegador troca o token por um cookie assinado de 30 dias (`HttpOnly`, `Secure`, `SameSite=Strict`), e todo POST confere a origem. Trocar o hash encerra todas as sessões.
- Todo valor entra no SQL por parâmetro, e todo texto é escapado no HTML.
- A solução roda num processo separado, com limite de 10 segundos e sem as variáveis `JUNO_*`. Não é uma sandbox: rode só código seu.
- O Python do navegador roda num Web Worker que só acessa a CDN do Pyodide.

Decisões: [docs/adr](../adr).
