"""Comandos do Juno no terminal."""

import json
import os
import secrets
import time
import uuid
from collections.abc import Iterator
from datetime import UTC, datetime
from pathlib import Path
from typing import Annotated
from urllib.parse import urlsplit

import httpx
import typer

from juno.cli import acervo, demonstracao
from juno.cli.cliente import PASTA, Cliente, Fila, Indisponivel, Recusado, configuracao, gravar_privado, ler_json
from juno.cli.executar import Falha, SemFerramenta, executar
from juno.nucleo.agenda import limitar_nota
from juno.worker.acesso import resumo
from juno.worker.servico import TABELAS

app = typer.Typer(help="Treino para entrevistas.", no_args_is_help=True, pretty_exceptions_show_locals=False)
LOCAIS = ("localhost", "127.0.0.1", "::1")
Existente = Annotated[Path, typer.Argument(exists=True, dir_okay=False)]
LOTE = 500_000  # metade do limite de corpo do servidor
SESSAO = PASTA / "sessao.json"


def sair(mensagem: str) -> None:
    typer.secho(mensagem, fg="red", err=True)
    raise typer.Exit(1)


def conectar() -> Cliente:
    cliente = Cliente()
    # O acervo vem antes da fila: a tentativa precisa encontrar o cartão.
    if cliente.local and not cliente.pedir("GET", "/api/acervo"):
        enviar_acervo(cliente)
    respostas, recusas = Fila().enviar(cliente)
    if respostas:
        typer.echo(f"{len(respostas)} tentativas pendentes enviadas.")
    for recusa in recusas:
        typer.secho(f"Recusada e guardada (juno reenviar tenta de novo): {recusa}", fg="yellow")
    return cliente


def enviar_acervo(cliente: Cliente) -> int:
    atuais, cartoes = cliente.pedir("GET", "/api/acervo"), acervo.cartoes()
    mudaram = [c for c in cartoes if atuais.get(c["id"]) != c["versao"]]
    ids = [c["id"] for c in cartoes]
    itens = acervo.itens()
    for i in range(0, max(1, len(mudaram)), 25):
        # Só o último lote desativa os cartões que saíram do acervo.
        ultimo = i + 25 >= len(mudaram)
        corpo = {"itens": itens if i == 0 else [], "cartoes": mudaram[i : i + 25]}
        cliente.pedir("POST", "/api/acervo", {**corpo, "ids": ids if ultimo else [*atuais, *ids]})
    return len(mudaram)


@app.command()
def hoje(minutos: Annotated[int, typer.Option(min=5, max=240, help="Tempo disponível.")] = 45) -> None:
    """Mostra o que cabe no tempo do dia."""
    atividades = conectar().pedir("GET", f"/api/hoje?minutos={minutos}")
    if not atividades:
        typer.echo("Nada mais cabe no tempo de hoje.")
    for a in atividades:
        extra = f" ({a['linguagem']}): juno treinar {a['id']}" if a["atividade"] == "resolver" else ""
        typer.echo(f"{a['minutos']:>3} min  {a['atividade']:<10} {a['assunto']}: {a['titulo']}{extra}")
    if any(a["atividade"] != "resolver" for a in atividades):
        typer.echo("\nPerguntas e revisões curtas: abra o Juno no navegador (juno servir, se for local).")


@app.command()
def treinar(
    problema: Annotated[str, typer.Argument(help="Sem valor, usa o problema do dia.")] = "",
    linguagem: Annotated[str, typer.Option(help="Padrão: a linguagem da vez.")] = "",
    pasta: Annotated[Path, typer.Option(help="Onde criar o arquivo.")] = Path("juno-treino"),
    minutos: Annotated[int, typer.Option(min=5, max=240, help="Tempo do dia, para escolher o problema.")] = 45,
) -> None:
    """Cria o arquivo do problema na linguagem da vez e liga o cronômetro."""
    todos = acervo.problemas()
    try:
        cliente = conectar()
        if not problema:
            dia = [a for a in cliente.pedir("GET", f"/api/hoje?minutos={minutos}") if a["atividade"] == "resolver"]
            if not dia:
                sair("Hoje não há problema para resolver. Informe um: juno treinar <problema>.")
            problema = dia[0]["id"]
        if problema in todos and not linguagem:
            linguagem = cliente.pedir("GET", f"/api/cartoes/{problema}")["proxima_linguagem"]
    except Indisponivel as erro:
        typer.secho(f"Seguindo sem o servidor: {erro}. O resultado sobe depois.", fg="yellow")
    if problema not in todos:
        sair("Problema desconhecido. Opções: " + ", ".join(todos))
    p = todos[problema]
    linguagem = linguagem or p.linguagens[0]
    if linguagem not in p.linguagens:
        sair(f"{problema} aceita: {', '.join(p.linguagens)}.")
    arquivo = pasta / problema / acervo.ARQUIVO[linguagem]
    sessao = {"problema": problema, "linguagem": linguagem, "arquivo": str(arquivo.resolve())}
    aberta = ler_json(SESSAO, {})
    if arquivo.exists() and sessao.items() <= aberta.items():
        typer.echo("Este treino já está aberto: o arquivo e o cronômetro continuam.")
    else:
        if arquivo.exists():
            # Recomeça do zero, senão a revisão viria com a resposta pronta.
            antigo = arquivo.with_stem(f"{arquivo.stem}-{datetime.now():%Y%m%d-%H%M%S}")
            arquivo.rename(antigo)
            typer.echo(f"Sua versão anterior ficou em {antigo}.")
        arquivo.parent.mkdir(parents=True, exist_ok=True)
        arquivo.write_text(p.dados["modelos"][linguagem], encoding="utf-8")
        gravar_privado(SESSAO, {**sessao, "inicio": time.time()})
    typer.secho(p.dados["titulo"], bold=True)
    typer.echo((p.pasta / "enunciado.md").read_text(encoding="utf-8"))
    typer.echo(f"Escreva em {arquivo} e rode: juno testar")


