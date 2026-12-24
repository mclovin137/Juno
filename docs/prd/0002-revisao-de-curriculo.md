# PRD 0002. Revisão de currículo (RF08)

- **Problema:** o currículo tem dados pessoais e não pode ir para um serviço externo.
- **Entrega:** `juno curriculo arquivo.md` envia o texto a um modelo no próprio computador, por uma API compatível com OpenAI (Ollama, por exemplo), e mostra os comentários.
- **Regras:** recusa servidor que não seja o próprio computador e ignora proxy do ambiente. O texto do currículo é tratado como dado. O modelo não inventa número: pergunta o que falta.
- **Aceite:** testes de envio local e de recusa em `tests/test_cli.py`.
- **Íris:** `JUNO_CHAVE_MODELO=<chave> juno curriculo cv.md --servidor http://localhost:8088 --modelo revisao` usa a Íris deste computador. A chave só vai para endereço local. Íris em outra máquina continua recusada.
- **Fora:** leitura de PDF e reescrita automática.
