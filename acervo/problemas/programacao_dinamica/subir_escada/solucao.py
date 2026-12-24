def subir_escada(degraus: int) -> int:
    anterior, atual = 1, 1
    for _ in range(degraus - 1):
        anterior, atual = atual, anterior + atual
    return atual
