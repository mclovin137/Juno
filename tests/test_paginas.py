"""Páginas: fluxo completo pelo navegador, sem JavaScript."""

import asyncio
import re
from datetime import datetime, timedelta
from html.parser import HTMLParser

import pytest

from juno.worker import servico
from juno.worker.html import h

HISTORIA = {
    "titulo": "Fila travada",
    "situacao": "A fila de integração parava aos domingos.",
    "tarefa": "Eu precisava achar a causa e impedir a volta.",
    "acao": "Reproduzi a falha, isolei a mensagem e criei um alerta.",
    "resultado": "O atraso médio caiu 80% em três meses.",
    "evidencia": "Painel",
    "competencias": ["erro", "prazo"],
}


def test_html_escapa_texto_e_atributo():
    assert h("p", "<script>", title='"x"') == '<p title="&quot;x&quot;">&lt;script&gt;</p>'
    assert h("input", disabled=True, value=None) == "<input disabled>"


@pytest.mark.parametrize(
    "caminho",
    [
        *(
            "/",
            "/?minutos=15",
            "/progresso",
            "/estudar",
            "/estudar?busca=saga",
            "/historias",
            "/historias/nova",
            "/reais",
            "/simulado",
            "/entrar",
        ),
        *("/cartao/java-1", "/cartao/soma_de_dois", "/cartao/soma_de_dois?atividade=relembrar"),
        *("/cartao/comportamental-1?atividade=comportamental", "/codigo/soma_de_dois"),
    ],
)
def test_paginas_abrem_com_cabecalhos_e_marcacao_fechada(navegador, caminho):
    r = navegador.get(caminho)
    assert r.status_code == 200
    assert "default-src 'none'" in r.headers["content-security-policy"]
    assert r.headers["cache-control"] == "no-store"
    assert r.text.count("<h1>") == 1

    class Pilha(HTMLParser):
        abertas = []

        def handle_starttag(self, tag, _):
            if tag not in ("input", "meta", "link", "br"):
                self.abertas.append(tag)

        def handle_endtag(self, tag):
            assert self.abertas.pop() == tag

    leitor = Pilha()
    leitor.feed(r.text)
    assert leitor.abertas == []


def test_responder_pelo_celular_move_a_agenda(navegador):
    primeira = re.search(r'href="(/cartao/[^"]+)"', navegador.get("/?minutos=30").text)[1]
    id = primeira.split("/")[2].split("?")[0]
    assert "Resposta-modelo" in navegador.get(primeira).text
    r = navegador.post(f"/cartao/{id}", data={"tipo": "pergunta", "nota": "4", "minutos": "1.5"})
    assert r.headers["location"] == "/"
    assert f"/cartao/{id}?" not in navegador.get("/?minutos=30").text


def test_historia_rascunho_e_pronta(navegador):
    r = navegador.post("/historias/h1", data=HISTORIA | {"evidencia": ""})
    assert "Falta a evidência" in navegador.get(r.headers["location"]).text
    assert "Prontas: 0 de 8" in navegador.get("/historias").text
    assert navegador.post("/historias/h1", data=HISTORIA).headers["location"] == "/historias"
    assert "Prontas: 1 de 8" in navegador.get("/historias").text


def test_pergunta_real_guarda_a_resposta_melhorada(navegador, hoje):
    navegador.post("/reais", data={"texto": "<b>O que é GC?</b>", "item_id": "java", "dia": hoje.isoformat()})
    pagina = navegador.get("/reais").text
    assert "&lt;b&gt;O que é GC?" in pagina and "<b>O que" not in pagina
    acao = re.search(r'action="(/reais/[^"]+)"', pagina)[1]
    navegador.post(acao, data={"melhorada": "Agora com exemplo"})
    assert "Agora com exemplo" in navegador.get("/reais").text


def test_foco_da_vaga_muda_a_ordem_enquanto_vale(navegador, hoje):
    antes = navegador.get("/api/hoje?minutos=15").json()
    assert all("angular" not in a["id"] for a in antes)
    navegador.post("/vagas", data={"nome": "Vaga", "ate": (hoje - timedelta(1)).isoformat(), "itens": "angular"})
    assert navegador.get("/api/hoje?minutos=15").json() == antes
    navegador.post("/vagas", data={"nome": "Vaga", "ate": hoje.isoformat(), "itens": "angular"})
    assert navegador.get("/api/hoje?minutos=15").json()[0]["id"] == "angular-1"


