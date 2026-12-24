# Juno

Treino para entrevistas de desenvolvimento, com repetição espaçada. Você diz quanto tempo tem, e o Juno escolhe o que revisar hoje.

- **160 perguntas** com resposta-modelo, incluindo 4 desenhos de sistema e 6 trechos de código com defeito, em 46 itens: Java, Spring, Kafka, arquitetura, nuvem, IA e outros
- **24 algoritmos** em Java e Python, com casos de teste, mais 4 exercícios de SQL e TypeScript
- **Simulado** em três formatos: código, conversa técnica e conversa com o RH, geral ou por vaga
- **Estudar:** todas as perguntas e respostas por assunto, com busca
- **Histórias STAR** e registro das perguntas reais
- Perguntas e Python no celular; Java, SQL e TypeScript no computador

## Ver funcionando

Precisa de [uv](https://docs.astral.sh/uv/). Para os problemas em Java, também do JDK 21.

```bash
git clone https://github.com/mclovin137/juno && cd juno && uv tool install --editable '.[cli]'
juno demo
```

A demonstração abre em `http://localhost:8001`, com dados fictícios. O token de entrada aparece no terminal.

## Treinar

```bash
juno hoje                  # o que cabe em 45 minutos
juno treinar soma_de_dois  # cria o arquivo e liga o cronômetro
juno testar                # roda os casos, pede a nota e agenda a volta
juno servir                # abre as páginas em http://localhost:8000
```

Sem configurar nada, os dados ficam em `~/.juno`, neste computador. `juno --help` mostra os outros comandos, como `exportar`, `importar` e `curriculo`.

| Nota | Quer dizer |
|---|---|
| 0 a 2 | Não saiu, ou algum caso falhou: volta amanhã |
| 3 a 5 | Saiu, do mais difícil ao mais fácil: volta cada vez mais tarde |

Repetir antes da data fica no histórico, mas não muda a agenda. Ao treinar de novo um problema, o arquivo volta ao modelo, e a sua versão anterior fica guardada ao lado.

## Usar no celular, de graça

O Juno roda no plano grátis da Cloudflare. Precisa de Node e de uma conta.

```bash
npx wrangler login
scripts/publicar.sh                          # cria o banco e publica; pede o hash do token
juno configurar https://juno.<sua-conta>.workers.dev
juno publicar                                # envia as perguntas
python scripts/medir-cpu.py https://juno.<sua-conta>.workers.dev
```

Para levar o que você já fez no computador, rode `juno exportar ~/juno-copia.json` antes de `configurar` e `juno importar ~/juno-copia.json` depois, no lugar de `juno publicar`.

O último comando confere se o Worker cabe nos 10 ms de CPU por requisição do plano grátis. Se não couber, veja o [ADR 0002](docs/adr/0002-fastapi-e-o-limite-de-cpu.md).

## Mais

[Arquitetura](docs/arquitetura/README.md) · [Roadmap](docs/roadmap.md) · [Acervo e nível de uso](acervo/README.md) · [Verificação](docs/verificacao.md) · [Regras](docs/rules.md)

O processo de desenvolvimento segue o template Puck v1.11.0.
