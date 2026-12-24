"""API, login e gravação, sobre um banco SQLite real."""

import asyncio
import uuid
from datetime import timedelta

import pytest
from fastapi.testclient import TestClient

from juno.cli import acervo
from juno.worker import acesso, servico
from juno.worker.app import Ambiente, criar_app, rotas
from juno.worker.banco import BancoLocal
from juno.worker.servico import TABELAS


def tentativa(cartao="java-1", **extra):
    return {"id": str(uuid.uuid4()), "cartao_id": cartao, "tipo": "pergunta", "minutos": 3, "nota": 5, **extra}


def ao_meio_dia(dia):
    return f"{dia.isoformat()}T12:00:00-03:00"


def test_sem_login_nada_e_servido(anonimo):
    for caminho in ("/api/hoje", "/api/dados/historia", "/api/cartoes/java-1"):
        assert anonimo.get(caminho).status_code == 401
    for caminho in ("/", "/historias", "/progresso", "/reais", "/simulado", "/cartao/java-1", "/codigo/soma_de_dois"):
        r = anonimo.get(caminho)
        assert (r.status_code, r.headers["location"]) == (303, "/entrar")
    assert anonimo.post("/api/tentativas", json=tentativa()).status_code == 401
    assert anonimo.get("/docs").status_code == anonimo.get("/openapi.json").status_code == 404


def test_toda_rota_exige_login(anonimo):
    caminhos = [(m, r.path) for r in rotas.routes for m in r.methods]
    assert len(caminhos) > 20
    for metodo, caminho in caminhos:
        alvo = caminho.replace("{id}", "java-1").replace("{tabela}", "historia")
        assert anonimo.request(metodo, alvo).status_code in (303, 401), (metodo, caminho)


def test_token_errado(anonimo):
    assert anonimo.post("/entrar", data={"token": "errado"}).status_code == 401
    assert anonimo.get("/api/hoje", headers={"Authorization": "Bearer errado"}).status_code == 401


def test_sem_hash_configurado_recusa_tudo(banco):
    cliente = TestClient(criar_app(lambda _: Ambiente(banco, "")))
    assert cliente.get("/entrar").status_code == 503


def test_cookie_e_protegido_e_expira(anonimo, monkeypatch):
    r = anonimo.post("/entrar", data={"token": "token-de-teste"})
    cookie = r.headers["set-cookie"].lower()
    assert all(x in cookie for x in ("httponly", "secure", "samesite=strict"))
    assert "token-de-teste" not in cookie
    assert anonimo.get("/").status_code == 200
    valor = anonimo.cookies[acesso.nome_do_cookie(acesso.resumo("token-de-teste"))]
    segredo = acesso.resumo("token-de-teste")
    assert acesso.sessao_valida(valor, segredo)
    assert not acesso.sessao_valida("9" + valor, segredo)
    assert not acesso.sessao_valida("á.é", segredo)
    futuro = acesso.time.time() + acesso.DURACAO + 1
    monkeypatch.setattr(acesso.time, "time", lambda: futuro)
    assert not acesso.sessao_valida(valor, segredo)


def test_post_de_outro_site_e_recusado(navegador):
    dados = {"tipo": "pergunta", "nota": "3"}
    for origem in ("https://outro.site", "null", ""):
        assert navegador.post("/cartao/java-1", data=dados, headers={"Origin": origem}).status_code == 403
    assert navegador.post("/cartao/java-1", data=dados).status_code == 303


def test_reenviar_a_mesma_tentativa_nao_duplica(api):
    t = tentativa()
    primeira, segunda = (api.post("/api/tentativas", json=t).json() for _ in range(2))
    assert not primeira["repetida"] and segunda["repetida"]
    assert primeira["proxima"] == segunda["proxima"]
    assert len(api.get("/api/dados/tentativa").json()) == 1


def test_antecipada_fica_no_historico_sem_mover(api, hoje):
    proximas = {api.post("/api/tentativas", json=tentativa()).json()["proxima"] for _ in range(4)}
    assert proximas == {(hoje + timedelta(days=1)).isoformat()}
    assert sorted(t["moveu"] for t in api.get("/api/dados/tentativa").json()) == [0, 0, 0, 1]


def test_tentativa_offline_que_chega_depois_refaz_a_agenda(api, hoje):
    api.post("/api/tentativas", json=tentativa())
    antiga = tentativa(feita_em=ao_meio_dia(hoje - timedelta(days=1)))
    r = api.post("/api/tentativas", json=antiga).json()
    assert r["proxima"] == (hoje + timedelta(days=6)).isoformat()
    assert [t["moveu"] for t in api.get("/api/dados/tentativa").json()] == [1, 1]


def test_teste_que_falha_limita_a_nota_na_api(api):
    r = api.post("/api/tentativas", json=tentativa("soma_de_dois", tipo="resolver", linguagem="java", passou=False))
    assert r.json()["nota"] == 2


@pytest.mark.parametrize(
    "campos",
    [
        {"nota": 6},
        {"minutos": -1},
        {"feita_em": "2099-01-01T00:00:00Z"},
        {"feita_em": "2026-01-01T00:00:00"},
        {"tipo": "resolver"},
        {"cartao_id": "soma_de_dois"},
        {"cartao_id": "soma_de_dois", "tipo": "resolver", "linguagem": "sql", "passou": True},
        {"cartao_id": "soma_de_dois", "tipo": "resolver", "linguagem": "java"},
        {"id": "a' OR 1"},
    ],
)
def test_tentativa_invalida(api, campos):
    assert api.post("/api/tentativas", json=tentativa() | campos).status_code == 422
    assert api.get("/api/dados/tentativa").json() == []


