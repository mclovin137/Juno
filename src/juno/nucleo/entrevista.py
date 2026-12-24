"""Avaliação de histórias STAR, sorteio e resumo do simulado."""

import re
from collections.abc import Mapping, Sequence
from random import Random

ROTULOS = {"situacao": "Situação", "tarefa": "Tarefa", "acao": "Ação", "resultado": "Resultado"}
CAMPOS = tuple(ROTULOS)
MINIMO = 20
RELATIVO = re.compile(r"\d\s*(%|x\b|vezes)|\bde \d+\S* para \d+|metade|dobr", re.I)
PERGUNTAS_NO_SIMULADO = 5
PERGUNTAS_NA_CONVERSA = 3
INICIO_DO_ENCERRAMENTO = 20


def avaliar_star(historia: Mapping[str, str]) -> tuple[str, list[str]]:
    """Devolve o estado (pronta ou rascunho) e o que falta ou merece atenção."""
    faltas = [
        f"{ROTULOS[c]}: escreva pelo menos {MINIMO} caracteres." for c in CAMPOS if len(historia[c].strip()) < MINIMO
    ]
    if not re.search(r"\d", historia["resultado"]):
        faltas.append("O resultado precisa de um número real.")
    if not historia["evidencia"].strip():
        faltas.append("Falta a evidência: onde o número pode ser conferido.")
    estado = "rascunho" if faltas else "pronta"
    if re.search(r"\d", historia["resultado"]) and not RELATIVO.search(historia["resultado"]):
        faltas.append("Prefira número relativo; volume absoluto pode ser sigiloso.")
    if re.search(r"\b(a gente|nós|fizemos|criamos)\b", historia["acao"], re.I):
        faltas.append("Na ação, diga o que você fez, não o que o time fez.")
    return estado, faltas


def roteirizar(cartoes: Sequence[Mapping], semente: str, com_perguntas: bool, itens: Sequence[str] = ()) -> list[str]:
    """A conversa segue a ordem do roteiro. A técnica leva 3 perguntas sorteadas antes do encerramento."""
    fixas = sorted((c for c in cartoes if c["ordem"]), key=lambda c: c["ordem"])
    if not com_perguntas:
        return [c["id"] for c in fixas]
    perguntas = [c for c in cartoes if c["tipo"] == "pergunta"]
    sorteadas = sortear(perguntas, semente, itens)[:PERGUNTAS_NA_CONVERSA]
    abertura = [c["id"] for c in fixas if c["ordem"] < INICIO_DO_ENCERRAMENTO]
    return abertura + sorteadas + [c["id"] for c in fixas if c["ordem"] >= INICIO_DO_ENCERRAMENTO]


def sortear(cartoes: Sequence[Mapping], semente: str, itens: Sequence[str] = ()) -> list[str]:
    """Um problema, cinco perguntas (da vaga, se houver) e uma comportamental."""
    sorteio = Random(semente)  # nosec B311

    def tirar(tipo: str, quantos: int) -> list[str]:
        ids = sorted(c["id"] for c in cartoes if c["tipo"] == tipo)
        do_foco = sorted(c["id"] for c in cartoes if c["tipo"] == tipo and c["item_id"] in itens)
        escolha = sorteio.sample(do_foco, min(quantos, len(do_foco)))
        outros = [i for i in ids if i not in escolha]
        return escolha + sorteio.sample(outros, min(quantos - len(escolha), len(outros)))

    return tirar("problema", 1) + tirar("pergunta", PERGUNTAS_NO_SIMULADO) + tirar("comportamental", 1)


def resumir(previstos: Sequence[str], tentativas: Sequence[Mapping]) -> dict:
    """Usa a última tentativa de cada cartão; o que faltou conta como nota zero."""
    ultimas = {t["cartao_id"]: t for t in tentativas if t["cartao_id"] in previstos}
    notas = [ultimas[c]["nota"] if c in ultimas else 0 for c in previstos]
    return {
        "respondidos": len(ultimas),
        "total": len(previstos),
        "media": round(sum(notas) / len(notas), 1) if notas else 0.0,
        "minutos": round(sum(t["minutos"] for t in ultimas.values()), 1),
        "fracos": [c for c, n in zip(previstos, notas, strict=True) if n < 3],
    }
