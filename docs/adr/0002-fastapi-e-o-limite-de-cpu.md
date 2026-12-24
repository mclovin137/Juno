# 0002. FastAPI no Worker, com a CPU a medir

- **Estado:** aguarda medição · 24/12/2026

## Contexto

O plano grátis dá 10 ms de CPU por requisição. Python com FastAPI pode passar disso, e só o Worker publicado responde.

## Decisão

Começar com FastAPI, como na especificação. Arquivos estáticos saem direto da Cloudflare, cada página faz poucas consultas e cada consulta traz só o que mostra.

Depois de publicar, rode `python scripts/medir-cpu.py <endereço>`. O script falha se o p95 passar de 10 ms ou se algum pedido for interrompido.

## Se passar do limite

1. Trocar o FastAPI por rotas simples em `src/entrada.py`. `servico.py`, `paginas.py` e o núcleo não mudam.
2. Levar o mesmo app para outro serviço grátis, com `BancoLocal` ou um banco externo.
