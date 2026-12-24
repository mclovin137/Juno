"""Texto para busca: sem acento, em minúsculas e com um espaço só."""

import unicodedata


def simplificar(texto: str) -> str:
    base = unicodedata.normalize("NFKD", texto.casefold())
    return " ".join("".join(c for c in base if not unicodedata.combining(c)).split())
