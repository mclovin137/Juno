"""Liga o BancoD1 de produção a um D1 local, no lugar do runtime da Cloudflare."""

import json
import sys
from types import SimpleNamespace

import httpx

from juno.worker.banco import BancoD1
from juno.worker.servico import TABELAS


class Preparado:
    def __init__(self, d1, sql, dados=None):
        self.d1, self.sql, self.dados = d1, sql, dados

    def bind(self, dados):
        return Preparado(self.d1, self.sql, dados)

    async def all(self):
        return SimpleNamespace(results=self.d1.pedir(ler=[self.sql, self.dados]))


class D1Local:
    def __init__(self, url):
        self.http = httpx.Client(base_url=url, trust_env=False)

    def pedir(self, **corpo):
        r = self.http.post("/", json=corpo)
        if r.status_code != 200:
            raise RuntimeError(r.text)
        return r.json()

    def prepare(self, sql):
        return Preparado(self, sql)

    async def batch(self, comandos):
        return self.pedir(lote=[[c.sql, c.dados] for c in comandos])


def banco_d1(url):
    sys.modules["js"] = SimpleNamespace(JSON=SimpleNamespace(stringify=json.dumps))
    sys.modules["pyodide"] = SimpleNamespace()
    sys.modules["pyodide.ffi"] = SimpleNamespace(to_js=lambda x: x)
    d1 = D1Local(url)
    d1.pedir(lote=[[f"DELETE FROM {t}", None] for t in reversed([*TABELAS, "agenda"])])
    return BancoD1(d1)
