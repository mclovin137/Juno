# 0003. Um parâmetro JSON por consulta

- **Estado:** em uso · 24/12/2026

## Contexto

O mesmo SQL precisa rodar no D1 e no SQLite. O D1 limita parâmetros e consultas por requisição, e o `None` do Python não vira `NULL` ao atravessar para o JavaScript.

## Decisão

Toda consulta recebe um único parâmetro com JSON, lido por `?1 ->> 'campo'` ou `json_each(?1)`. Inserir 25 cartões é um comando só.

## Consequências

- Não há SQL montado com dados nem conversão de tipos.
- A leitura do SQL exige conhecer `json_each`.
- `scripts/testar-d1.sh` roda os testes no motor real do D1.
