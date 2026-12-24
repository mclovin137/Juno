def ordem_das_materias(n: int, pares: list[list[int]]) -> bool:
    seguintes = [[] for _ in range(n)]
    pendentes = [0] * n
    for materia, antes in pares:
        seguintes[antes].append(materia)
        pendentes[materia] += 1
    fila = [m for m in range(n) if pendentes[m] == 0]
    for feita in fila:
        for m in seguintes[feita]:
            pendentes[m] -= 1
            if pendentes[m] == 0:
                fila.append(m)
    return len(fila) == n
