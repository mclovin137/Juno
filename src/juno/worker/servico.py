"""Casos de uso: lê e grava no banco e delega as regras ao núcleo."""

import json
from collections.abc import Mapping
from datetime import date, datetime, timedelta

from juno.nucleo.agenda import Tentativa, limitar_nota, refazer
from juno.nucleo.dia import LONGA, MINUTOS, Atividade, Cartao, montar
from juno.nucleo.entrevista import avaliar_star, resumir, roteirizar, sortear
from juno.nucleo.texto import simplificar
from juno.worker.banco import Banco, Comando, Conflito

POR_PAGINA = 25
PRAZO_DO_SIMULADO = timedelta(minutes=60)  # 45 de treino e uma folga

# Ordem de importação: quem é referenciado vem antes.
TABELAS = {
    "item_perfil": ("id", "nome", "trilha", "ordem", "nivel_prova"),
    "cartao": ("id", "tipo", "item_id", "posicao", "versao", "conteudo", "ativo"),
    "vaga": ("id", "nome", "itens", "ate"),
    "simulado": ("id", "dia", "inicio", "fim", "vaga_id", "cartoes", "formato"),
    "tentativa": (
        *("id", "cartao_id", "tipo", "linguagem", "minutos", "passou"),
        *("nota", "dia", "criada_em", "moveu", "simulado_id"),
    ),
    "agenda": (
        *("cartao_id", "repeticoes", "intervalo", "facilidade"),
        *("proxima", "proxima_linguagem"),
    ),
    "historia": (
        *("id", "titulo", "situacao", "tarefa", "acao", "resultado"),
        *("evidencia", "competencias", "estado"),
    ),
    "pergunta_real": ("id", "texto", "item_id", "dia", "resposta", "melhorada"),
}


class NaoEncontrado(Exception):
    pass


def inserir(tabela: str, linhas: list[dict], atualizar: bool = False) -> Comando:
    """Nomes de tabela e coluna vêm de TABELAS; os valores, do parâmetro JSON."""
    colunas = TABELAS[tabela]
    campos = ", ".join(f"value ->> '{c}'" for c in colunas)
    sql = f"INSERT INTO {tabela} ({', '.join(colunas)}) SELECT {campos} FROM json_each(?1) WHERE 1"  # nosec B608
    if atualizar:
        novos = ", ".join(f"{c} = excluded.{c}" for c in colunas[1:])
        sql += f" ON CONFLICT ({colunas[0]}) DO UPDATE SET {novos}"  # nosec B608
    return sql, linhas


async def cartao(banco: Banco, id: str) -> dict:
    linhas = await banco.ler(
        """SELECT c.*, i.nome AS item, i.nivel_prova, a.proxima, a.proxima_linguagem,
             (SELECT count(*) FROM tentativa t WHERE t.cartao_id = c.id) AS tentativas
           FROM cartao c LEFT JOIN item_perfil i ON i.id = c.item_id
           LEFT JOIN agenda a ON a.cartao_id = c.id WHERE c.id = ?1 ->> 'id'""",
        {"id": id},
    )
    if not linhas:
        raise NaoEncontrado(id)
    c = linhas[0]
    c["conteudo"] = json.loads(c["conteudo"])
    linguagens = c["conteudo"].get("linguagens") or [None]
    c["proxima_linguagem"] = c["proxima_linguagem"] or linguagens[0]
    return c


async def registrar(banco: Banco, nova: dict) -> dict:
    """Grava a tentativa e refaz a agenda do cartão. Reenviar o mesmo id não muda nada."""
    try:
        return await _registrar(banco, nova)
    except Conflito:
        # Outro pedido gravou o mesmo id entre a leitura e a escrita: a segunda vez responde como repetida.
        return await _registrar(banco, nova)


