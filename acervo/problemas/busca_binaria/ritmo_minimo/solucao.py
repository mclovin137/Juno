def ritmo_minimo(pilhas: list[int], h: int) -> int:
    inicio, fim = 1, max(pilhas)
    while inicio < fim:
        ritmo = (inicio + fim) // 2
        if sum((p + ritmo - 1) // ritmo for p in pilhas) <= h:
            fim = ritmo
        else:
            inicio = ritmo + 1
    return inicio
