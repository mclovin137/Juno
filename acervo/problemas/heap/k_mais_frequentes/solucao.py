import heapq
from collections import Counter


def k_mais_frequentes(numeros: list[int], k: int) -> list[int]:
    contagem = Counter(numeros)
    return heapq.nlargest(k, contagem, key=contagem.get)
