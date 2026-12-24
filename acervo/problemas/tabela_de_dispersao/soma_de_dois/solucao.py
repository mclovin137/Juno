def soma_de_dois(numeros: list[int], alvo: int) -> list[int]:
    vistos = {}
    for i, n in enumerate(numeros):
        if alvo - n in vistos:
            return [vistos[alvo - n], i]
        vistos[n] = i
    return []
