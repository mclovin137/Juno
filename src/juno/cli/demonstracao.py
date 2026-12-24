"""Servidor local das páginas e demonstração com dados fictícios."""

import asyncio
import tempfile
from datetime import date, datetime, timedelta
from pathlib import Path
from random import Random

import typer
import uvicorn
from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

from juno.cli import acervo
from juno.cli.cliente import app_local
from juno.worker import servico
from juno.worker.banco import BancoLocal

HISTORIA = {
    "id": "demo",
    "titulo": "Fila que travava aos domingos (fictícia)",
    "situacao": "O processamento de pedidos parava todo domingo e a equipe só via na segunda.",
    "tarefa": "Eu precisava achar a causa e impedir que a fila voltasse a travar.",
    "acao": "Reproduzi a falha, isolei a mensagem inválida, criei uma fila de erro e um alerta.",
    "resultado": "O atraso médio caiu 80% e nenhuma parada se repetiu em 3 meses.",
    "evidencia": "Painel de atraso da fila, antes e depois.",
    "competencias": "problema difícil",
}


async def preencher(banco: BancoLocal, hoje: date, dias: int = 30) -> None:
    sorteio = Random(7)  # nosec B311
    cartoes = [{**c, "ativo": 1} for c in acervo.cartoes(pessoal=False)]
    await servico.publicar(banco, acervo.itens(pessoal=False), cartoes, [c["id"] for c in cartoes])
    for n in range(dias, 0, -1):
        dia = hoje - timedelta(days=n)
        for i, a in enumerate(await servico.hoje(banco, dia, 45)):
            resolver = a["atividade"] == "resolver"
            nota = sorteio.choices(range(6), (2, 6, 10, 28, 34, 20))[0]
            tentativa = {
                "id": f"demo-{n}-{i}",
                "cartao_id": a["id"],
                "tipo": a["atividade"],
                "linguagem": a["linguagem"] if resolver else None,
                "minutos": round(a["minutos"] * sorteio.uniform(0.6, 1.3), 1),
                "passou": nota > 2 if resolver else None,
                "nota": nota,
                "dia": dia.isoformat(),
                "criada_em": datetime(dia.year, dia.month, dia.day, 19, i).isoformat(),
            }
            await servico.registrar(banco, tentativa)
    await servico.salvar_historia(banco, HISTORIA)


def com_estaticos(app: FastAPI) -> FastAPI:
    app.mount("/static", StaticFiles(directory=acervo.RAIZ / "publico" / "static"))
    return app


def servir(token: str, porta: int, banco: Path | None = None) -> None:
    typer.echo(f"Abra http://localhost:{porta} e entre com o token: {token}\nCtrl+C encerra.")
    uvicorn.run(com_estaticos(app_local(token, banco)), host="127.0.0.1", port=porta, log_level="warning")


def demonstrar(porta: int) -> None:
    with tempfile.TemporaryDirectory(prefix="juno-demo-") as pasta:
        banco = Path(pasta) / "demo.db"
        asyncio.run(preencher(BancoLocal(banco, acervo.RAIZ / "migrations"), date.today()))
        servir("demonstracao", porta, banco)
