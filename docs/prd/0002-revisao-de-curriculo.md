# PRD 0002. Revisão de currículo (RF08)

- **Problema:** o currículo tem dados pessoais e não pode ir para um serviço externo.
- **Entrega:** `juno curriculo arquivo.md` envia o texto a um modelo no próprio computador, por uma API compatível com OpenAI (Ollama, por exemplo), e mostra os comentários.
- **Regras:** recusa servidor que não seja o próprio computador e ignora proxy do ambiente. O texto do currículo é tratado como dado. O modelo não inventa número: pergunta o que falta.
- **Aceite:** testes de envio local e de recusa em `tests/test_cli.py`.
- **Limite:** a especificação cita a Íris. A ligação direta com ela fica para quando a Íris oferecer uma API compatível; basta informar `--servidor`.
- **Fora:** leitura de PDF e reescrita automática.
