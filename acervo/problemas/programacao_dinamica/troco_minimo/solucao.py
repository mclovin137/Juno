def troco_minimo(moedas: list[int], total: int) -> int:
    impossivel = total + 1
    menor = [0] + [impossivel] * total
    for v in range(1, total + 1):
        for m in moedas:
            if m <= v:
                menor[v] = min(menor[v], menor[v - m] + 1)
    return -1 if menor[total] == impossivel else menor[total]
