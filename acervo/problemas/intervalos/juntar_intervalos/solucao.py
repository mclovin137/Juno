def juntar_intervalos(intervalos: list[list[int]]) -> list[list[int]]:
    juntos = []
    for inicio, fim in sorted(intervalos):
        if juntos and inicio <= juntos[-1][1]:
            juntos[-1][1] = max(juntos[-1][1], fim)
        else:
            juntos.append([inicio, fim])
    return juntos
