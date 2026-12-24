def dias_ate_esquentar(temperaturas: list[int]) -> list[int]:
    espera, pilha = [0] * len(temperaturas), []
    for dia, t in enumerate(temperaturas):
        while pilha and temperaturas[pilha[-1]] < t:
            anterior = pilha.pop()
            espera[anterior] = dia - anterior
        pilha.append(dia)
    return espera
