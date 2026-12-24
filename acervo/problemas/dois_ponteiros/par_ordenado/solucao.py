def par_ordenado(numeros: list[int], alvo: int) -> list[int]:
    i, j = 0, len(numeros) - 1
    while i < j:
        soma = numeros[i] + numeros[j]
        if soma == alvo:
            return [i + 1, j + 1]
        if soma < alvo:
            i += 1
        else:
            j -= 1
    return []
