# PRD 0005. Conversa de entrevista

- **Origem:** uma simulação de entrevista feita pelo dono em 12/2026, conduzida por um entrevistador de vaga sênior.
- **Problema:** o simulado só sorteava problema e perguntas soltas. A entrevista de verdade é uma conversa: começa pela trajetória, aprofunda o que você contou e termina com as suas perguntas.
- **Entrega:** dois formatos novos, cada um com 11 perguntas, uma por vez. A técnica vai da trajetória ao diagnóstico em produção, com 3 perguntas sorteadas. A do RH cobre motivação, saída, pontos a desenvolver e pretensão.
- **Depois de responder:** aparecem a sua resposta, a resposta-modelo, o tempo de fala contra a meta, os pontos que soam sênior, com nota sugerida, e o que perguntariam em seguida.
- **Perguntas novas:** 20 técnicas que a simulação cobrou e faltavam, como memória da JVM, HashMap, ciclo da requisição no Spring e RAG contra MCP.
- **Regras:** nenhuma empresa ou número de alguém no repositório; a versão pessoal fica em `acervo/respostas.local.toml`. A demonstração não lê os arquivos locais.
- **Aceite:** `tests/test_paginas.py` e `tests/test_acervo.py`; tela conferida em 390 px.
- **Limite:** quem avalia é você. O Juno não ouve nem corrige a resposta.