@app.command()
def testar(
    nota: Annotated[int | None, typer.Option(min=0, max=5, help="Registra sem perguntar.")] = None,
) -> None:
    """Roda os casos, pede a nota e registra a tentativa."""
    s = ler_json(SESSAO, None) or sair("Nenhum treino aberto. Comece com: juno treinar")
    p = acervo.problemas()[s["problema"]]
    minutos = min(600, (time.time() - s["inicio"]) / 60)
    try:
        r = executar(Path(s["arquivo"]), p.casos, s["linguagem"])
        passou = r.passou
        typer.secho(f"{r.passaram} de {r.total} casos em {r.ms:.0f} ms.", fg="green" if passou else "red")
        typer.echo("\n".join(r.falhas[:3]))
    except SemFerramenta as erro:
        sair(f"{erro} Nada foi registrado e o treino continua aberto.")
    except Falha as falha:
        passou = False
        typer.secho(str(falha), fg="red")
    if nota is None:
        if not passou and not typer.confirm("Encerrar assim mesmo? A nota máxima é 2", default=False):
            typer.echo("O cronômetro continua. Corrija e rode juno testar.")
            return
        maxima = 5 if passou else 2
        while nota is None or not 0 <= nota <= maxima:
            nota = typer.prompt(f"Nota de 0 (branco) a {maxima}", type=int)
    tentativa = {
        "id": str(uuid.uuid4()),
        "cartao_id": p.id,
        "tipo": "resolver",
        "linguagem": s["linguagem"],
        "minutos": round(minutos, 1),
        "passou": passou,
        "nota": limitar_nota(nota, passou),
        "feita_em": datetime.now(UTC).isoformat(timespec="seconds"),
    }
    # Grava antes de enviar: se algo cair no caminho, a tentativa não se perde.
    fila = Fila()
    fila.acrescentar(tentativa)
    SESSAO.unlink()
    respostas, recusas = fila.enviar(Cliente())
    for recusa in recusas:
        typer.secho(f"O servidor recusou, e ficou guardada: {recusa}", fg="red")
    if minha := respostas.get(tentativa["id"]):
        typer.echo(f"Registrado: nota {minha['nota']}, volta em {minha['proxima']}.")
    elif not recusas:
        typer.secho("O servidor não respondeu: guardado, sobe na próxima execução.", fg="yellow")
    typer.echo("Os casos não conferem a complexidade. Compare a sua com a de referência.")
    typer.echo(f"Abordagem: {p.dados['abordagem']} ({p.dados['complexidade']})")
    typer.echo(f"Solução de referência: {p.solucao(s['linguagem'])}")


@app.command()
def reenviar() -> None:
    """Tenta enviar de novo as tentativas que o servidor recusou."""
    typer.echo(f"{Fila().devolver_recusadas()} tentativas devolvidas à fila.")
    conectar()


@app.command()
def publicar() -> None:
    """Envia ao banco os cartões que mudaram no acervo."""
    typer.echo(f"{enviar_acervo(conectar())} cartões atualizados.")


@app.command()
def exportar(arquivo: Path) -> None:
    """Salva todos os dados num arquivo JSON."""
    if arquivo.resolve().is_relative_to(acervo.RAIZ):
        sair("O arquivo tem dados pessoais. Salve fora da pasta do repositório.")
    cliente = conectar()
    dados = {t: cliente.pedir("GET", f"/api/dados/{t}") for t in TABELAS}
    gravar_privado(arquivo, dados)
    typer.echo(f"{sum(map(len, dados.values()))} registros em {arquivo}. Ele tem dados pessoais.")


