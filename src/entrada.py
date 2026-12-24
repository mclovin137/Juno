"""Entrada do Cloudflare Worker (Python Workers)."""

from fastapi import Request
from workers import asgi

from juno.worker.app import Ambiente, criar_app
from juno.worker.banco import BancoD1


def ambiente(request: Request) -> Ambiente:
    env = request.scope["env"]
    segredo = getattr(env, "JUNO_TOKEN_HASH", None)
    return Ambiente(BancoD1(env.DB), str(segredo or ""), int(env.JUNO_FUSO))


Default = asgi.entrypoint(criar_app(ambiente))
