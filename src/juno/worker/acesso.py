"""Login: um token aleatório de 256 bits, guardado só como SHA-256.

A linha de comando manda o token no cabeçalho. O navegador troca o token por um cookie assinado,
que expira. Sem o hash configurado, nada é servido.
"""

import hashlib
import hmac
import time

from fastapi import HTTPException, Request

DURACAO = 30 * 24 * 3600


def resumo(token: str) -> str:
    return hashlib.sha256(token.encode()).hexdigest()


def confere(token: str, hash_guardado: str) -> bool:
    return hmac.compare_digest(resumo(token), hash_guardado)


def nome_do_cookie(hash_guardado: str) -> str:
    """Um nome por token: o Juno local e a demonstração não derrubam a sessão um do outro."""
    return f"juno-{hash_guardado[:8]}"


def _assinar(expira: str, hash_guardado: str) -> str:
    return hmac.new(hash_guardado.encode(), f"sessao:{expira}".encode(), "sha256").hexdigest()


def criar_sessao(hash_guardado: str) -> str:
    expira = str(int(time.time()) + DURACAO)
    return f"{expira}.{_assinar(expira, hash_guardado)}"


def sessao_valida(valor: str, hash_guardado: str) -> bool:
    expira, _, assinatura = valor.partition(".")
    esperada = _assinar(expira, hash_guardado)
    if not hmac.compare_digest(assinatura.encode(), esperada.encode()):
        return False
    return int(expira) > time.time()


def mesma_origem(request: Request) -> bool:
    """O navegador manda Origin em todo POST; precisa ser o próprio Juno."""
    origem = request.headers.get("origin", "")
    return origem.partition("://")[2] == request.headers.get("host")


def identificado(request: Request) -> bool:
    """Token ou sessão válidos. Não confere a origem: isso é de exigir_login."""
    esquema, _, token = request.headers.get("authorization", "").partition(" ")
    if esquema.lower() == "bearer" and confere(token, request.state.hash):
        return True
    return sessao_valida(request.cookies.get(nome_do_cookie(request.state.hash), ""), request.state.hash)


def exigir_login(request: Request) -> None:
    hash_guardado = request.state.hash
    esquema, _, token = request.headers.get("authorization", "").partition(" ")
    if esquema.lower() == "bearer" and confere(token, hash_guardado):
        return
    if sessao_valida(request.cookies.get(nome_do_cookie(hash_guardado), ""), hash_guardado):
        if request.method == "GET" or mesma_origem(request):
            return
        raise HTTPException(403, "origem diferente")
    if request.url.path.startswith("/api/"):
        raise HTTPException(401, "token ausente ou inválido")
    raise HTTPException(303, headers={"Location": "/entrar"})
