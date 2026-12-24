def maior_recipiente(alturas: list[int]) -> int:
    i, j, maior = 0, len(alturas) - 1, 0
    while i < j:
        maior = max(maior, (j - i) * min(alturas[i], alturas[j]))
        if alturas[i] < alturas[j]:
            i += 1
        else:
            j -= 1
    return maior
