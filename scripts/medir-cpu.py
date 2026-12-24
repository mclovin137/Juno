"""Mede a CPU por requisição no Worker publicado e compara com o limite grátis de 10 ms.

Uso: python scripts/medir-cpu.py https://juno.<conta>.workers.dev   (pede o token; exige wrangler autenticado)
"""

import getpass
import json
import subprocess
import sys
import tempfile
import time
import urllib.request

LIMITE_MS = 10
CAMINHOS = ("/", "/cartao/java-1", "/progresso", "/historias", "/estudar?busca=a", "/api/hoje")


def eventos(texto: str) -> list[dict]:
    """O tail escreve objetos JSON formatados, um atrás do outro."""
    leitor, lista, i = json.JSONDecoder(), [], texto.find("{")
    while i >= 0:
        try:
            evento, fim = leitor.raw_decode(texto, i)
        except json.JSONDecodeError:
            break
        lista.append(evento)
        i = texto.find("{", fim)
    return lista


def main(url: str) -> int:
    if not url.startswith("https://"):
        raise SystemExit("Use o endereço https do Worker.")
    token = getpass.getpass("Token: ")
    comando = ["uv", "run", "--group", "worker", "pywrangler", "tail", "--format", "json"]
    # Vai para arquivo: um pipe cheio pararia o tail no meio da medição.
    registro = tempfile.TemporaryFile("w+", encoding="utf-8")
    tail = subprocess.Popen(comando, stdout=registro)
    time.sleep(10)
    for _ in range(20):
        for caminho in CAMINHOS:
            pedido = urllib.request.Request(url + caminho, headers={"Authorization": f"Bearer {token}"})
            urllib.request.urlopen(pedido, timeout=30).read()
    time.sleep(5)
    tail.terminate()
    tail.wait(timeout=30)
    registro.seek(0)
    lista = eventos(registro.read())
    tempos = sorted(e["cpuTime"] for e in lista if "cpuTime" in e)
    if not tempos:
        raise SystemExit("O tail não trouxe eventos. Rode de novo.")
    cortadas = sum(e.get("outcome") == "exceededCpu" for e in lista)
    p95 = tempos[int(len(tempos) * 0.95) - 1]
    print(f"{len(tempos)} pedidos: p50 {tempos[len(tempos) // 2]} ms, p95 {p95} ms, máximo {tempos[-1]} ms")
    print(f"Interrompidos por CPU: {cortadas}")
    return int(cortadas > 0 or p95 > LIMITE_MS)


if __name__ == "__main__":
    sys.exit(main(sys.argv[1].rstrip("/")))