def test_simulado_do_comeco_ao_resumo(navegador):
    simulado = navegador.post("/simulado", data={"vaga_id": ""}).headers["location"]
    cartoes = re.findall(r'href="/cartao/([^?"]+)\?atividade=(\w+)"', navegador.get(simulado).text)
    assert [t for _, t in cartoes] == ["resolver"] + ["pergunta"] * 5 + ["comportamental"]
    for id, tipo in cartoes[1:]:
        r = navegador.post(f"/cartao/{id}", data={"tipo": tipo, "nota": "4", "minutos": "3"})
        assert r.headers["location"] == simulado
    navegador.post(f"{simulado}/encerrar")
    pagina = navegador.get(simulado).text
    assert "Média 3.4 de 5, com 6 de 7 respondidos" in pagina and "Rever" in pagina


def test_progresso_aponta_o_ponto_mais_fraco(navegador):
    for n in (1, 2, 3):
        navegador.post(f"/cartao/rabbitmq-{n}", data={"tipo": "pergunta", "nota": "1"})
        navegador.post(f"/cartao/mockito-{n}", data={"tipo": "pergunta", "nota": "5"})
    pagina = navegador.get("/progresso").text
    assert "Ponto mais fraco: Mensageria, com 0% de acerto." in pagina
    assert "2 de 46 itens" in pagina


def abrir_simulado(navegador):
    endereco = navegador.post("/simulado", data={"vaga_id": ""}).headers["location"]
    ids = re.findall(r'href="/cartao/([^?"]+)', navegador.get(endereco).text)
    return endereco, ids


def recuar_inicio(banco, tempo):
    (s,) = asyncio.run(banco.ler("SELECT id, inicio FROM simulado"))
    inicio = (datetime.fromisoformat(s["inicio"]) - tempo).isoformat()
    sql = "UPDATE simulado SET dia = '2000-01-01', inicio = ?1 ->> 'inicio' WHERE id = ?1 ->> 'id'"
    asyncio.run(banco.gravar((sql, {"id": s["id"], "inicio": inicio})))


def test_simulado_vale_pelo_horario_e_nao_pelo_dia(navegador, banco):
    endereco, ids = abrir_simulado(navegador)
    recuar_inicio(banco, timedelta(minutes=50))  # começou "ontem", há 50 minutos
    r = navegador.post(f"/cartao/{ids[1]}", data={"tipo": "pergunta", "nota": "4"})
    assert r.headers["location"] == endereco
    assert "O tempo acabou" in navegador.get(endereco).text


def test_simulado_esquecido_nao_captura_o_treino(navegador, banco):
    _, ids = abrir_simulado(navegador)
    recuar_inicio(banco, timedelta(hours=3))
    r = navegador.post(f"/cartao/{ids[1]}", data={"tipo": "pergunta", "nota": "4", "tempo": "60"})
    assert r.headers["location"] == "/?minutos=60"


def test_conversa_depois_do_prazo_so_oferece_encerrar(navegador, banco):
    endereco = navegador.post("/simulado", data={"formato": "rh"}).headers["location"]
    recuar_inicio(banco, timedelta(minutes=61))
    pagina = navegador.get(endereco).text
    assert "/cartao/" not in pagina and "O tempo acabou" in pagina and "Encerrar e ver o resumo" in pagina
    assert "Começar outro encerra o anterior" in navegador.get("/simulado").text
    navegador.post(f"{endereco}/encerrar")
    assert "Começar outro encerra" not in navegador.get("/simulado").text


def test_simulado_incompleto_nao_aparece_como_completo(navegador):
    endereco, ids = abrir_simulado(navegador)
    navegador.post(f"/cartao/{ids[0]}", data={"tipo": "relembrar", "nota": "5"})
    navegador.post(f"/cartao/{ids[1]}", data={"tipo": "pergunta", "nota": "5"})
    navegador.post(f"{endereco}/encerrar")
    lista = navegador.get("/simulado").text
    assert "1 de 7" in lista and "completo" not in lista


