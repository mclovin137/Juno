"""Linha de comando e executores: treino, falha, falta de internet, exportação."""

import json
import os
import threading
import time
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

import httpx
import pytest
from typer.testing import CliRunner

from juno.cli import acervo, cliente, comandos
from juno.cli.executar import Falha, executar, iguais

SOMA = acervo.problemas()["soma_de_dois"]


@pytest.fixture
def juno(tmp_path, monkeypatch):
    monkeypatch.setattr(cliente, "PASTA", tmp_path / "dados")
    monkeypatch.setattr(comandos, "PASTA", tmp_path / "dados")
    monkeypatch.setattr(comandos, "SESSAO", tmp_path / "dados" / "sessao.json")
    monkeypatch.chdir(tmp_path)

    def rodar(*argumentos, entrada=None, codigo=0):
        r = CliRunner().invoke(comandos.app, argumentos, input=entrada)
        assert r.exit_code == codigo, r.output + repr(r.exception)
        return r.output

    return rodar


def escrever_solucao(linguagem):
    destino = Path("juno-treino/soma_de_dois") / acervo.ARQUIVO[linguagem]
    destino.write_text(SOMA.solucao(linguagem).read_text(encoding="utf-8"), encoding="utf-8")


def test_etapa_0_o_mesmo_problema_em_java_e_python(juno):
    assert "juno testar" in juno("treinar", "soma_de_dois")
    escrever_solucao("java")
    saida = juno("testar", entrada="5\n")
    assert "4 de 4 casos" in saida and "Solução de referência" in saida
    assert "solucao.py" in juno("treinar", "soma_de_dois")
    escrever_solucao("python")
    assert "4 de 4 casos" in juno("testar", entrada="9\n4\n")
    tentativas = cliente.Cliente().pedir("GET", "/api/dados/tentativa")
    assert sorted(t["linguagem"] for t in tentativas) == ["java", "python"]


def test_solucao_que_falha_pode_continuar_ou_encerrar_com_nota_2(juno):
    juno("treinar", "soma_de_dois", "--linguagem", "python")
    continua = juno("testar", entrada="n\n")
    assert "0 de 4 casos" in continua and "Solução de referência" not in continua
    juno("testar", "--nota", "5")
    (t,) = cliente.Cliente().pedir("GET", "/api/dados/tentativa")
    assert (t["nota"], t["passou"]) == (2, 0)


def test_sem_internet_guarda_e_envia_uma_vez(juno, monkeypatch):
    juno("hoje")
    original = cliente.Cliente.pedir

    def cair(*_):
        raise cliente.Indisponivel("sem rede")

    monkeypatch.setattr(cliente.Cliente, "pedir", cair)
    assert "Seguindo sem o servidor" in juno("treinar", "soma_de_dois", "--linguagem", "python")
    escrever_solucao("python")
    assert "sobe na próxima execução" in juno("testar", "--nota", "4")
    monkeypatch.setattr(cliente.Cliente, "pedir", original)
    assert "1 tentativas pendentes enviadas" in juno("hoje")
    assert "pendentes" not in juno("hoje")
    assert len(cliente.Cliente().pedir("GET", "/api/dados/tentativa")) == 1


PENDENTE = {"cartao_id": "java-1", "tipo": "pergunta", "minutos": 1, "nota": 3}


class Respostas:
    """Servidor simulado: responde o que o teste mandar, por id."""

    def __init__(self, reacao):
        self.reacao = reacao

    def pedir(self, _metodo, _caminho, corpo):
        return self.reacao(corpo)


def test_tentativa_criada_durante_o_envio_nao_some(juno):
    fila = cliente.Fila()
    fila.acrescentar({**PENDENTE, "id": "a"})

    def outro_terminal(corpo):
        if corpo["id"] == "a":
            cliente.Fila().acrescentar({**PENDENTE, "id": "b"})
        return {"nota": 3}

    fila.enviar(Respostas(outro_terminal))
    assert [a.stem for a in fila.pasta.glob("*.json")] == ["b"]


@pytest.mark.parametrize("codigo", [302, 401, 403, 408, 429, 500, 503])
def test_erro_passageiro_mantem_a_fila(juno, monkeypatch, codigo):
    juno("hoje")
    fila = cliente.Fila()
    for id in "abc":
        fila.acrescentar({**PENDENTE, "id": id})

    async def responder(*_, **__):
        return httpx.Response(codigo)

    monkeypatch.setattr(httpx.AsyncClient, "request", responder)
    assert fila.enviar(cliente.Cliente()) == ({}, [])
    assert len(list(fila.pasta.glob("*.json"))) == 3


