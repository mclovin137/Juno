def subsequencia_comum(a: str, b: str) -> int:
    linha = [0] * (len(b) + 1)
    for letra in a:
        diagonal = 0
        for j, outra in enumerate(b, 1):
            acima = linha[j]
            linha[j] = diagonal + 1 if letra == outra else max(acima, linha[j - 1])
            diagonal = acima
    return linha[-1]
