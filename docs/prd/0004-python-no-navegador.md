# PRD 0004. Python no navegador

- **Problema:** sem o computador não dava para treinar código.
- **Entrega:** a página do problema tem um editor que roda os casos em Python no próprio aparelho, com Pyodide.
- **Regras:** execução num Web Worker, encerrado depois de 10 segundos. Ele só acessa a CDN, não a API do Juno. O resultado preenche a tentativa, e teste que falha limita a nota a 2.
- **Aceite:** solução certa, errada e com laço infinito conferidas no Chromium em 24/12/2026.
- **Limite:** a primeira carga baixa cerca de 12 MB antes da compressão. Java segue só no computador.
