def agrupar_anagramas(palavras: list[str]) -> list[list[str]]:
    grupos = {}
    for palavra in palavras:
        grupos.setdefault("".join(sorted(palavra)), []).append(palavra)
    return list(grupos.values())
