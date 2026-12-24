"""Os casos precisam reprovar os erros mais comuns. Cada solução aqui está errada de propósito."""

import pytest

from juno.cli import acervo
from juno.cli.executar import executar

ERRADAS = {
    "menor_caminho_em_profundidade": (
        "menor_caminho",
        "python",
        """
def menor_caminho(grade):
    n, m = len(grade), len(grade[0])
    pilha, vistos = [(0, 0, 1)], set()
    while pilha:
        i, j, p = pilha.pop()
        if not (0 <= i < n and 0 <= j < m) or grade[i][j] or (i, j) in vistos:
            continue
        if (i, j) == (n - 1, m - 1):
            return p
        vistos.add((i, j))
        pilha += [(i + 1, j, p + 1), (i, j + 1, p + 1), (i - 1, j, p + 1), (i, j - 1, p + 1)]
    return -1
""",
    ),
    "menor_caminho_so_desce": (
        "menor_caminho",
        "python",
        """
def menor_caminho(grade):
    n, m = len(grade), len(grade[0])
    fila = [(0, 0, 1)]
    for i, j, p in fila:
        if i >= n or j >= m or grade[i][j]:
            continue
        if (i, j) == (n - 1, m - 1):
            return p
        fila += [(i + 1, j, p + 1), (i, j + 1, p + 1)]
    return -1
""",
    ),
    "ilhas_so_direita_e_baixo": (
        "contar_ilhas",
        "python",
        """
def contar_ilhas(grade):
    def apagar(i, j):
        if i < len(grade) and j < len(grade[0]) and grade[i][j]:
            grade[i][j] = 0
            apagar(i + 1, j)
            apagar(i, j + 1)
    total = 0
    for i in range(len(grade)):
        for j in range(len(grade[0])):
            if grade[i][j]:
                total += 1
                apagar(i, j)
    return total
""",
    ),
    "materias_so_olha_se_ha_uma_livre": (
        "ordem_das_materias",
        "python",
        "def ordem_das_materias(n, pares):\n    return len({a for a, _ in pares}) < n\n",
    ),
    "parenteses_desempilha_vazio": (
        "parenteses_validos",
        "python",
        """
def parenteses_validos(texto):
    pares, pilha = {")": "(", "]": "[", "}": "{"}, []
    for c in texto:
        if c not in pares:
            pilha.append(c)
        elif pilha.pop() != pares[c]:
            return False
    return not pilha
""",
    ),
    "anagramas_por_conjunto": (
        "agrupar_anagramas",
        "python",
        """
def agrupar_anagramas(palavras):
    grupos = {}
    for p in palavras:
        grupos.setdefault(frozenset(p), []).append(p)
    return list(grupos.values())
""",
    ),
    "clientes_sem_ordem": (
        "clientes_sem_pedido",
        "sql",
        "SELECT nome FROM cliente c WHERE NOT EXISTS (SELECT 1 FROM pedido p WHERE p.cliente_id = c.id);",
    ),
    "clientes_not_in_com_nulo": (
        "clientes_sem_pedido",
        "sql",
        "SELECT nome FROM cliente WHERE id NOT IN (SELECT cliente_id FROM pedido) ORDER BY nome;",
    ),
    "maiores_sem_nome_na_ordem": (
        "dois_maiores_por_area",
        "sql",
        """
WITH p AS (SELECT *, DENSE_RANK() OVER (PARTITION BY area ORDER BY salario DESC) AS n FROM pessoa)
SELECT area, nome, salario FROM p WHERE n <= 2 ORDER BY area, salario DESC, id;
""",
    ),
    "lotes_em_blocos": (
        "lotes_em_paralelo",
        "typescript",
        """
const esperar = (ms: number) => new Promise((fim) => setTimeout(fim, ms));
export async function lotesEmParalelo(tempos: number[], limite: number) {
  const r: number[] = [], ordem: number[] = [];
  for (let i = 0; i < tempos.length; i += limite)
    await Promise.all(tempos.slice(i, i + limite).map(async (t, j) => {
      await esperar(t); r[i + j] = t * 2; ordem.push(i + j);
    }));
  return [r, ordem];
}
""",
    ),
    "lotes_sem_limite": (
        "lotes_em_paralelo",
        "typescript",
        """
const esperar = (ms: number) => new Promise((fim) => setTimeout(fim, ms));
export async function lotesEmParalelo(tempos: number[], limite: number) {
  const ordem: number[] = [];
  const r = await Promise.all(tempos.map(async (t, i) => { await esperar(t); ordem.push(i); return t * 2; }));
  return [r, ordem];
}
""",
    ),
}


@pytest.mark.parametrize("nome", ERRADAS)
def test_solucao_errada_e_reprovada(nome, tmp_path):
    problema, linguagem, codigo = ERRADAS[nome]
    arquivo = tmp_path / acervo.ARQUIVO[linguagem]
    arquivo.write_text(codigo, encoding="utf-8")
    assert not executar(arquivo, acervo.problemas()[problema].casos, linguagem).passou