async def _registrar(banco: Banco, nova: dict) -> dict:
    c = await cartao(banco, nova["cartao_id"])
    antigas = await banco.ler(
        "SELECT * FROM tentativa WHERE cartao_id = ?1 ->> 'id' ORDER BY dia, criada_em, id",
        {"id": c["id"]},
    )
    repetida = next((t for t in antigas if t["id"] == nova["id"]), None)
    if repetida:
        return {
            "nota": repetida["nota"],
            "proxima": c["proxima"],
            "repetida": True,
            "simulado": repetida["simulado_id"],
        }
    # Vale pelo horário, e não pelo dia: o simulado pode cruzar a meia-noite, e o esquecido não captura o treino.
    desde = datetime.fromisoformat(nova["criada_em"]) - PRAZO_DO_SIMULADO
    abertos = await banco.ler(
        """SELECT id FROM simulado WHERE fim IS NULL AND ?1 ->> 'tipo' != 'relembrar'
           AND inicio BETWEEN ?1 ->> 'desde' AND ?1 ->> 'criada_em'
           AND ?1 ->> 'cartao_id' IN (SELECT value FROM json_each(cartoes))""",
        {**nova, "desde": desde.isoformat(timespec="seconds")},
    )
    nova = {
        **nova,
        "nota": limitar_nota(nova["nota"], nova["passou"]),
        "passou": None if nova["passou"] is None else int(nova["passou"]),
        "simulado_id": abertos[0]["id"] if abertos else None,
        "moveu": 0,
    }
    if c["tipo"] == "comportamental":
        await banco.gravar(inserir("tentativa", [nova]))
        return {"nota": nova["nota"], "proxima": None, "repetida": False, "simulado": nova["simulado_id"]}
    todas = sorted([*antigas, nova], key=lambda t: (t["dia"], t["criada_em"], t["id"]))
    agenda, moveram = refazer(
        [
            Tentativa(
                t["tipo"],
                t["nota"],
                date.fromisoformat(t["dia"]),
                t["linguagem"],
                None if t["passou"] is None else bool(t["passou"]),
            )
            for t in todas
        ],
        c["conteudo"].get("linguagens", ()),
    )
    assert agenda.proxima  # a primeira tentativa sempre move a agenda  # nosec B101
    mudaram = [{"id": t["id"], "moveu": int(m)} for t, m in zip(todas, moveram, strict=True) if t["moveu"] != int(m)]
    linha = {"cartao_id": c["id"], **vars(agenda), "proxima": agenda.proxima.isoformat()}
    await banco.gravar(
        inserir("tentativa", [nova]),
        (
            """UPDATE tentativa SET moveu = m.value ->> 'moveu' FROM json_each(?1) m
               WHERE tentativa.id = m.value ->> 'id'""",
            mudaram,
        ),
        inserir("agenda", [linha], atualizar=True),
    )
    return {"nota": nova["nota"], "proxima": linha["proxima"], "repetida": False, "simulado": nova["simulado_id"]}


async def foco(banco: Banco, dia: date) -> list[str]:
    vagas = await banco.ler("SELECT itens FROM vaga WHERE ate >= ?1 ->> 'dia'", {"dia": dia.isoformat()})
    return [item for v in vagas for item in json.loads(v["itens"])]


async def hoje(banco: Banco, dia: date, minutos: int) -> list[dict]:
    linhas = await banco.ler(
        """SELECT c.id, c.tipo, c.item_id, c.posicao, c.conteudo ->> 'titulo' AS titulo,
             coalesce(i.nome, c.conteudo ->> 'padrao') AS assunto, coalesce(i.ordem, 1) AS ordem,
             a.proxima, a.proxima_linguagem, c.conteudo ->> '$.linguagens[0]' AS primeira,
             c.conteudo ->> 'minutos' AS minutos, c.conteudo ->> 'forma' AS forma
           FROM cartao c LEFT JOIN item_perfil i ON i.id = c.item_id
           LEFT JOIN agenda a ON a.cartao_id = c.id
           WHERE c.ativo = 1 AND c.tipo != 'comportamental'"""
    )
    feitas = await banco.ler(
        """SELECT t.cartao_id, t.tipo, c.conteudo ->> 'minutos' AS minutos,
             NOT EXISTS (SELECT 1 FROM tentativa a WHERE a.cartao_id = t.cartao_id AND a.dia < t.dia) AS nova
           FROM tentativa t JOIN cartao c ON c.id = t.cartao_id WHERE t.dia = ?1 ->> 'dia' AND moveu = 1 AND simulado_id IS NULL""",
        {"dia": dia.isoformat()},
    )
    em_foco = await foco(banco, dia)
    cartoes = [
        Cartao(
            c["id"],
            c["tipo"],
            0 if c["item_id"] in em_foco else c["ordem"],
            c["posicao"],
            date.fromisoformat(c["proxima"]) if c["proxima"] else None,
            c["minutos"] or MINUTOS["pergunta"],
        )
        for c in linhas
    ]
    por_id = {c["id"]: c for c in linhas}
    plano = montar(
        cartoes,
        dia,
        minutos,
        [Atividade(f["cartao_id"], f["tipo"], bool(f["nova"]), f["minutos"] or MINUTOS[f["tipo"]]) for f in feitas],
    )
    return [
        {
            "id": a.cartao,
            "atividade": a.tipo,
            "forma": por_id[a.cartao]["forma"],
            "minutos": a.minutos,
            "nova": a.nova,
            "titulo": por_id[a.cartao]["titulo"],
            "assunto": por_id[a.cartao]["assunto"],
            "linguagem": por_id[a.cartao]["proxima_linguagem"] or por_id[a.cartao]["primeira"],
        }
        for a in plano
    ]