def test_o_tempo_escolhido_acompanha_o_treino(navegador):
    link = re.search(r'href="(/cartao/[^"]+)"', navegador.get("/?minutos=60").text)[1].replace("&amp;", "&")
    assert "minutos=60" in link
    assert 'name="tempo" value="60"' in navegador.get(link.replace("resolver", "relembrar")).text


def test_quebra_de_linha_conta_como_no_navegador(navegador):
    acao = "\n".join(["a" * 99] * 40)
    navegador.post("/historias/h1", data=HISTORIA | {"acao": acao.replace("\n", "\r\n")})
    assert navegador.get("/api/dados/historia").json()[0]["acao"] == acao


def test_erro_de_formulario_vira_pagina(navegador):
    r = navegador.post("/vagas", data={"nome": "a" * 101, "ate": "2099-01-01"})
    assert r.status_code == 422 and "acima de 100 caracteres" in r.text and "<h1>" in r.text
    assert "<h1>" in navegador.get("/cartao/nao-existe").text


def conversar(navegador, formato):
    endereco = navegador.post("/simulado", data={"formato": formato}).headers["location"]
    vistas = []
    while proxima := re.findall(r'href="/cartao/([^?"]+)\?atividade=(\w+)"', navegador.get(endereco).text):
        assert len(proxima) == 1  # uma pergunta por vez
        id, tipo = proxima[0]
        vistas.append(id)
        assert navegador.post(f"/cartao/{id}", data={"tipo": tipo, "nota": "4"}).headers["location"] == endereco
    return endereco, vistas


def test_conversa_tecnica_segue_o_roteiro(navegador):
    endereco, vistas = conversar(navegador, "tecnica")
    assert vistas[:6] == [f"entrevista-{n}" for n in range(1, 7)]
    assert len(vistas) == len(set(vistas)) == 11
    assert all("entrevista" not in id for id in vistas[6:9])
    assert vistas[9:] == ["entrevista-13", "entrevista-17"]
    assert "Você respondeu a todas" in navegador.get(endereco).text
    navegador.post(f"{endereco}/encerrar")
    assert "11 de 11 respondidos" in navegador.get(endereco).text
    assert "Conversa técnica" in navegador.get("/simulado").text


def test_conversa_com_rh_nao_tem_pergunta_tecnica(navegador):
    _, vistas = conversar(navegador, "rh")
    assert vistas == [f"entrevista-{n}" for n in range(7, 18)]


def test_formato_desconhecido(navegador):
    assert navegador.post("/simulado", data={"formato": "x"}).status_code == 422


def test_pergunta_da_conversa_mostra_pontos_e_aprofundamento(navegador):
    pagina = navegador.get("/cartao/entrevista-2?atividade=comportamental").text
    assert "Strangler Fig" in pagina and "Se insistirem" in pagina and 'data-fala="2"' in pagina


def test_perguntas_do_roteiro_nao_entram_no_sorteio_de_historias(navegador):
    for _ in range(20):
        assert "/cartao/entrevista-" not in navegador.get("/historias").text
        endereco = navegador.post("/simulado", data={"formato": "codigo"}).headers["location"]
        assert "/cartao/entrevista-" not in navegador.get(endereco).text


def test_estudar_mostra_e_busca_sem_mexer_na_agenda(navegador):
    conversa = navegador.get("/estudar").text
    assert "Me conte sua trajetória" in conversa and "O que soa sênior" in conversa
    assert "29 perguntas" in conversa
    mensageria = navegador.get("/estudar", params={"assunto": "Mensageria"}).text
    assert "Kafka ou RabbitMQ" in mensageria and "HashMap" not in mensageria
    achadas = navegador.get("/estudar", params={"assunto": "Mensageria", "busca": "hashmap"}).text
    assert "Como o HashMap funciona por dentro?" in achadas
    assert "0 perguntas" in navegador.get("/estudar", params={"busca": "100%' OR 1=1 --"}).text
    assert navegador.get("/api/dados/tentativa").json() == []


def quantas(navegador, **filtro):
    return int(re.search(r'"nota">(\d+) perguntas?', navegador.get("/estudar", params=filtro).text)[1])


