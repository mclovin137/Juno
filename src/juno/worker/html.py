"""HTML gerado no servidor. Todo texto é escapado; só h() produz marcação."""

from html import escape

VAZIAS = {"input", "meta", "link", "br"}


class Marcacao(str):
    """Texto que já é HTML seguro."""


def h(nome: str, *filhos: object, **atributos: object) -> Marcacao:
    """h("p", "olá", class_="x"). Atributo None ou False some; True vira atributo sem valor."""
    abertura = nome
    for chave, valor in atributos.items():
        if valor is None or valor is False:
            continue
        chave = chave.rstrip("_").replace("_", "-")
        abertura += f" {chave}" if valor is True else f' {chave}="{escape(str(valor))}"'
    if nome in VAZIAS:
        return Marcacao(f"<{abertura}>")
    return Marcacao(f"<{abertura}>{juntar(filhos)}</{nome}>")


def juntar(filhos: object) -> Marcacao:
    if isinstance(filhos, Marcacao):
        return filhos
    if isinstance(filhos, list | tuple):
        return Marcacao("".join(juntar(f) for f in filhos))
    return Marcacao("" if filhos is None or filhos is False else escape(str(filhos)))