async def desenhos_esperando(banco: Banco, dia: date) -> int:
    linhas = await banco.ler(
        """SELECT count(*) AS n FROM agenda a JOIN cartao c ON c.id = a.cartao_id
           WHERE c.ativo = 1 AND a.proxima <= ?1 ->> 'dia' AND c.conteudo ->> 'minutos' >= ?1 ->> 'longa'""",
        {"dia": dia.isoformat(), "longa": LONGA},
    )
    return linhas[0]["n"]


async def estudar(banco: Banco, assunto: str, busca: str, pagina: int = 1) -> tuple[list[dict], int]:
    """Uma página de perguntas com respostas, e o total. Não registra tentativa nem mexe na agenda."""
    linhas = await banco.ler(
        """SELECT c.id, json_remove(c.conteudo, '$.busca') AS conteudo, coalesce(i.nome, 'Conversa') AS item,
             count(*) OVER () AS total
           FROM cartao c LEFT JOIN item_perfil i ON i.id = c.item_id
           WHERE c.ativo = 1 AND c.tipo != 'problema'
             AND (?1 ->> 'assunto' = '' OR coalesce(i.trilha, 'Conversa') = ?1 ->> 'assunto')
             AND (?1 ->> 'busca' = '' OR instr(c.conteudo ->> 'busca', ?1 ->> 'busca') > 0)
           ORDER BY coalesce(i.ordem, 0), i.trilha, i.rowid, c.tipo DESC, c.posicao, c.id
           LIMIT ?1 ->> 'limite' OFFSET ?1 ->> 'pular'""",
        {
            "assunto": assunto,
            "busca": simplificar(busca),
            "limite": POR_PAGINA,
            "pular": POR_PAGINA * (pagina - 1),
        },
    )
    return [{**x, "conteudo": json.loads(x["conteudo"])} for x in linhas], linhas[0]["total"] if linhas else 0


async def cobertura(banco: Banco) -> list[dict]:
    """Um item está coberto quando todas as perguntas ativas dele foram respondidas."""
    return await banco.ler(
        """SELECT i.*, count(c.id) AS perguntas, count(a.cartao_id) AS vistas,
             coalesce(sum(a.repeticoes >= 2), 0) AS firmes
           FROM item_perfil i
           LEFT JOIN cartao c ON c.item_id = i.id AND c.ativo = 1 AND c.tipo = 'pergunta'
           LEFT JOIN agenda a ON a.cartao_id = c.id
           GROUP BY i.id ORDER BY i.ordem, i.trilha, i.rowid"""
    )


async def desempenho(banco: Banco) -> list[dict]:
    """Acerto (nota 3 ou mais) e tempo por padrão e por trilha, do mais fraco ao mais forte."""
    return await banco.ler(
        """SELECT CASE WHEN c.tipo = 'problema' THEN 'padrão' ELSE 'trilha' END AS grupo,
             coalesce(c.conteudo ->> 'padrao', i.trilha) AS nome, count(*) AS tentativas,
             round(100.0 * avg(t.nota >= 3)) AS acerto, round(avg(t.minutos), 1) AS minutos
           FROM tentativa t JOIN cartao c ON c.id = t.cartao_id
           LEFT JOIN item_perfil i ON i.id = c.item_id
           WHERE t.tipo != 'comportamental' GROUP BY 1, 2 ORDER BY acerto, tentativas DESC, 2"""
    )