def lotes(linhas: list[dict]) -> Iterator[list[dict]]:
    """Divide pelo tamanho em bytes, para nenhum lote passar do limite do servidor."""
    lote, tamanho = [], 0
    for linha in linhas:
        bytes_da_linha = len(json.dumps(linha))
        if lote and tamanho + bytes_da_linha > LOTE:
            yield lote
            lote, tamanho = [], 0
        lote.append(linha)
        tamanho += bytes_da_linha
    if lote:
        yield lote


@app.command()
def importar(arquivo: Existente) -> None:
    """Devolve os dados exportados a um banco vazio. Se cair no meio, rode de novo."""
    try:
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        dados = {t: [{c: linha.get(c) for c in TABELAS[t]} for linha in dados[t]] for t in TABELAS}
    except (ValueError, KeyError, TypeError, AttributeError):
        sair("O arquivo não é uma exportação do Juno.")
    cliente = Cliente()
    for tabela in TABELAS:
        if any(linha not in dados[tabela] for linha in cliente.pedir("GET", f"/api/dados/{tabela}")):
            sair("O banco de destino já tem outros dados. Nada foi alterado.")
    for tabela in TABELAS:
        for lote in lotes(dados[tabela]):
            cliente.pedir("POST", f"/api/dados/{tabela}", lote)
    typer.echo(f"{sum(map(len, dados.values()))} registros importados.")


@app.command()
def configurar(url: str) -> None:
    """Liga a linha de comando ao Juno publicado. Use juno configurar local para voltar."""
    destino = "" if url == "local" else url.rstrip("/")
    if destino and urlsplit(destino).scheme != "https" and urlsplit(destino).hostname not in LOCAIS:
        sair("Use um endereço https: o token vai em cada pedido.")
    token = typer.prompt("Token", hide_input=True) if destino else secrets.token_urlsafe(32)
    gravar_privado(PASTA / "config.json", {"url": destino, "token": token.strip()})
    typer.echo("Configurado.")


@app.command()
def token(novo: Annotated[bool, typer.Option(help="Gera um token para a nuvem.")] = False) -> None:
    """Mostra o token de login. Com --novo, gera outro e mostra o hash para o Worker."""
    valor = secrets.token_urlsafe(32) if novo else configuracao()["token"]
    typer.echo(f"Token: {valor}" + (f"\nJUNO_TOKEN_HASH: {resumo(valor)}" if novo else ""))


@app.command()
def servir(porta: int = 8000) -> None:
    """Abre as páginas neste computador, com o banco local."""
    if not Cliente().local:
        sair("O Juno está ligado à nuvem. Abra o endereço publicado.")
    conectar()
    demonstracao.servir(configuracao()["token"], porta)


@app.command()
def demo(porta: int = 8001) -> None:
    """Abre uma demonstração com dados fictícios, sem tocar nos seus."""
    demonstracao.demonstrar(porta)


@app.command()
def curriculo(
    arquivo: Existente,
    modelo: Annotated[str, typer.Option(help="Modelo instalado no servidor local.")] = "qwen3:8b",
    servidor: Annotated[
        str, typer.Option(help="API compatível com OpenAI, só neste computador.")
    ] = "http://localhost:11434",
) -> None:
    """Comenta o currículo com um modelo local. O texto não sai do computador.

    Com a Íris local, use --servidor http://localhost:8088 --modelo revisao e a chave em JUNO_CHAVE_MODELO.
    """
    if urlsplit(servidor).hostname not in LOCAIS:
        sair("O currículo tem dados pessoais: só aceito um modelo neste computador.")
    pedido = (acervo.ACERVO / "revisao_de_curriculo.md").read_text(encoding="utf-8")
    mensagens = [
        {"role": "system", "content": pedido},
        {"role": "user", "content": arquivo.read_text(encoding="utf-8")},
    ]
    chave = os.environ.get("JUNO_CHAVE_MODELO")
    cabecalhos = {"Authorization": f"Bearer {chave}"} if chave else {}
    try:
        # trust_env=False: um proxy do ambiente levaria o texto para fora.
        with httpx.Client(trust_env=False, timeout=300) as c:
            r = c.post(
                f"{servidor}/v1/chat/completions", json={"model": modelo, "messages": mensagens}, headers=cabecalhos
            )
        r.raise_for_status()
    except httpx.HTTPError as erro:
        sair(f"O modelo local não respondeu ({erro}). Confira se o servidor está aberto e tem {modelo}.")
    # A Íris responde 202 quando guarda o pedido para depois: ainda não há comentário para mostrar.
    if r.status_code != 200 or "choices" not in r.json():
        sair("Nenhum modelo está livre agora. Tente de novo mais tarde.")
    typer.echo(r.json()["choices"][0]["message"]["content"])


def main() -> None:
    try:
        app()
    except (Indisponivel, Recusado) as erro:
        typer.secho(f"Não deu para falar com o Juno: {erro}", fg="red", err=True)
        raise SystemExit(1) from None
