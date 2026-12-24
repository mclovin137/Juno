def subconjuntos(numeros: list[int]) -> list[list[int]]:
    todos, escolha = [], []

    def seguir(i):
        if i == len(numeros):
            todos.append(escolha[:])
            return
        seguir(i + 1)
        escolha.append(numeros[i])
        seguir(i + 1)
        escolha.pop()

    seguir(0)
    return todos
