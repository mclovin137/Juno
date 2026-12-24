from collections import deque


def menor_caminho(grade: list[list[int]]) -> int:
    n, m = len(grade), len(grade[0])
    if grade[0][0] == 1:
        return -1
    grade[0][0] = 1
    fila = deque([(0, 0, 1)])
    while fila:
        i, j, passos = fila.popleft()
        if (i, j) == (n - 1, m - 1):
            return passos
        for x, y in ((i + 1, j), (i - 1, j), (i, j + 1), (i, j - 1)):
            if 0 <= x < n and 0 <= y < m and grade[x][y] == 0:
                grade[x][y] = 1
                fila.append((x, y, passos + 1))
    return -1
