def maior_substring(texto: str) -> int:
    ultima, inicio, maior = {}, 0, 0
    for i, c in enumerate(texto):
        if ultima.get(c, -1) >= inicio:
            inicio = ultima[c] + 1
        ultima[c] = i
        maior = max(maior, i - inicio + 1)
    return maior