def test_recusada_fica_guardada_e_pode_ser_reenviada(juno):
    fila = cliente.Fila()
    fila.acrescentar({**PENDENTE, "id": "a", "cartao_id": "nao-existe"})
    fila.acrescentar({**PENDENTE, "id": "b"})
    saida = juno("hoje")
    assert "Recusada e guardada" in saida and "1 tentativas pendentes enviadas" in saida
    assert "1 tentativas devolvidas" in juno("reenviar")
    assert len(list(fila.recusadas.glob("*.json"))) == 1


def test_nao_exporta_para_dentro_do_repositorio(juno):
    destino = acervo.RAIZ / "copia-de-teste.json"
    assert "fora da pasta" in juno("exportar", str(destino), codigo=1)
    assert not destino.exists()


def test_exportar_apagar_importar(juno, tmp_path):
    juno("treinar", "soma_de_dois", "--linguagem", "python")
    juno("testar", "--nota", "1")
    juno("exportar", "copia.json")
    juno("treinar", "soma_de_dois", "--linguagem", "python")
    juno("testar", "--nota", "1")
    assert "outros dados" in juno("importar", "copia.json", codigo=1)
    (tmp_path / "dados" / "juno.db").unlink()
    dados = json.loads(Path("copia.json").read_text())
    cliente.Cliente().pedir("POST", "/api/dados/item_perfil", dados["item_perfil"][:5])  # caiu no meio
    juno("importar", "copia.json")
    juno("exportar", "outra.json")
    assert json.loads(Path("copia.json").read_text()) == json.loads(Path("outra.json").read_text())
    if os.name == "posix":
        assert Path("copia.json").stat().st_mode & 0o077 == 0
        assert (tmp_path / "dados" / "config.json").stat().st_mode & 0o077 == 0


def test_publicar_envia_so_o_que_mudou(juno):
    juno("hoje")
    assert juno("publicar").startswith("0 cartões")


def test_token_nao_vai_por_http_aberto(juno):
    assert "https" in juno("configurar", "http://exemplo.com", codigo=1)


def test_curriculo_so_vai_para_modelo_local(juno):
    Path("cv.md").write_text("Experiência")
    assert "só aceito" in juno("curriculo", "cv.md", "--servidor", "https://api.exemplo.com", codigo=1)
    recebido = {}

    class Modelo(BaseHTTPRequestHandler):
        def do_POST(self):
            recebido.update(json.loads(self.rfile.read(int(self.headers["Content-Length"]))))
            self.send_response(200)
            self.end_headers()
            self.wfile.write(json.dumps({"choices": [{"message": {"content": "Faltam números."}}]}).encode())

        def log_message(self, *_):
            pass

    servidor = HTTPServer(("127.0.0.1", 0), Modelo)
    threading.Thread(target=servidor.handle_request).start()
    assert "Faltam números." in juno("curriculo", "cv.md", "--servidor", f"http://127.0.0.1:{servidor.server_port}")
    assert recebido["messages"][1]["content"] == "Experiência"
    servidor.server_close()


LACOS = {
    "python": "def soma_de_dois(numeros, alvo):\n    while True:\n        pass\n",
    "java": "class Solucao { int[] somaDeDois(int[] n, int a) { while (true) { } } }",
}


@pytest.mark.parametrize("linguagem", LACOS)
def test_laco_infinito_e_interrompido(linguagem, tmp_path):
    arquivo = tmp_path / acervo.ARQUIVO[linguagem]
    arquivo.write_text(LACOS[linguagem])
    inicio = time.monotonic()
    with pytest.raises(Falha, match="laço infinito"):
        executar(arquivo, SOMA.casos, linguagem, limite=1)
    assert time.monotonic() - inicio < 15


@pytest.mark.parametrize(
    ("linguagem", "codigo", "esperado"),
    [
        ("java", "class Solucao { erro }", "A compilação falhou"),
        ("python", "def outra(): pass", "A execução falhou"),
        ("python", "import os\nos._exit(0)", "terminou antes"),
    ],
)
def test_erro_antes_dos_casos(linguagem, codigo, esperado, tmp_path):
    arquivo = tmp_path / acervo.ARQUIVO[linguagem]
    arquivo.write_text(codigo)
    with pytest.raises(Falha, match=esperado):
        executar(arquivo, SOMA.casos, linguagem)


def test_a_solucao_nao_enxerga_variaveis_do_juno(tmp_path, monkeypatch):
    monkeypatch.setenv("JUNO_SEGREDO", "x")
    arquivo = tmp_path / "solucao.py"
    arquivo.write_text("import os\ndef soma_de_dois(n, a):\n    return os.environ.get('JUNO_SEGREDO')\n")
    assert "null" in executar(arquivo, SOMA.casos, "python").falhas[0]


def test_comparacao():
    assert iguais([[1], [2]], [[2], [1]], sem_ordem=True) and not iguais([1, 2], [2, 1])
    assert iguais(0.1 + 0.2, 0.3) and iguais(2.0, 2) and not iguais(True, 1)
