def parenteses_validos(texto: str) -> bool:
    pares = {")": "(", "]": "[", "}": "{"}
    pilha = []
    for c in texto:
        if c not in pares:
            pilha.append(c)
        elif not pilha or pilha.pop() != pares[c]:
            return False
    return not pilha
