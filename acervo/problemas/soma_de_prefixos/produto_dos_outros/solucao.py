def produto_dos_outros(numeros: list[int]) -> list[int]:
    produto, acumulado = [], 1
    for n in numeros:
        produto.append(acumulado)
        acumulado *= n
    acumulado = 1
    for i in range(len(numeros) - 1, -1, -1):
        produto[i] *= acumulado
        acumulado *= numeros[i]
    return produto
