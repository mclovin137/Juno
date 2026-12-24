import heapq


def salas_de_reuniao(reunioes: list[list[int]]) -> int:
    fins = []
    for inicio, fim in sorted(reunioes):
        if fins and fins[0] <= inicio:
            heapq.heapreplace(fins, fim)
        else:
            heapq.heappush(fins, fim)
    return len(fins)
