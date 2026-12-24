"""O acervo inteiro: toda solução passa nos casos, e todo item tem perguntas."""

import json
import re
import shutil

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
    assert len({i["id"] for i in itens}) == len(itens)
    do_perfil = [i for i in itens if i["ordem"] < 5]
    assert len(do_perfil) == 42 and [i["id"] for i in itens if i["ordem"] == 5] == ["jsf", "soap", "webhooks", "php"]
    for item in itens:
        minimo = 3 if item in do_perfil else 1
        assert sum(c["tipo"] == "pergunta" and c["item_id"] == item["id"] for c in cartoes) >= minimo, item["id"]
    conhecidos = {i["id"] for i in itens} | {None}
    assert {c["item_id"] for c in cartoes} <= conhecidos


def test_ids_e_textos_do_acervo():
    cartoes = acervo.cartoes()
    assert all(re.fullmatch(r"[a-z0-9][a-z0-9_-]{0,79}", c["id"]) for c in cartoes)
    assert len({c["id"] for c in cartoes}) == len(cartoes)
    titulos = [c["conteudo"] for c in cartoes]
    assert len(set(titulos)) == len(titulos)


def test_resposta_pessoal_entra_so_pelo_arquivo_local(tmp_path, monkeypatch):
    copia = tmp_path / "acervo"
    shutil.copytree(acervo.ACERVO, copia, ignore=shutil.ignore_patterns("*.local.toml"))
    monkeypatch.setattr(acervo, "ACERVO", copia)
    antes = {c["id"]: c for c in acervo.cartoes()}
    assert not any("minha" in json.loads(c["conteudo"]) for c in antes.values())
    (copia / "respostas.local.toml").write_text('entrevista-1 = "Sou eu."\n', encoding="utf-8")
    depois = {c["id"]: c for c in acervo.cartoes()}
    assert json.loads(depois["entrevista-1"]["conteudo"])["minha"] == "Sou eu."
    assert acervo.cartoes(pessoal=False) == list(antes.values())
    assert [i for i in antes if antes[i]["versao"] != depois[i]["versao"]] == ["entrevista-1"]


def test_roteiros_tem_ordem_sem_repeticao():
    cartoes = [json.loads(c["conteudo"]) for c in acervo.cartoes() if c["id"].startswith("entrevista-")]
    for roteiro in ("tecnica", "rh"):
        ordens = [c["roteiros"][roteiro] for c in cartoes if roteiro in c["roteiros"]]
        assert len(ordens) == len(set(ordens)) >= 8
    assert all(c["pontos"] and c["meta"] in (1, 2) for c in cartoes)


def test_formatos_de_treino_que_a_especificacao_pede():
    cartoes = [(c["item_id"], json.loads(c["conteudo"])) for c in acervo.cartoes()]
    trilha = {i["id"]: i["trilha"] for i in acervo.itens()}
    desenhos = [c for item, c in cartoes if c.get("forma") == "desenho"]
    defeitos = {item for item, c in cartoes if c.get("forma") == "codigo"}
    assert len(desenhos) >= 4 and all(c["minutos"] == 20 and c["enunciado"] and c["pontos"] for c in desenhos)
    assert {i for i, t in trilha.items() if t == "Back-end"} <= defeitos
    assert all(c["trecho"].strip() for _, c in cartoes if c.get("forma") == "codigo")
