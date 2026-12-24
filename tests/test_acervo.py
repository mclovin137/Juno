"""O acervo inteiro: toda solução passa nos casos, e todo item tem perguntas."""

import re

import pytest

from juno.cli import acervo
from juno.cli.executar import Falha, executar

PROBLEMAS = acervo.problemas()
SOLUCOES = [(p, linguagem) for p in PROBLEMAS.values() for linguagem in p.linguagens]


@pytest.mark.parametrize(("problema", "linguagem"), SOLUCOES, ids=lambda x: getattr(x, "id", x))
def test_solucao_passa_nos_casos(problema, linguagem):
    r = executar(problema.solucao(linguagem), problema.casos, linguagem)
    assert r.passou, r.falhas


@pytest.mark.parametrize(("problema", "linguagem"), SOLUCOES, ids=lambda x: getattr(x, "id", x))
def test_modelo_inicial_compila_e_nao_passa(problema, linguagem, tmp_path):
    modelo = tmp_path / acervo.ARQUIVO[linguagem]
    modelo.write_text(problema.dados["modelos"][linguagem], encoding="utf-8")
    try:
        assert not executar(modelo, problema.casos, linguagem).passou
    except Falha as falha:
        pytest.fail(str(falha))


def test_algoritmos_existem_nas_duas_linguagens():
    algoritmos = [p for p in PROBLEMAS.values() if p.linguagens == ["java", "python"]]
    assert len(algoritmos) == 24
    assert sorted(p.dados["posicao"] for p in PROBLEMAS.values()) == list(range(1, len(PROBLEMAS) + 1))


def test_perfil_tem_42_itens_com_ao_menos_3_perguntas():
    itens, cartoes = acervo.itens(), acervo.cartoes()
    assert len(itens) == len({i["id"] for i in itens}) == 42
    for item in itens:
        assert sum(c["tipo"] == "pergunta" and c["item_id"] == item["id"] for c in cartoes) >= 3, item["id"]
    conhecidos = {i["id"] for i in itens} | {None}
    assert {c["item_id"] for c in cartoes} <= conhecidos


def test_ids_e_textos_do_acervo():
    cartoes = acervo.cartoes()
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", c["id"]) for c in cartoes)
    assert len({c["id"] for c in cartoes}) == len(cartoes)
    titulos = [c["conteudo"] for c in cartoes]
    assert len(set(titulos)) == len(titulos)
