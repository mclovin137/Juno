"""Montagem do dia: o que cabe no tempo, com vencidos antes de novos."""

from collections.abc import Collection, Iterable
from dataclasses import dataclass
from datetime import date

MINUTOS = {"pergunta": 3, "relembrar": 5, "resolver": 35}
LONGA = 20
NOVAS_POR_DIA = 5
DIAS_DE_CODIGO = (0, 2, 4)  # segunda, quarta e sexta


def dia_de_desenho(dia: date) -> bool:
    """Uma sexta a cada quatro: sem ela, quem só treina em dia de código nunca veria um desenho."""
    return dia.weekday() == 4 and dia.toordinal() // 7 % 4 == 0


@dataclass(frozen=True)
class Cartao:
    id: str
    tipo: str  # pergunta ou problema
    ordem: int  # ordem da trilha; o foco de uma vaga entra como 0
    posicao: int
    proxima: date | None = None
    minutos: int = MINUTOS["pergunta"]  # só para pergunta: desenho de sistema leva 20


@dataclass(frozen=True)
class Atividade:
    cartao: str
    tipo: str
    nova: bool
    minutos: int


def montar(
    cartoes: Iterable[Cartao],
    hoje: date,
    minutos: int,
    feitas: Collection[Atividade] = (),
    dias_de_codigo: Collection[int] = DIAS_DE_CODIGO,
) -> list[Atividade]:
    resto = minutos - sum(f.minutos for f in feitas)
    novas = NOVAS_POR_DIA - sum(f.nova and f.tipo == "pergunta" for f in feitas)
    cartoes = list(cartoes)
    vencidos = sorted(
        (c for c in cartoes if c.proxima and c.proxima <= hoje),
        key=lambda c: (c.proxima, c.ordem, c.posicao, c.id),
    )
    novos = sorted(
        (c for c in cartoes if c.proxima is None),
        key=lambda c: (c.ordem, c.posicao, c.id),
    )
    dia: list[Atividade] = []
    longa = any(f.minutos >= LONGA for f in feitas)

    def incluir(cartao: Cartao, tipo: str) -> None:
        nonlocal resto, longa
        minutos = cartao.minutos if tipo == "pergunta" else MINUTOS[tipo]
        # No máximo uma atividade longa por dia: um problema ou um desenho.
        if minutos > resto or (longa and minutos >= LONGA):
            return
        dia.append(Atividade(cartao.id, tipo, cartao.proxima is None, minutos))
        resto -= minutos
        longa = longa or minutos >= LONGA

    resolveu = any(f.tipo == "resolver" for f in feitas)
    problema = next((c for c in vencidos + novos if c.tipo == "problema"), None)
    if dia_de_desenho(hoje):
        desenho = next((c for c in vencidos + novos if c.tipo == "pergunta" and c.minutos >= LONGA), None)
        if desenho and (desenho.proxima or novas > 0):
            incluir(desenho, "pergunta")
    if hoje.weekday() in dias_de_codigo and problema and not resolveu:
        incluir(problema, "resolver")
    escolhidos = {a.cartao for a in dia}
    for c in vencidos:
        if c.id not in escolhidos:
            incluir(c, "pergunta" if c.tipo == "pergunta" else "relembrar")
    for c in novos:
        if (
            c.tipo == "pergunta"
            and c.id not in escolhidos
            and sum(a.nova and a.tipo == "pergunta" for a in dia) < novas
        ):
            incluir(c, "pergunta")
    return dia
