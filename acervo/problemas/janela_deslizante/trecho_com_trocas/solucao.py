def trecho_com_trocas(texto: str, k: int) -> int:
    contagem, inicio, frequente = {}, 0, 0
    for fim, c in enumerate(texto):
        contagem[c] = contagem.get(c, 0) + 1
        frequente = max(frequente, contagem[c])
        if fim - inicio + 1 - frequente > k:
            contagem[texto[inicio]] -= 1
            inicio += 1
    return len(texto) - inicio
