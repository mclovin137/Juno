"""SM-2 e regra da nota. Funções puras: a data sempre chega por parâmetro."""

from collections.abc import Iterable, Sequence
from dataclasses import dataclass, replace
from datetime import date, timedelta

NOTA_MAXIMA_COM_FALHA = 2


@dataclass(frozen=True)
class Tentativa:
    tipo: str  # pergunta, relembrar ou resolver
    nota: int
    dia: date
    linguagem: str | None = None
    passou: bool | None = None


@dataclass(frozen=True)
class Agenda:
    repeticoes: int = 0
    intervalo: int = 0
    facilidade: float = 2.5
    proxima: date | None = None
    proxima_linguagem: str | None = None


def limitar_nota(nota: int, passou: bool | None) -> int:
    """Teste que falha limita a nota a 2; pergunta não tem teste (passou=None)."""
    if not 0 <= nota <= 5:
        raise ValueError("a nota vai de 0 a 5")
    return min(nota, NOTA_MAXIMA_COM_FALHA) if passou is False else nota


def revisar(agenda: Agenda, nota: int, dia: date) -> Agenda:
    if nota < 3:
        repeticoes, intervalo, facilidade = 0, 1, agenda.facilidade
    else:
        repeticoes = agenda.repeticoes + 1
        # int(x + 0,5) arredonda para o mais próximo; round() levaria 2,5 para 2.
        longo = int(agenda.intervalo * agenda.facilidade + 0.5)
        intervalo = {1: 1, 2: 6}.get(repeticoes, longo)
        ajuste = 0.1 - (5 - nota) * (0.08 + (5 - nota) * 0.02)
        facilidade = max(1.3, round(agenda.facilidade + ajuste, 4))
    proxima = dia + timedelta(days=intervalo)
    return replace(
        agenda,
        repeticoes=repeticoes,
        intervalo=intervalo,
        facilidade=facilidade,
        proxima=proxima,
    )


def refazer(tentativas: Iterable[Tentativa], linguagens: Sequence[str] = ()) -> tuple[Agenda, list[bool]]:
    """Refaz a agenda desde o início e diz quais tentativas a moveram.

    Só move quem foi feito no vencimento ou depois; a antecipada fica no histórico.
    A linguagem alterna quando o problema é resolvido com todos os casos passando.
    """
    agenda = Agenda(proxima_linguagem=linguagens[0] if linguagens else None)
    moveram = []
    for t in tentativas:
        no_vencimento = agenda.proxima is None or t.dia >= agenda.proxima
        if no_vencimento:
            agenda = revisar(agenda, limitar_nota(t.nota, t.passou), t.dia)
        if t.tipo == "resolver" and t.passou and t.linguagem in linguagens:
            seguinte = (linguagens.index(t.linguagem) + 1) % len(linguagens)
            agenda = replace(agenda, proxima_linguagem=linguagens[seguinte])
        moveram.append(no_vencimento)
    return agenda, moveram
