"""Rotas da API e das páginas. A configuração chega pronta: não lê ambiente nem abre banco."""

import json
import uuid
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import UTC, date, datetime, timedelta
from typing import Annotated, Literal
from urllib.parse import parse_qsl

from fastapi import APIRouter, Depends, FastAPI, HTTPException, Path, Query, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import HTMLResponse, JSONResponse, RedirectResponse, Response
from pydantic import AwareDatetime, BaseModel, Field
from starlette.exceptions import HTTPException as StarletteHTTPException

from juno.nucleo.dia import LONGA
from juno.worker import acesso, paginas, servico
from juno.worker.banco import Banco, Conflito

Id = Annotated[str, Field(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}$")]
IdNoCaminho = Annotated[str, Path(pattern=r"^[a-z0-9][a-z0-9_-]{0,79}$")]
Atividade = Literal["pergunta", "relembrar", "resolver", "comportamental"]
CSP = (
    "default-src 'none'; style-src 'self'; script-src 'self'; worker-src 'self'; "
    "form-action 'self'; base-uri 'none'; frame-ancestors 'none'"
)
CABECALHOS = {
    "Content-Security-Policy": CSP,
    "X-Content-Type-Options": "nosniff",
    "Referrer-Policy": "same-origin",
    "Cache-Control": "no-store",
}
# O Python do navegador roda num Web Worker que só alcança a CDN: sem acesso à API nem ao cookie.
CSP_DO_EXECUTOR = (
    "default-src 'none'; connect-src https://cdn.jsdelivr.net; script-src https://cdn.jsdelivr.net 'wasm-unsafe-eval'"
)
Minutos = Annotated[int, Query(ge=5, le=240)]
LIMITE_DO_CORPO = 1_000_000
LIMITE_SEM_LOGIN = 4_096  # cabe o formulário de entrada; o resto não é lido antes do login


@dataclass(frozen=True)
class Ambiente:
    banco: Banco
    hash_do_token: str
    fuso: int = -3


class NovaTentativa(BaseModel):
    id: Id
    cartao_id: Id
    tipo: Atividade
    linguagem: Literal["java", "python", "sql", "typescript"] | None = None
    minutos: float = Field(ge=0, le=600)
    passou: bool | None = None
    nota: int = Field(ge=0, le=5)
    feita_em: AwareDatetime | None = None


class Acervo(BaseModel):
    itens: list[dict] = Field(max_length=100)
    cartoes: list[dict] = Field(max_length=50)
    ids: list[str] = Field(max_length=2000)


rotas = APIRouter(dependencies=[Depends(acesso.exigir_login)])


def agora(request: Request) -> datetime:
    return datetime.now(UTC).replace(tzinfo=None) + timedelta(hours=request.state.fuso)


async def formulario(request: Request) -> list[tuple[str, str]]:
    corpo = (await request.body()).decode("utf-8", "replace")
    # O navegador manda CRLF em cada quebra de linha, mas conta 1 caractere no maxlength.
    return [(c, v.replace("\r\n", "\n")) for c, v in parse_qsl(corpo, keep_blank_values=True)]


Campos = Annotated[list[tuple[str, str]], Depends(formulario)]


def textos(
    campos: list[tuple[str, str]], nomes: Iterable[str], limite: int = paginas.LIMITE_DO_TEXTO
) -> dict[str, str]:
    """Texto longo demais é recusado, nunca cortado."""
    dados = {nome: dict(campos).get(nome, "") for nome in nomes}
    if any(len(texto) > limite for texto in dados.values()):
        raise HTTPException(422, f"texto acima de {limite} caracteres; volte e encurte")
    return dados


def ir(destino: str) -> RedirectResponse:
    return RedirectResponse(destino, 303)


async def _registrar(request: Request, nova: NovaTentativa) -> dict:
    momento, dados = agora(request), nova.model_dump(exclude={"feita_em"})
    if nova.feita_em:
        # O dia é o do fuso do Juno, não o do computador que enviou.
        feita = nova.feita_em.astimezone(UTC).replace(tzinfo=None) + timedelta(hours=request.state.fuso)
        if feita > momento + timedelta(minutes=10):
            raise HTTPException(422, "a tentativa está no futuro; confira o relógio")
        momento = min(feita, momento)
    dados |= {"dia": momento.date().isoformat(), "criada_em": momento.isoformat(timespec="seconds")}
    c = await servico.cartao(request.state.banco, nova.cartao_id)
    validos = {"problema": ("relembrar", "resolver")}.get(c["tipo"], (c["tipo"],))
    if nova.tipo not in validos:
        raise HTTPException(422, f"{c['tipo']} não aceita a atividade {nova.tipo}")
    if nova.tipo == "resolver":
        if nova.passou is None or nova.linguagem not in c["conteudo"]["linguagens"]:
            raise HTTPException(422, "informe a linguagem e se os casos passaram")
    else:
        dados |= {"passou": None, "linguagem": None}
    return await servico.registrar(request.state.banco, dados)


@rotas.get("/api/hoje")
async def api_hoje(request: Request, minutos: Minutos = 45) -> list[dict]:
    return await servico.hoje(request.state.banco, agora(request).date(), minutos)


@rotas.get("/api/cartoes/{id}")
async def api_cartao(request: Request, id: IdNoCaminho) -> dict:
    return await servico.cartao(request.state.banco, id)


@rotas.post("/api/tentativas")
async def api_tentativa(request: Request, nova: NovaTentativa) -> dict:
    return await _registrar(request, nova)


@rotas.get("/api/acervo")
async def api_versoes(request: Request) -> dict[str, str]:
    linhas = await request.state.banco.ler("SELECT id, versao FROM cartao WHERE ativo = 1")
    return {x["id"]: x["versao"] for x in linhas}


@rotas.post("/api/acervo", status_code=204)
async def api_publicar(request: Request, acervo: Acervo) -> None:
    await servico.publicar(request.state.banco, acervo.itens, acervo.cartoes, acervo.ids)


@rotas.get("/api/dados/{tabela}")
async def api_exportar(request: Request, tabela: str) -> list[dict]:
    if tabela not in servico.TABELAS:
        raise servico.NaoEncontrado(tabela)
    return await servico.exportar(request.state.banco, tabela)


@rotas.post("/api/dados/{tabela}", status_code=204)
async def api_importar(request: Request, tabela: str, linhas: list[dict]) -> None:
    """Só acrescenta: linha diferente da que já existe recusa o lote inteiro (409)."""
    if tabela not in servico.TABELAS:
        raise servico.NaoEncontrado(tabela)
    await servico.importar(request.state.banco, tabela, linhas)


@rotas.get("/", response_class=HTMLResponse)
async def hoje(request: Request, minutos: Minutos = 45) -> str:
    banco, dia = request.state.banco, agora(request).date()
    esperando = await servico.desenhos_esperando(banco, dia) if minutos < LONGA else 0
    return paginas.hoje(await servico.hoje(banco, dia, minutos), minutos, await servico.foco(banco, dia), esperando)


@rotas.get("/cartao/{id}", response_class=HTMLResponse)
async def cartao(request: Request, id: IdNoCaminho, atividade: Atividade = "pergunta", minutos: Minutos = 45) -> str:
    c = await servico.cartao(request.state.banco, id)
    if c["tipo"] == "problema" and atividade not in ("relembrar", "resolver"):
        atividade = "resolver"
    return paginas.cartao(c, atividade if c["tipo"] == "problema" else c["tipo"], minutos)


@rotas.post("/cartao/{id}")
async def avaliar(request: Request, id: IdNoCaminho, campos: Campos) -> RedirectResponse:
    dados = dict(campos)
    nova = NovaTentativa(
        id=str(uuid.uuid4()),
        cartao_id=id,
        tipo=dados.get("tipo"),
        nota=dados.get("nota"),
        minutos=dados.get("minutos", 0),
        linguagem=dados.get("linguagem") or None,
        passou=dados.get("passou") or None,
    )
    registro = await _registrar(request, nova)
    if registro["simulado"]:
        return ir(f"/simulado/{registro['simulado']}")
    tempo = dados.get("tempo", "")
    return ir(f"/?minutos={tempo}" if tempo.isdecimal() else "/")


@rotas.get("/codigo/{id}", response_class=HTMLResponse)
async def codigo(request: Request, id: IdNoCaminho, minutos: Minutos = 45) -> str:
    c = await servico.cartao(request.state.banco, id)
    if "python" not in c["conteudo"].get("linguagens", ()):
        raise servico.NaoEncontrado(id)
    return paginas.codigo(c, minutos)


@rotas.get("/progresso", response_class=HTMLResponse)
async def progresso(request: Request) -> str:
    banco, dia = request.state.banco, agora(request).date().isoformat()
    vagas = await banco.ler("SELECT * FROM vaga WHERE ate >= ?1 ->> 'dia' ORDER BY ate", {"dia": dia})
    return paginas.progresso(await servico.cobertura(banco), await servico.desempenho(banco), vagas, dia)


@rotas.get("/estudar", response_class=HTMLResponse)
async def estudar(
    request: Request,
    assunto: Annotated[str, Query(max_length=60)] = "Conversa",
    busca: Annotated[str, Query(max_length=80)] = "",
    pagina: Annotated[int, Query(ge=1, le=100)] = 1,
) -> str:
    banco, busca = request.state.banco, busca.strip()
    trilhas = await banco.ler("SELECT trilha FROM item_perfil GROUP BY trilha ORDER BY min(ordem), min(rowid)")
    assuntos = ["Conversa", *(t["trilha"] for t in trilhas)]
    assunto = assunto if assunto in assuntos else "Conversa"
    # A busca olha todos os assuntos, para achar sem saber onde está.
    achadas, total = await servico.estudar(banco, "" if busca else assunto, busca, pagina)
    paginacao = (pagina, -(-total // servico.POR_PAGINA))
    return paginas.estudar(achadas, assuntos, assunto, busca, total, paginacao)


@rotas.post("/vagas")
async def salvar_vaga(request: Request, campos: Campos) -> RedirectResponse:
    dados = textos(campos, ["nome", "ate"], limite=100)
    conhecidos = {i["id"] for i in await servico.exportar(request.state.banco, "item_perfil")}
    itens = [v for c, v in campos if c == "itens" and v in conhecidos]
    linha = {"id": str(uuid.uuid4()), "nome": dados["nome"], "itens": json.dumps(itens)}
    linha["ate"] = date.fromisoformat(dados["ate"]).isoformat()
    await request.state.banco.gravar(servico.inserir("vaga", [linha]))
    return ir("/progresso")


async def _comportamentais(banco: Banco) -> list[dict]:
    linhas = await banco.ler("""SELECT * FROM cartao WHERE tipo = 'comportamental' AND ativo = 1
           AND conteudo ->> 'competencia' IS NOT NULL ORDER BY random()""")
    return [{**x, "conteudo": json.loads(x["conteudo"])} for x in linhas]


@rotas.get("/historias", response_class=HTMLResponse)
async def historias(request: Request) -> str:
    sorteio = await _comportamentais(request.state.banco)
    lista = await request.state.banco.ler("SELECT * FROM historia ORDER BY titulo")
    return paginas.historias(lista, sorteio[0] if sorteio else None)


@rotas.get("/historias/{id}", response_class=HTMLResponse)
async def historia(request: Request, id: IdNoCaminho) -> str:
    banco = request.state.banco
    competencias = sorted({c["conteudo"]["competencia"] for c in await _comportamentais(banco)})
    if id == "nova":
        return paginas.historia({"id": str(uuid.uuid4())}, competencias)
    linhas = await banco.ler("SELECT * FROM historia WHERE id = ?1 ->> 'id'", {"id": id})
    if not linhas:
        raise servico.NaoEncontrado(id)
    return paginas.historia(linhas[0], competencias, servico.avaliar_star(linhas[0])[1])


@rotas.post("/historias/{id}")
async def salvar_historia(request: Request, id: IdNoCaminho, campos: Campos) -> RedirectResponse:
    dados = textos(campos, servico.TABELAS["historia"])
    dados |= {"id": id, "competencias": ",".join(v for c, v in campos if c == "competencias")}
    _, faltas = await servico.salvar_historia(request.state.banco, dados)
    return ir(f"/historias/{id}" if faltas else "/historias")


@rotas.get("/reais", response_class=HTMLResponse)
async def reais(request: Request) -> str:
    banco = request.state.banco
    lista = await banco.ler("SELECT * FROM pergunta_real ORDER BY dia DESC, id")
    itens = await banco.ler("SELECT id, nome FROM item_perfil ORDER BY nome")
    return paginas.reais(lista, itens, agora(request).date().isoformat())


@rotas.post("/reais")
async def registrar_real(request: Request, campos: Campos) -> RedirectResponse:
    dados = textos(campos, servico.TABELAS["pergunta_real"])
    dados |= {"id": str(uuid.uuid4()), "item_id": dados["item_id"] or None}
    dados["dia"] = date.fromisoformat(dados["dia"]).isoformat()
    await request.state.banco.gravar(servico.inserir("pergunta_real", [dados]))
    return ir("/reais")


@rotas.post("/reais/{id}")
async def melhorar_real(request: Request, id: IdNoCaminho, campos: Campos) -> RedirectResponse:
    dados = textos(campos, ["melhorada"]) | {"id": id}
    sql = "UPDATE pergunta_real SET melhorada = ?1 ->> 'melhorada' WHERE id = ?1 ->> 'id'"
    await request.state.banco.gravar((sql, dados))
    return ir("/reais")


@rotas.get("/simulado", response_class=HTMLResponse)
async def simulados(request: Request) -> str:
    banco = request.state.banco
    lista = await banco.ler(
        """SELECT s.*, v.nome AS vaga, json_array_length(s.cartoes) AS total,
             (SELECT count(DISTINCT cartao_id) FROM tentativa t WHERE t.simulado_id = s.id) AS feitos
           FROM simulado s LEFT JOIN vaga v ON v.id = s.vaga_id
           ORDER BY s.inicio DESC LIMIT 30"""
    )
    return paginas.simulados(lista, await banco.ler("SELECT id, nome FROM vaga ORDER BY ate DESC"))


@rotas.post("/simulado")
async def comecar_simulado(request: Request, campos: Campos) -> RedirectResponse:
    id, inicio = str(uuid.uuid4()), agora(request).isoformat(timespec="seconds")
    dados = dict(campos)
    formato = dados.get("formato", "codigo")
    if formato not in paginas.FORMATOS:
        raise HTTPException(422, "formato desconhecido")
    await servico.abrir_simulado(request.state.banco, id, inicio, dados.get("vaga_id") or None, formato)
    return ir(f"/simulado/{id}")


@rotas.get("/simulado/{id}", response_class=HTMLResponse)
async def simulado(request: Request, id: IdNoCaminho) -> str:
    s = await servico.simulado(request.state.banco, id)
    decorrido = agora(request) - datetime.fromisoformat(s["inicio"])
    return paginas.simulado(s, 45 - int(decorrido.total_seconds() // 60), decorrido > servico.PRAZO_DO_SIMULADO)


@rotas.post("/simulado/{id}/encerrar")
async def encerrar_simulado(request: Request, id: IdNoCaminho) -> RedirectResponse:
    sql = "UPDATE simulado SET fim = ?1 ->> 'fim' WHERE id = ?1 ->> 'id' AND fim IS NULL"
    dados = {"id": id, "fim": agora(request).isoformat(timespec="seconds")}
    await request.state.banco.gravar((sql, dados))
    return ir(f"/simulado/{id}")


def criar_app(ambiente: Callable[[Request], Ambiente]) -> FastAPI:
    app = FastAPI(title="Juno", docs_url=None, redoc_url=None, openapi_url=None)

    @app.middleware("http")
    async def preparar(request: Request, seguir: Callable) -> object:
        a = ambiente(request)
        if len(a.hash_do_token) != 64:
            return JSONResponse({"detail": "JUNO_TOKEN_HASH não configurado"}, 503)
        tamanho = request.headers.get("content-length", "")
        if request.method != "GET" and (not tamanho.isdecimal() or "transfer-encoding" in request.headers):
            return JSONResponse({"detail": "informe Content-Length"}, 411)
        request.state.banco, request.state.hash, request.state.fuso = a.banco, a.hash_do_token, a.fuso
        tamanho = int(tamanho or 0)
        if tamanho > LIMITE_DO_CORPO or (tamanho > LIMITE_SEM_LOGIN and not acesso.identificado(request)):
            return JSONResponse({"detail": "corpo grande demais"}, 413)
        resposta = await seguir(request)
        resposta.headers.update(CABECALHOS)
        if request.url.path == "/static/executor.js":
            resposta.headers["Content-Security-Policy"] = CSP_DO_EXECUTOR
        return resposta

    @app.get("/entrar", response_class=HTMLResponse)
    async def pagina_de_entrada() -> str:
        return paginas.entrar()

    @app.post("/entrar")
    async def entrar(request: Request, campos: Campos) -> object:
        if not acesso.confere(dict(campos).get("token", "").strip(), request.state.hash):
            return HTMLResponse(paginas.entrar("Token incorreto."), 401)
        resposta = ir("/")
        resposta.set_cookie(
            acesso.nome_do_cookie(request.state.hash),
            acesso.criar_sessao(request.state.hash),
            max_age=acesso.DURACAO,
            httponly=True,
            samesite="strict",
            secure=request.url.hostname not in ("127.0.0.1", "localhost"),
        )
        return resposta

    app.include_router(rotas)

    def falha(codigo: int, mensagem: str | None = None) -> Callable:
        async def responder(request: Request, erro: Exception) -> Response:
            texto = mensagem or str(getattr(erro, "detail", erro))
            situacao = getattr(erro, "status_code", codigo)
            if situacao == 303:
                return RedirectResponse(erro.headers["Location"], 303)
            if request.url.path.startswith("/api/"):
                return JSONResponse({"detail": texto}, situacao)
            return HTMLResponse(paginas.erro(texto), situacao)

        return responder

    app.add_exception_handler(StarletteHTTPException, falha(500))
    app.add_exception_handler(servico.NaoEncontrado, falha(404, "Não encontrado."))
    app.add_exception_handler(Conflito, falha(409))
    for tipo in (RequestValidationError, ValueError, KeyError, OverflowError):
        app.add_exception_handler(tipo, falha(422, "Dado inválido ou ausente."))
    return app
