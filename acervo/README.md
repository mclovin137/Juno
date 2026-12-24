# Acervo

| Arquivo | Conteúdo |
|---|---|
| `perfil.toml` | Os 42 itens, por trilha e ordem de treino |
| `perguntas/<trilha>/<item>.toml` | Pelo menos 3 perguntas: conceito, problema prático e um exemplo seu |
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

## Casos de teste

`entrada` é a lista de argumentos e `saida`, o retorno. `"comparacao": "sem_ordem"` ignora a ordem do primeiro nível. Em SQL, `esquema` cria as tabelas e a entrada insere as linhas.