def test_cartao_desconhecido(api):
    assert api.post("/api/tentativas", json=tentativa("nao-existe")).status_code == 404
    assert api.get("/api/dados/sqlite_master").status_code == 404


def test_linguagem_alterna_pela_api(api):
    ver = lambda: api.get("/api/cartoes/soma_de_dois").json()["proxima_linguagem"]
    assert ver() == "java"
    api.post("/api/tentativas", json=tentativa("soma_de_dois", tipo="resolver", linguagem="java", passou=True))
    assert ver() == "python"


def test_hoje_some_com_o_que_foi_feito_e_respeita_novas(api):
    antes = api.get("/api/hoje?minutos=30").json()
    assert len(antes) == 5 and all(a["nova"] for a in antes)
    for a in antes:
        api.post("/api/tentativas", json=tentativa(a["id"]))
    assert api.get("/api/hoje?minutos=30").json() == []


def test_primeiras_perguntas_vem_das_trilhas_de_ordem_1(api):
    ordem_1 = {i["id"] for i in acervo.itens() if i["ordem"] == 1}
    assert {a["id"].rsplit("-", 1)[0] for a in api.get("/api/hoje?minutos=15").json()} <= ordem_1


def test_exportar_e_importar_devolve_os_mesmos_dados(navegador, tmp_path, hoje):
    navegador.post("/cartao/java-1", data={"tipo": "pergunta", "nota": "4", "minutos": "2.5"})
    navegador.post("/historias/h1", data={"titulo": "Título com ‘aspas’ e <b>", "resultado": "80%"})
    navegador.post("/reais", data={"texto": "Pergunta?", "item_id": "", "dia": hoje.isoformat(), "resposta": "a\nb"})
    navegador.post("/vagas", data={"nome": "Vaga", "ate": hoje.isoformat(), "itens": ["java", "sql"]})
    navegador.post("/simulado", data={"vaga_id": ""})
    ler = lambda c: {t: c.get(f"/api/dados/{t}").json() for t in TABELAS}
    dados = ler(navegador)
    assert all(dados[t] for t in TABELAS)

    vazio = BancoLocal(tmp_path / "novo.db", acervo.RAIZ / "migrations")
    ambiente = Ambiente(vazio, acesso.resumo("outro"))
    with TestClient(criar_app(lambda _: ambiente), headers={"Authorization": "Bearer outro"}) as novo:
        for t in TABELAS:
            assert novo.post(f"/api/dados/{t}", json=dados[t]).status_code == 204
            assert novo.post(f"/api/dados/{t}", json=dados[t]).status_code == 204  # retomar não duplica
        outra = [{**dados["historia"][0], "titulo": "outra"}]
        assert novo.post("/api/dados/historia", json=outra).status_code == 409
        assert ler(novo) == dados


def test_publicar_desativa_o_que_saiu_e_guarda_o_historico(api):
    api.post("/api/tentativas", json=tentativa("java-1"))
    ids = [i for i in api.get("/api/acervo").json() if i != "java-1"]
    assert api.post("/api/acervo", json={"itens": [], "cartoes": [], "ids": ids}).status_code == 204
    assert "java-1" not in api.get("/api/acervo").json()
    assert len(api.get("/api/dados/tentativa").json()) == 1


def test_o_dia_e_o_do_fuso_do_juno(api):
    api.post("/api/tentativas", json=tentativa(feita_em="2026-12-02T01:30:00+00:00"))
    (t,) = api.get("/api/dados/tentativa").json()
    assert (t["dia"], t["criada_em"]) == ("2026-12-01", "2026-12-01T22:30:00")


def test_corpo_sem_tamanho_e_recusado(anonimo):
    assert anonimo.post("/entrar", content=iter([b"x" * 10])).status_code == 411


def test_tamanho_declarado_com_corpo_em_partes_e_recusado(anonimo):
    cabecalhos = {"Content-Length": "5", "Transfer-Encoding": "chunked"}
    assert anonimo.post("/entrar", content=b"token", headers=cabecalhos).status_code == 411


def test_data_impossivel_nao_derruba_a_api(api):
    r = api.post("/api/tentativas", json=tentativa(feita_em="0001-01-01T00:00:00+14:00"))
    assert r.status_code == 422


def test_dois_envios_simultaneos_do_mesmo_id(banco, monkeypatch):
    t = tentativa() | {"passou": None, "linguagem": None, "dia": "2026-12-24", "criada_em": "2026-12-24T10:00:00"}
    ler = banco.ler

    async def ler_antes_do_outro(sql, dados=None):
        linhas = await ler(sql, dados)
        if "FROM tentativa WHERE cartao_id" in sql:  # o outro pedido grava logo depois desta leitura
            monkeypatch.setattr(banco, "ler", ler)
            assert not (await servico.registrar(banco, t))["repetida"]
        return linhas

    monkeypatch.setattr(banco, "ler", ler_antes_do_outro)
    assert asyncio.run(servico.registrar(banco, t))["repetida"]
    assert len(asyncio.run(ler("SELECT id FROM tentativa"))) == 1


def test_corpo_grande_e_recusado(api):
    assert api.post("/api/tentativas", content=b"x" * 1_000_001).status_code == 413


def test_sem_login_so_se_le_um_corpo_pequeno(anonimo):
    assert anonimo.post("/entrar", content=b"a=b&" * 1100).status_code == 413
    assert anonimo.post("/api/acervo", content=b"x" * 5000).status_code == 413
