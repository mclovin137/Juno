def soma_do_trecho(numeros: list[int], k: int) -> int:
    vistas, soma, trechos = {0: 1}, 0, 0
    for n in numeros:
        soma += n
        trechos += vistas.get(soma - k, 0)
        vistas[soma] = vistas.get(soma, 0) + 1
    return trechos
