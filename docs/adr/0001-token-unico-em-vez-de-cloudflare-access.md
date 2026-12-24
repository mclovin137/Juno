# 0001. Token único em vez de Cloudflare Access

- **Estado:** proposta em uso, aguarda aceite do dono · 24/12/2026

## Contexto

A especificação prefere o Cloudflare Access na frente do Worker, com um token só para a linha de comando. O Access protege o endereço inteiro, então a linha de comando precisaria de uma exceção. E se alguém desligasse o Access, o Worker ficaria aberto, a menos que conferisse a assinatura dele.

## Decisão

O próprio Worker exige login, com o mesmo token na linha de comando e no navegador, guardado como hash. Sem o hash configurado, ele não serve nada.

## Consequências

- Funciona igual no computador e na nuvem, e pode ser testado sem conta na Cloudflare.
- Não há segundo fator. O Access pode ser ligado por cima para as páginas; nesse caso, `/api/*` precisa de uma política de service token.
- **Rever se** o Juno tiver mais de um usuário.
