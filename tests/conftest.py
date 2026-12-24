import asyncio
import os
from datetime import UTC, datetime, timedelta

import pytest
from fastapi.testclient import TestClient

from juno.cli import acervo
from juno.worker import servico
from juno.worker.acesso import resumo
from juno.worker.app import Ambiente, criar_app
from juno.worker.banco import BancoLocal

TOKEN = "token-de-teste"


@pytest.fixture
def banco(tmp_path):
    if url := os.environ.get("JUNO_D1"):
        from d1.ponte import banco_d1

        b = banco_d1(url)
    else:
        b = BancoLocal(tmp_path / "teste.db", acervo.RAIZ / "migrations")
    cartoes = [{**c, "ativo": 1} for c in acervo.cartoes()]
    asyncio.run(servico.publicar(b, acervo.itens(), cartoes, [c["id"] for c in cartoes]))
    yield b
    if isinstance(b, BancoLocal):
        b.conexao.close()


@pytest.fixture
def anonimo(banco):
    ambiente = Ambiente(banco, resumo(TOKEN))
    with TestClient(criar_app(lambda _: ambiente), base_url="https://juno.teste", follow_redirects=False) as c:
        yield c


@pytest.fixture
def api(anonimo):
    anonimo.headers["Authorization"] = f"Bearer {TOKEN}"
    return anonimo


@pytest.fixture
def navegador(anonimo):
    assert anonimo.post("/entrar", data={"token": TOKEN}).status_code == 303
    anonimo.headers["Origin"] = "https://juno.teste"
    return anonimo


@pytest.fixture
def hoje():
    return (datetime.now(UTC) - timedelta(hours=3)).date()
