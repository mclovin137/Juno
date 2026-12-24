# Acervo

| Arquivo | Conteúdo |
|---|---|
| `perfil.toml` | Os 42 itens, por trilha e ordem de treino |
| `perguntas/<trilha>/<item>.toml` | Pelo menos 3 perguntas: conceito, problema prático e um exemplo seu |
| `entrevista.toml` | Roteiros das conversas, com o que soa sênior e o que perguntariam em seguida |
| `comportamentais.toml` | Perguntas do sorteio, ligadas às histórias por competência |
| `problemas/<padrao>/<problema>/` | `problema.toml`, `enunciado.md`, `casos.json` e as soluções |
| `revisao_de_curriculo.md` | Instrução usada por `juno curriculo` |

Os enunciados são próprios; o link leva ao problema original. Depois de mudar algo, rode `juno publicar`.

## Nível de uso

Crie `acervo/perfil.local.toml`, que fica fora do Git, com `profissional`, `pessoal` ou `estudo` para cada item:

```toml
java = "profissional"
fine-tuning = "pessoal"
```

O Juno mostra esse nível junto da resposta, para ela não prometer mais do que você fez.

## Suas respostas

`acervo/respostas.local.toml` também fica fora do Git. Cada chave é o id da pergunta, e o texto aparece antes da resposta-modelo:

```toml
entrevista-1 = "Sou desenvolvedor Java, hoje em..."
java-3 = "No projeto tal, usei..."
```

O id é o nome do item, ou `entrevista`, com a posição da pergunta no arquivo. Por isso, pergunta nova entra sempre no fim.

## Casos de teste

`entrada` é a lista de argumentos e `saida`, o retorno. `"comparacao": "sem_ordem"` ignora a ordem do primeiro nível. Em SQL, `esquema` cria as tabelas e a entrada insere as linhas.
