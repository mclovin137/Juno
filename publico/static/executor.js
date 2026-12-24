// Python no navegador (Pyodide). A política deste arquivo só libera a CDN, não a API do Juno.
const BASE = "https://cdn.jsdelivr.net/pyodide/v0.28.3/full/";
importScripts(`${BASE}pyodide.js`);
const PROGRAMA = `
import json
def igual(a, b):
    if isinstance(a, list) and isinstance(b, list):
        return len(a) == len(b) and all(map(igual, a, b))
    return isinstance(a, bool) == isinstance(b, bool) and a == b
def conferir(codigo, texto):
    dados, espaco, linhas, passaram = json.loads(texto), {}, [], 0
    ordenar = lambda v: sorted(v, key=json.dumps) if isinstance(v, list) else v
    try:
        exec(codigo, espaco)
        funcao = espaco[dados["funcao"]]
    except BaseException as erro:
        return json.dumps({"passou": False, "texto": f"{type(erro).__name__}: {erro}"})
    for n, caso in enumerate(dados["casos"], 1):
        try:
            obtido = json.loads(json.dumps(funcao(*caso["entrada"])))
        except BaseException as erro:
            obtido = f"{type(erro).__name__}: {erro}"
        a, b = obtido, caso["saida"]
        if dados.get("comparacao") == "sem_ordem":
            a, b = ordenar(a), ordenar(b)
        if igual(a, b):
            passaram += 1
        else:
            linhas.append(f"Caso {n}: esperado {json.dumps(b)}, veio {json.dumps(a)}")
    total = len(dados["casos"])
    texto = "\\n".join([f"{passaram} de {total} casos passaram.", *linhas[:5]])
    return json.dumps({"passou": passaram == total, "texto": texto})
conferir`;
const carregar = loadPyodide({ indexURL: BASE }).then((py) => py.runPython(PROGRAMA));
carregar.then(() => postMessage({ pronto: true }), () => postMessage({ semPython: true }));
onmessage = async ({ data }) => postMessage(JSON.parse((await carregar)(data.codigo, data.casos)));
