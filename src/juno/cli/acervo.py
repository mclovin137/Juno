"""Lê o acervo do disco e o transforma nos cartões que o Worker recebe."""

import hashlib
import json
import tomllib
from dataclasses import dataclass
from pathlib import Path

from juno.nucleo.texto import simplificar

RAIZ = Path(__file__).resolve().parents[3]
ACERVO = RAIZ / "acervo"
ARQUIVO = {"python": "solucao.py", "java": "Solucao.java", "sql": "solucao.sql", "typescript": "solucao.ts"}


@dataclass(frozen=True)
class Problema:
    pasta: Path
    dados: dict

    @property
    def id(self) -> str:
        return self.pasta.name

    @property
    def linguagens(self) -> list[str]:
        return list(self.dados["modelos"])

    @property
    def casos(self) -> Path:
        return self.pasta / "casos.json"

    def solucao(self, linguagem: str) -> Path:
        return self.pasta / ARQUIVO[linguagem]


def _toml(caminho: Path) -> dict:
    return tomllib.loads(caminho.read_text(encoding="utf-8"))


def problemas() -> dict[str, Problema]:
    pastas = sorted(p.parent for p in ACERVO.glob("problemas/*/*/problema.toml"))
    return {p.name: Problema(p, _toml(p / "problema.toml")) for p in pastas}


def itens(pessoal: bool = True) -> list[dict]:
    """O nível de uso é pessoal: perfil.local.toml fica fora do Git e completa o perfil."""
    local = ACERVO / "perfil.local.toml"
    niveis = _toml(local) if pessoal and local.exists() else {}
    return [
        {
            **item,
            "trilha": trilha["nome"],
            "ordem": trilha["ordem"],
            "nivel_prova": niveis.get(item["id"], "a_confirmar"),
        }
        for trilha in _toml(ACERVO / "perfil.toml")["trilha"]
        for item in trilha["item"]
    ]


def _cartao(id: str, tipo: str, item: str | None, posicao: int, conteudo: dict) -> dict:
    texto = json.dumps(conteudo, ensure_ascii=False, sort_keys=True)
    versao = hashlib.sha256(f"{item}{posicao}{texto}".encode()).hexdigest()[:12]
    base = {"id": id, "tipo": tipo, "item_id": item, "posicao": posicao}
    return {**base, "versao": versao, "conteudo": texto}


def cartoes(pessoal: bool = True) -> list[dict]:
    """As respostas pessoais ficam fora do Git e aparecem antes da resposta-modelo."""
    local = ACERVO / "respostas.local.toml"
    minhas = _toml(local) if pessoal and local.exists() else {}

    def questao(id: str, tipo: str, item: str | None, n: int, p: dict) -> dict:
        p = p | ({"minha": minhas[id]} if id in minhas else {})
        # Pronto para a busca: normalizar tudo a cada consulta gastaria a CPU do Worker.
        lido = [p[c] for c in ("titulo", "enunciado", "trecho", "minha", "resposta") if c in p]
        return _cartao(id, tipo, item, n, p | {"busca": simplificar(" ".join([*lido, *p.get("pontos", ())]))})

    lista = []
    for arquivo in sorted(ACERVO.glob("perguntas/*/*.toml")):
        dados = _toml(arquivo)
        for n, p in enumerate(dados["pergunta"], 1):
            lista.append(questao(f"{dados['item']}-{n}", "pergunta", dados["item"], n, p))
    for arquivo, prefixo in (("comportamentais.toml", "comportamental"), ("entrevista.toml", "entrevista")):
        for n, p in enumerate(_toml(ACERVO / arquivo)["pergunta"], 1):
            lista.append(questao(f"{prefixo}-{n}", "comportamental", None, n, p))
    for p in problemas().values():
        conteudo = {c: p.dados[c] for c in ("titulo", "padrao", "dificuldade", "abordagem", "complexidade")}
        conteudo |= {
            "link": p.dados.get("link", ""),
            "enunciado": (p.pasta / "enunciado.md").read_text(encoding="utf-8").strip(),
            "linguagens": p.linguagens,
        }
        if "python" in p.linguagens:
            conteudo |= {"casos": p.casos.read_text(encoding="utf-8"), "modelo_python": p.dados["modelos"]["python"]}
        lista.append(_cartao(p.id, "problema", p.dados.get("item"), p.dados["posicao"], conteudo))
    return lista
