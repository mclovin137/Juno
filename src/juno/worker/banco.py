"""Acesso ao banco: o mesmo SQL no D1 (nuvem) e no SQLite (computador e testes).

Todo valor entra num único parâmetro JSON (?1) e é lido com ?1 ->> 'campo'. Isso evita SQL
montado com dados, o limite de parâmetros do D1 e a conversão de None entre Python e JavaScript.
"""

import json
import sqlite3
from pathlib import Path
from typing import Any, Protocol

Comando = tuple[str, Any]


class Conflito(Exception):
    """O banco recusou a gravação: chave repetida ou referência ausente."""


class Banco(Protocol):
    async def ler(self, sql: str, dados: Any = None) -> list[dict]: ...
    async def gravar(self, *comandos: Comando) -> None: ...


class BancoLocal:
    def __init__(self, caminho: Path | str, migracoes: Path):
        self.conexao = sqlite3.connect(caminho, check_same_thread=False)
        self.conexao.row_factory = sqlite3.Row
        self.conexao.execute("PRAGMA foreign_keys = ON")
        versao = self.conexao.execute("PRAGMA user_version").fetchone()[0]
        for i, arquivo in enumerate(sorted(migracoes.glob("*.sql"))[versao:], versao + 1):
            sql = arquivo.read_text(encoding="utf-8")
            self.conexao.executescript(f"BEGIN; {sql} PRAGMA user_version = {i}; COMMIT;")

    async def ler(self, sql: str, dados: Any = None) -> list[dict]:
        cursor = self.conexao.execute(sql, (json.dumps(dados),) if "?1" in sql else ())
        return [dict(linha) for linha in cursor]

    async def gravar(self, *comandos: Comando) -> None:
        try:
            with self.conexao:
                for sql, dados in comandos:
                    self.conexao.execute(sql, (json.dumps(dados),))
        except sqlite3.IntegrityError as erro:
            raise Conflito(str(erro)) from erro


class BancoD1:
    """Adaptador do binding D1. O batch do D1 é transacional, como o gravar local."""

    def __init__(self, d1: Any):
        self.d1 = d1

    def _preparar(self, sql: str, dados: Any) -> Any:
        comando = self.d1.prepare(sql)
        return comando.bind(json.dumps(dados)) if "?1" in sql else comando

    async def ler(self, sql: str, dados: Any = None) -> list[dict]:
        import js  # só existe dentro do Worker

        resposta = await self._preparar(sql, dados).all()
        return json.loads(js.JSON.stringify(resposta.results))

    async def gravar(self, *comandos: Comando) -> None:
        from pyodide.ffi import to_js

        try:
            await self.d1.batch(to_js([self._preparar(*c) for c in comandos]))
        except Exception as erro:
            if "constraint" in str(erro).lower():
                raise Conflito(str(erro)) from erro
            raise
