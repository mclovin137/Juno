"""Executa a solução fora do processo do Juno, com limite de tempo, e confere os casos."""

import json
import math
import os
import shutil
import subprocess  # nosec B404
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path

LIMITE = 10.0
LIMITE_DA_COMPILACAO = 60.0
EXECUTORES = Path(__file__).parent / "executores"


@dataclass
class Resultado:
    passaram: int = 0
    total: int = 0
    ms: float = 0.0
    falhas: list[str] = field(default_factory=list)

    @property
    def passou(self) -> bool:
        return self.total > 0 and self.passaram == self.total


class Falha(Exception):
    """A solução não chegou ao fim: erro de compilação, tempo esgotado ou saída antecipada."""


class SemFerramenta(Exception):
    """Falta um programa neste computador. Não diz nada sobre a solução."""


def _rodar(comando: list[str], limite: float, etapa: str) -> None:
    ambiente = {c: v for c, v in os.environ.items() if not c.startswith("JUNO_")}
    if not shutil.which(comando[0]):
        raise SemFerramenta(f"{comando[0]} não está instalado neste computador.")
    try:
        processo = subprocess.run(  # nosec B603
            comando, timeout=limite, env=ambiente, stdin=subprocess.DEVNULL, stderr=subprocess.PIPE, text=True
        )
    except subprocess.TimeoutExpired:
        raise Falha(f"{etapa}: passou de {limite:g} segundos. Há um laço infinito?") from None
    if processo.returncode:
        linhas = [x for x in processo.stderr.splitlines() if not x.startswith("Picked up")]
        raise Falha(f"{etapa} falhou:\n" + "\n".join(linhas[-15:]))


def iguais(a: object, b: object, sem_ordem: bool = False) -> bool:
    if isinstance(a, list) and isinstance(b, list):
        if sem_ordem:
            a, b = sorted(a, key=json.dumps), sorted(b, key=json.dumps)
        return len(a) == len(b) and all(iguais(x, y) for x, y in zip(a, b, strict=True))
    if isinstance(a, bool) or isinstance(b, bool):
        return a is b
    if isinstance(a, float) or isinstance(b, float):
        return isinstance(a, int | float) and isinstance(b, int | float) and math.isclose(a, b, abs_tol=1e-9)
    return a == b


def executar(solucao: Path, casos: Path, linguagem: str, limite: float = LIMITE) -> Resultado:
    dados = json.loads(casos.read_text(encoding="utf-8"))
    with tempfile.TemporaryDirectory(prefix="juno-") as pasta:
        saida = Path(pasta) / "saida.json"
        fim = [str(casos), str(saida)]
        if linguagem == "java":
            fontes = [str(EXECUTORES / "Executor.java"), str(solucao)]
            _rodar(["javac", "-encoding", "UTF-8", "-d", pasta, *fontes], LIMITE_DA_COMPILACAO, "A compilação")
            comando = ["java", "-cp", pasta, "Executor", *fim]
        elif linguagem == "typescript":
            comando = ["node", str(EXECUTORES / "executor.mjs"), str(solucao), *fim]
        else:
            comando = [sys.executable, "-I", str(EXECUTORES / "executor.py"), str(solucao), *fim]
        _rodar(comando, limite, "A execução")
        if not saida.exists():
            raise Falha("O programa terminou antes de devolver os resultados.")
        obtido = json.loads(saida.read_text(encoding="utf-8"))
    r = Resultado(total=len(dados["casos"]), ms=obtido["ms"])
    pares = zip(dados["casos"], obtido["resultados"], strict=True)
    for n, (caso, veio) in enumerate(pares, 1):
        if "erro" not in veio and iguais(veio["valor"], caso["saida"], dados.get("comparacao") == "sem_ordem"):
            r.passaram += 1
            continue
        mostrar = [json.dumps(x, ensure_ascii=False)[:200] for x in (caso["entrada"], caso["saida"])]
        recebido = veio.get("erro") or json.dumps(veio["valor"], ensure_ascii=False)[:200]
        r.falhas.append(f"Caso {n}: entrada {mostrar[0]}\n  esperado {mostrar[1]}\n  veio     {recebido}")
    return r
