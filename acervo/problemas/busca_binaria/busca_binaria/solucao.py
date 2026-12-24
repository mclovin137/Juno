def busca_binaria(numeros: list[int], alvo: int) -> int:
    inicio, fim = 0, len(numeros) - 1
    while inicio <= fim:
        meio = (inicio + fim) // 2
        if numeros[meio] == alvo:
            return meio
        if numeros[meio] < alvo:
            inicio = meio + 1
        else:
            fim = meio - 1
    return -1
