def busca_em_lista_girada(numeros: list[int], alvo: int) -> int:
    inicio, fim = 0, len(numeros) - 1
    while inicio <= fim:
        meio = (inicio + fim) // 2
        if numeros[meio] == alvo:
            return meio
        if numeros[inicio] <= numeros[meio]:
            na_esquerda = numeros[inicio] <= alvo < numeros[meio]
        else:
            na_esquerda = not numeros[meio] < alvo <= numeros[fim]
        if na_esquerda:
            fim = meio - 1
        else:
            inicio = meio + 1
    return -1