async def publicar(banco: Banco, itens: list[dict], cartoes: list[dict], ids: list[str]) -> None:
    ativo = "id IN (SELECT value FROM json_each(?1))"
    await banco.gravar(
        inserir("item_perfil", itens, atualizar=True),
        inserir("cartao", [{**c, "ativo": 1} for c in cartoes], atualizar=True),
        (f"UPDATE cartao SET ativo = {ativo} WHERE ativo != ({ativo})", ids),  # nosec B608
    )


async def exportar(banco: Banco, tabela: str) -> list[dict]:
    colunas = TABELAS[tabela]
    return await banco.ler(f"SELECT {', '.join(colunas)} FROM {tabela} ORDER BY {colunas[0]}")  # nosec B608


async def importar(banco: Banco, tabela: str, linhas: list[dict]) -> None:
    """Pula linha idêntica à que já existe, para retomar uma importação; linha diferente é conflito."""
    # Exportação antiga pode não ter uma coluna nova: ela entra vazia.
    linhas = [{c: linha.get(c) for c in TABELAS[tabela]} for linha in linhas]
    chave = TABELAS[tabela][0]
    ids = [linha[chave] for linha in linhas]
    colunas = ", ".join(TABELAS[tabela])
    sql = f"SELECT {colunas} FROM {tabela} WHERE {chave} IN (SELECT value FROM json_each(?1))"  # nosec B608
    existentes = {linha[chave]: linha for linha in await banco.ler(sql, ids)}
    if any(existentes.get(linha[chave], linha) != linha for linha in linhas):
        raise Conflito(f"{tabela} já tem dados diferentes")
    await banco.gravar(inserir(tabela, [linha for linha in linhas if linha[chave] not in existentes]))


async def salvar_historia(banco: Banco, campos: Mapping[str, str]) -> tuple[str, list[str]]:
    estado, faltas = avaliar_star(campos)
    await banco.gravar(inserir("historia", [{**campos, "estado": estado}], atualizar=True))
    return estado, faltas


async def abrir_simulado(banco: Banco, id: str, agora: str, vaga_id: str | None, formato: str) -> None:
    cartoes = await banco.ler(
        """SELECT id, tipo, item_id, json_extract(conteudo, '$.roteiros.' || (?1 ->> 'formato')) AS ordem,
             conteudo ->> 'roteiros' IS NOT NULL AS de_roteiro FROM cartao WHERE ativo = 1
             AND coalesce(conteudo ->> 'minutos', 0) < ?1 ->> 'longa'""",
        {"formato": formato, "longa": LONGA},
    )
    vagas = await banco.ler("SELECT itens FROM vaga WHERE id = ?1 ->> 'id'", {"id": vaga_id})
    itens = json.loads(vagas[0]["itens"]) if vagas else []
    if formato == "codigo":
        escolha = sortear([c for c in cartoes if not c["de_roteiro"]], id, itens)
    else:
        escolha = roteirizar(cartoes, id, formato == "tecnica", itens)
    linha = {"id": id, "dia": agora[:10], "inicio": agora, "fim": None}
    linha |= {"vaga_id": vaga_id if vagas else None, "cartoes": json.dumps(escolha), "formato": formato}
    await banco.gravar(
        ("UPDATE simulado SET fim = ?1 ->> 'agora' WHERE fim IS NULL", {"agora": agora}),
        inserir("simulado", [linha]),
    )


async def simulado(banco: Banco, id: str) -> dict:
    linhas = await banco.ler(
        """SELECT s.*, v.nome AS vaga FROM simulado s LEFT JOIN vaga v ON v.id = s.vaga_id
           WHERE s.id = ?1 ->> 'id'""",
        {"id": id},
    )
    if not linhas:
        raise NaoEncontrado(id)
    tentativas = await banco.ler(
        "SELECT * FROM tentativa WHERE simulado_id = ?1 ->> 'id' ORDER BY criada_em", {"id": id}
    )
    previstos = json.loads(linhas[0]["cartoes"])
    titulos = await banco.ler(
        """SELECT id, tipo, conteudo ->> 'titulo' AS titulo FROM cartao
           WHERE id IN (SELECT value FROM json_each(?1))""",
        previstos,
    )
    ordem = sorted(titulos, key=lambda c: previstos.index(c["id"]))
    feitos = {t["cartao_id"] for t in tentativas}
    return {**linhas[0], "itens": ordem, "feitos": feitos, "resumo": resumir(previstos, tentativas)}
