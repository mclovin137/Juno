"""Fala com o Juno na nuvem ou, sem endereço configurado, com um banco neste computador."""

import asyncio
import contextlib
import json
import os
import secrets
import tempfile
from pathlib import Path

import httpx
from fastapi import FastAPI

from juno.cli.acervo import RAIZ
from juno.worker.acesso import resumo
from juno.worker.app import Ambiente, criar_app
from juno.worker.banco import BancoLocal

PASTA = Path(os.environ.get("JUNO_PASTA", Path.home() / ".juno"))


DEFINITIVAS = (404, 409, 422)


class Indisponivel(Exception):
    """Vale tentar de novo depois: sem rede, token errado, limite de uso ou erro do servidor."""


class Recusado(Exception):
    """O servidor entendeu e não aceita estes dados: repetir não adianta."""


def gravar_privado(caminho: Path, dados: object) -> None:
    """Arquivo que só o dono lê: guarda o token e as respostas. Troca de uma vez, para não ficar pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    descritor, provisorio = tempfile.mkstemp(dir=caminho.parent, suffix=".tmp")  # já nasce com modo 600
    try:
        with open(descritor, "w", encoding="utf-8") as f:
            json.dump(dados, f, ensure_ascii=False)
        os.replace(provisorio, caminho)
    except BaseException:
        os.unlink(provisorio)
        raise


def ler_json(caminho: Path, padrao: object) -> object:
    return json.loads(caminho.read_text(encoding="utf-8")) if caminho.exists() else padrao


def configuracao() -> dict:
    """Na primeira execução, cria o token do banco local."""
    caminho = PASTA / "config.json"
    dados = ler_json(caminho, {})
    if not dados.get("token"):
        dados = {"url": "", "token": secrets.token_urlsafe(32)}
        gravar_privado(caminho, dados)
    return dados


def app_local(token: str, banco: Path | None = None) -> FastAPI:
    PASTA.mkdir(parents=True, exist_ok=True, mode=0o700)
    ambiente = Ambiente(BancoLocal(banco or PASTA / "juno.db", RAIZ / "migrations"), resumo(token))
    return criar_app(lambda _: ambiente)


class Cliente:
    def __init__(self) -> None:
        dados = configuracao()
        self.local = not dados["url"]
        transporte = httpx.ASGITransport(app_local(dados["token"])) if self.local else None
        self._opcoes = {
            "transport": transporte,
            "base_url": dados["url"] or "http://localhost",
            "headers": {"Authorization": f"Bearer {dados['token']}"},
            "timeout": 20,
        }

    def pedir(self, metodo: str, caminho: str, corpo: object = None) -> object:
        async def enviar() -> httpx.Response:
            async with httpx.AsyncClient(**self._opcoes) as c:
                return await c.request(metodo, caminho, json=corpo)

        try:
            resposta = asyncio.run(enviar())
        except httpx.TransportError as erro:
            raise Indisponivel(f"sem conexão ({erro})") from erro
        if resposta.status_code in DEFINITIVAS:
            raise Recusado(f"{resposta.status_code}: {resposta.text[:300]}")
        if resposta.status_code >= 300:
            dica = "; confira o token com juno configurar" if resposta.status_code == 401 else ""
            raise Indisponivel(f"o servidor respondeu {resposta.status_code}{dica}")
        return resposta.json() if resposta.content else None


class Fila:
    """Tentativas à espera de envio, uma por arquivo: dois terminais não apagam o trabalho um do outro.

    O id de cada tentativa impede registro em dobro.
    """

    def __init__(self) -> None:
        self.pasta, self.recusadas = PASTA / "fila", PASTA / "recusadas"

    def acrescentar(self, tentativa: dict) -> None:
        gravar_privado(self.pasta / f"{tentativa['id']}.json", tentativa)

    def enviar(self, cliente: Cliente) -> tuple[dict[str, dict], list[str]]:
        """Devolve as respostas por id e as recusas. Para no primeiro problema passageiro."""
        respostas, recusas = {}, []
        for arquivo in sorted(self.pasta.glob("*.json")):
            try:
                tentativa = json.loads(arquivo.read_text(encoding="utf-8"))
                respostas[tentativa["id"]] = cliente.pedir("POST", "/api/tentativas", tentativa)
                arquivo.unlink(missing_ok=True)
            except FileNotFoundError:
                continue  # outro terminal já enviou esta
            except Recusado as erro:
                recusas.append(f"{tentativa['cartao_id']}: {erro}")
                self.recusadas.mkdir(exist_ok=True, mode=0o700)
                with contextlib.suppress(FileNotFoundError):
                    os.replace(arquivo, self.recusadas / arquivo.name)
            except Indisponivel:
                break
        return respostas, recusas

    def devolver_recusadas(self) -> int:
        recusadas = list(self.recusadas.glob("*.json"))
        self.pasta.mkdir(parents=True, exist_ok=True, mode=0o700)
        for arquivo in recusadas:
            os.replace(arquivo, self.pasta / arquivo.name)
        return len(recusadas)
