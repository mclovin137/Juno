"""Roda a solução em Python ou SQL num processo separado: executor.py solucao casos.json saida.json"""

import json
import runpy
import sqlite3
import sys
import time


def preparar(solucao: str, dados: dict):
    if not solucao.endswith(".sql"):
        return runpy.run_path(solucao)[dados["funcao"]]
    with open(solucao, encoding="utf-8") as arquivo:
        consulta = arquivo.read()

    def consultar(linhas: str) -> list:
        banco = sqlite3.connect(":memory:")
        banco.executescript(dados["esquema"] + linhas)
        return [list(linha) for linha in banco.execute(consulta)]

    return consultar


def main(solucao: str, casos: str, saida: str) -> None:
    with open(casos, encoding="utf-8") as arquivo:
        dados = json.load(arquivo)
    funcao, resultados, inicio = preparar(solucao, dados), [], time.perf_counter()
    for caso in dados["casos"]:
        try:
            valor = funcao(*json.loads(json.dumps(caso["entrada"])))
            json.dumps(valor)
            resultados.append({"valor": valor})
        except Exception as erro:
            resultados.append({"erro": f"{type(erro).__name__}: {erro}"})
    ms = (time.perf_counter() - inicio) * 1000
    with open(saida, "w", encoding="utf-8") as arquivo:
        json.dump({"ms": ms, "resultados": resultados}, arquivo)


if __name__ == "__main__":
    main(*sys.argv[1:4])