def test_busca_ignora_acento_e_caixa_e_nao_acha_nome_de_campo(navegador):
    assert (
        quantas(navegador, busca="ÍNDICE")
        == quantas(navegador, busca="indice")
        == quantas(navegador, busca="índice")
        > 0
    )
    assert quantas(navegador, busca='log.error("Falha') == 1
    assert quantas(navegador, busca='"titulo":') == 0
    assert "1 pergunta com" in navegador.get("/estudar", params={"busca": "log.error"}).text
    assert quantas(navegador, assunto="nao-existe") == 29


def test_estudar_percorre_todas_as_paginas(navegador):
    titulos, n = set(), 1
    while True:
        texto = navegador.get("/estudar", params={"busca": "a", "pagina": n}).text
        achados = re.findall(r"<summary>.*?<strong>(.*?)</strong>", texto)
        assert len(achados) <= 25
        titulos |= set(achados)
        if "Próximas" not in texto:
            break
        n += 1
    assert n > 1 and len(titulos) == quantas(navegador, busca="a")


def test_codigo_com_defeito_e_desenho_mostram_o_material_antes_da_resposta(navegador):
    for id, trecho, pedido in (
        ("jpa-hibernate-4", "pedido.setTotal(", "Diga em voz alta o defeito"),
        ("saga-4", "não cobrar duas vezes", "Desenhe no papel"),
    ):
        pagina = navegador.get(f"/cartao/{id}").text
        antes = pagina.split("<details>")[0]
        assert trecho in antes and pedido in antes and "Resposta-modelo" not in antes
        assert trecho in navegador.get("/estudar", params={"busca": trecho}).text


def vencer(banco, id, dia):
    linha = {"cartao_id": id, "repeticoes": 1, "intervalo": 1, "facilidade": 2.5, "proxima": dia}
    linha["proxima_linguagem"] = None
    asyncio.run(banco.gravar(servico.inserir("agenda", [linha], atualizar=True)))


def test_desenho_vencido_entra_com_20_minutos_ou_avisa_que_nao_cabe(navegador, banco):
    vencer(banco, "saga-4", "2000-01-01")
    em_foco = [a for a in navegador.get("/api/hoje?minutos=30").json() if a["id"] == "saga-4"]
    assert [(a["minutos"], a["forma"], a["nova"]) for a in em_foco] == [(20, "desenho", False)]
    assert "Desenhar · 20 min" in navegador.get("/?minutos=30").text
    curto = navegador.get("/?minutos=15").text
    assert "Desenhos vencidos: 1" in curto and "/cartao/saga-4" not in curto
    vencer(banco, "saga-4", "2999-01-01")
    assert "Desenhos vencidos" not in navegador.get("/?minutos=15").text


def test_leitura_de_codigo_aparece_com_rotulo_e_tempo(navegador, banco):
    vencer(banco, "jpa-hibernate-4", "2000-01-01")
    assert "Ler e achar o defeito · 5 min" in navegador.get("/?minutos=15").text


def test_desenho_desconta_20_minutos_do_dia(navegador, banco):
    navegador.post("/cartao/saga-4", data={"tipo": "pergunta", "nota": "4"})
    assert sum(a["minutos"] for a in navegador.get("/api/hoje?minutos=30").json()) <= 10


def test_simulado_nao_sorteia_desenho_de_20_minutos(navegador):
    for _ in range(40):
        for formato in ("codigo", "tecnica"):
            navegador.post("/simulado", data={"formato": formato})
    sorteados = " ".join(s["cartoes"] for s in navegador.get("/api/dados/simulado").json())
    for id in ("microsservicos-5", "eventos-4", "saga-4", "rag-5"):
        assert f'"{id}"' not in sorteados


def test_dado_ausente_no_formulario(navegador):
    assert navegador.post("/vagas", data={}).status_code == 422
    assert navegador.post("/cartao/java-1", data={"tipo": "pergunta"}).status_code == 422
    assert navegador.post("/reais", data={"texto": "x"}).status_code == 422


def test_texto_longo_e_recusado_e_nao_cortado(navegador, hoje):
    longo = "a" * 4001
    assert navegador.post("/historias/h1", data=HISTORIA | {"acao": longo}).status_code == 422
    real = {"texto": longo, "dia": hoje.isoformat()}
    assert navegador.post("/reais", data=real).status_code == 422
    assert navegador.get("/api/dados/historia").json() == navegador.get("/api/dados/pergunta_real").json() == []
