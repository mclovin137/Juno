def contar_ilhas(grade: list[list[int]]) -> int:
    ilhas = 0
    for i in range(len(grade)):
        for j in range(len(grade[0])):
            if grade[i][j] != 1:
                continue
            ilhas += 1
            grade[i][j] = 0
            pilha = [(i, j)]
            while pilha:
                a, b = pilha.pop()
                for x, y in ((a + 1, b), (a - 1, b), (a, b + 1), (a, b - 1)):
                    if 0 <= x < len(grade) and 0 <= y < len(grade[0]) and grade[x][y] == 1:
                        grade[x][y] = 0
                        pilha.append((x, y))
    return ilhas
