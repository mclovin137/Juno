import heapq


def juntar_listas(listas: list[list[int]]) -> list[int]:
    proximos = [(lista[0], i, 0) for i, lista in enumerate(listas) if lista]
    heapq.heapify(proximos)
    juntas = []
    while proximos:
        valor, i, j = heapq.heappop(proximos)
        juntas.append(valor)
        if j + 1 < len(listas[i]):
            heapq.heappush(proximos, (listas[i][j + 1], i, j + 1))
    return juntas
