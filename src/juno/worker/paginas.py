"""Páginas do Juno. Só apresentação: recebem dados prontos e devolvem HTML."""

from collections.abc import Sequence
from urllib.parse import urlencode

from juno.nucleo.entrevista import CAMPOS, ROTULOS
from juno.worker.html import Marcacao, h, juntar

MENU = {
    "/": "Hoje",
    "/estudar": "Estudar",
    "/progresso": "Progresso",
    "/historias": "Histórias",
    "/reais": "Reais",
    "/simulado": "Simulado",
}
NOTAS = ("Branco", "Errei", "Quase", "Difícil", "Bem", "Fácil")
PROVA = {
    "profissional": "Você usou no trabalho. Pode contar o caso.",
    "pessoal": "Uso em projeto pessoal. Diga isso na resposta.",
    "estudo": "Só estudo. Não prometa experiência.",
    "a_confirmar": "Nível de uso a confirmar em acervo/perfil.toml.",
}
FORMA = {"codigo": "Ler e achar o defeito", "desenho": "Desenhar"}
ATIVIDADE = {"pergunta": "Responder", "relembrar": "Relembrar", "resolver": "Resolver"}
ROTULO_DO_TIPO = {"problema": "código", "pergunta": "técnica", "comportamental": "conversa"}
FORMATOS = {
    "codigo": "Código e perguntas",
    "tecnica": "Conversa técnica",
    "rh": "Conversa com o RH",
}
PEDIDO = {
    "codigo": "Diga em voz alta o defeito, o efeito dele e a correção.",
    "desenho": "Desenhe no papel, falando em voz alta: 5 minutos para requisitos e contas, 10 para o desenho, 5 para falhas.",
}
LIMITE_DO_TEXTO = 4000
LINGUAGEM = {"java": "Java", "python": "Python", "sql": "SQL", "typescript": "TypeScript"}


def pagina(titulo: str, *corpo: object, atual: str = "", scripts: Sequence[str] = ()) -> str:
    menu = [h("a", nome, href=url, aria_current="page" if url == atual else None) for url, nome in MENU.items()]
    cabeca = h(
        "head",
        h("meta", charset="utf-8"),
        h("meta", name="viewport", content="width=device-width, initial-scale=1"),
        h("title", f"{titulo} · Juno"),
        h("link", rel="stylesheet", href="/static/juno.css"),
        [h("script", src=s, defer=True) for s in ("/static/juno.js", *scripts)],
    )
    nav = h("nav", menu, aria_label="Principal") if atual else None
    corpo_html = h("body", nav, h("main", h("h1", titulo), corpo))
    return "<!doctype html>" + h("html", cabeca, corpo_html, lang="pt-BR")


def formulario(acao: str, *campos: object, **atributos: object) -> Marcacao:
    return h("form", campos, method="post", action=acao, **atributos)


def campo(rotulo: str, nome: str, valor: str = "", linhas: int = 0, **extra: object) -> Marcacao:
    entrada = (
        h("textarea", valor, name=nome, rows=linhas, maxlength=LIMITE_DO_TEXTO, **extra)
        if linhas
        else h("input", name=nome, value=valor, **extra)
    )
    return h("label", rotulo, entrada)


def escolha(rotulo: str, nome: str, opcoes: Sequence[tuple[str, str]], **extra: object) -> Marcacao:
    return h("label", rotulo, h("select", [h("option", t, value=v) for v, t in opcoes], name=nome, **extra))


def entrar(erro: str = "") -> str:
    return pagina(
        "Entrar",
        h("p", erro, class_="erro", role="alert") if erro else None,
        formulario(
            "/entrar",
            campo("Token", "token", type="password", autocomplete="current-password", required=True),
            h("button", "Entrar"),
        ),
    )


def erro(mensagem: str) -> str:
    return pagina(
        "Não deu certo",
        h("p", mensagem, class_="erro", role="alert"),
        h("p", "Use o voltar do navegador para corrigir o que você preencheu."),
        h("a", "Ir para Hoje", href="/", class_="botao"),
    )


def hoje(atividades: list[dict], minutos: int, em_foco: list[str], esperando: int = 0) -> str:
    total = sum(a["minutos"] for a in atividades)
    lista = [
        h(
            "li",
            h(
                "a",
                h(
                    "span",
                    FORMA.get(a["forma"]) or ATIVIDADE[a["atividade"]],
                    " · ",
                    a["minutos"],
                    " min",
                    class_="rotulo",
                ),
                h("strong", a["titulo"]),
                h(
                    "span",
                    a["assunto"],
                    f" · {LINGUAGEM[a['linguagem']]}" if a["atividade"] == "resolver" else "",
                    " · nova" if a["nova"] else "",
                    class_="nota",
                ),
                href=f"/cartao/{a['id']}?atividade={a['atividade']}&minutos={minutos}",
            ),
        )
        for a in atividades
    ]
    tempos = [
        h("a", f"{m} min", href=f"/?minutos={m}", aria_current="true" if m == minutos else None)
        for m in (15, 30, 45, 60)
    ]
    return pagina(
        "Hoje",
        h("div", tempos, class_="opcoes", role="group", aria_label="Tempo disponível"),
        h("p", f"Foco da vaga: {', '.join(em_foco)}.") if em_foco else None,
        h("p", f"{len(lista)} atividades, cerca de {total} minutos.") if lista else None,
        h("ol", lista, class_="cartoes") if lista else h("p", "Nada mais cabe no tempo de hoje."),
        h(
            "p",
            f"Desenhos vencidos: {esperando}. Cada um leva 20 minutos. ",
            h("a", "Ver com 30 min", href="/?minutos=30"),
        )
        if esperando
        else None,
        atual="/",
    )


def _notas(c: dict, atividade: str, minutos: int) -> Marcacao:
    botoes = [h("button", h("b", n), nome, name="nota", value=n) for n, nome in enumerate(NOTAS)]
    return formulario(
        f"/cartao/{c['id']}",
        h("input", type="hidden", name="tipo", value=atividade),
        h("input", type="hidden", name="tempo", value=minutos),
        h("input", type="hidden", name="minutos", value="0", data_cronometro=True),
        h("p", "Como foi?" + ("" if atividade == "comportamental" else " A nota decide quando este cartão volta.")),
        h("div", botoes, class_="notas"),
    )


def _conversa(dados: dict) -> list:
    """O que a conversa acrescenta: tempo de fala, o que soa sênior e o que perguntariam em seguida."""
    marcas = [
        h("label", h("input", type="checkbox", data_ponto=True), p, class_="marca") for p in dados.get("pontos", ())
    ]
    return [
        h("p", data_fala=dados["meta"], class_="nota") if "meta" in dados else None,
        h("fieldset", h("legend", "Marque o que você disse"), marcas, class_="pontos") if marcas else None,
        h("p", id="sugestao", class_="nota", aria_live="polite") if marcas else None,
        [h("h2", "Se insistirem"), h("ul", [h("li", p) for p in dados["insistem"]])] if dados.get("insistem") else None,
    ]


def _material(dados: dict) -> list:
    """O que se lê antes de responder: requisitos do desenho ou trecho com defeito."""
    return [
        h("p", dados["enunciado"], class_="texto") if "enunciado" in dados else None,
        h("pre", h("code", dados["trecho"]), class_="trecho", tabindex="0") if "trecho" in dados else None,
    ]


def cartao(c: dict, atividade: str, minutos: int) -> str:
    dados = c["conteudo"]
    cabecalho = h(
        "p",
        c["item"] or dados.get("padrao") or ("Conversa" if "roteiros" in dados else "Comportamental"),
        class_="rotulo",
    )
    if atividade == "resolver":
        navegador = "python" in dados["linguagens"]
        corpo = [
            h("p", dados["enunciado"], class_="texto"),
            h("p", h("a", "Problema original", href=dados["link"], rel="noreferrer")) if dados["link"] else None,
            h("p", "No computador: ", h("code", f"juno treinar {c['id']}")),
            h("p", h("a", "Resolver em Python aqui", href=f"/codigo/{c['id']}?minutos={minutos}", class_="botao"))
            if navegador
            else None,
        ]
        return pagina(dados["titulo"], cabecalho, corpo, atual="/")
    if atividade == "relembrar":
        pedido = "Diga o padrão, a abordagem e a complexidade em voz alta."
        blocos = [
            ("Padrão", dados["padrao"]),
            ("Abordagem", dados["abordagem"]),
            ("Complexidade", dados["complexidade"]),
        ]
        enunciado = h("p", dados["enunciado"], class_="texto")
    else:
        pedido = PEDIDO.get(dados.get("forma"), "Responda em voz alta antes de abrir.")
        blocos = [("Resposta-modelo", dados["resposta"]), ("O que se avalia", dados["avalia"])]
        if "minha" in dados:
            blocos.insert(0, ("Sua resposta", dados["minha"]))
        enunciado = _material(dados)
    prova = h("p", PROVA[c["nivel_prova"]], class_="nota") if c["nivel_prova"] else None
    resposta = h(
        "details",
        h("summary", "Ver a resposta"),
        [[h("h2", t), h("p", v, class_="texto")] for t, v in blocos],
        prova,
        _conversa(dados),
        _notas(c, atividade, minutos),
    )
    return pagina(dados["titulo"], cabecalho, enunciado, h("p", pedido), resposta, atual="/")


def codigo(c: dict, minutos: int) -> str:
    dados = c["conteudo"]
    editor = h(
        "textarea",
        dados["modelo_python"],
        id="codigo",
        rows=16,
        spellcheck="false",
        autocapitalize="off",
        aria_label="Código em Python",
        data_casos=dados["casos"],
    )
    return pagina(
        dados["titulo"],
        h("p", dados["enunciado"], class_="texto"),
        editor,
        h("button", "Rodar os casos", id="rodar", type="button"),
        h("pre", "Os casos rodam neste aparelho, com limite de 10 segundos.", id="saida", aria_live="polite"),
        formulario(
            f"/cartao/{c['id']}",
            h("input", type="hidden", name="tipo", value="resolver"),
            h("input", type="hidden", name="tempo", value=minutos),
            h("input", type="hidden", name="linguagem", value="python"),
            h("input", type="hidden", name="passou", value="", id="passou"),
            h("input", type="hidden", name="minutos", value="0", data_cronometro=True),
            h("div", [h("button", h("b", n), t, name="nota", value=n) for n, t in enumerate(NOTAS)], class_="notas"),
            id="avaliar",
            hidden=True,
        ),
        atual="/",
        scripts=("/static/codigo.js",),
    )


def tabela(titulos: Sequence[str], linhas: list[Sequence[object]]) -> Marcacao:
    corpo = [h("tr", [h("td", c) for c in linha]) for linha in linhas]
    cabeca = h("thead", h("tr", [h("th", t, scope="col") for t in titulos]))
    return h("div", h("table", cabeca, h("tbody", corpo)), class_="rolagem")


def estudar(
    lista: list[dict], assuntos: list[str], atual: str, busca: str, total: int, paginacao: tuple[int, int]
) -> str:
    pagina_atual, paginas = paginacao
    filtro = {"busca": busca} if busca else {"assunto": atual}
    vizinhas = [
        h("a", texto, href=f"/estudar?{urlencode({**filtro, 'pagina': n})}")
        for texto, n in (("Anteriores", pagina_atual - 1), ("Próximas", pagina_atual + 1))
        if 1 <= n <= paginas
    ]
    contagem = f"{total} pergunta" + ("" if total == 1 else "s") + (f" com “{busca}”" if busca else "")
    links = [
        h(
            "a",
            a,
            href=f"/estudar?{urlencode({'assunto': a})}",
            aria_current="true" if a == atual and not busca else None,
        )
        for a in assuntos
    ]
    perguntas = [
        h(
            "details",
            h("summary", h("span", c["item"], class_="rotulo"), h("strong", dados["titulo"])),
            _material(dados),
            [h("h2", "Sua resposta"), h("p", dados["minha"], class_="texto")] if "minha" in dados else None,
            h("h2", "Resposta-modelo"),
            h("p", dados["resposta"], class_="texto"),
            [h("h2", "O que soa sênior"), h("ul", [h("li", p) for p in dados["pontos"]])]
            if "pontos" in dados
            else None,
            class_="leitura",
        )
        for c in lista
        for dados in [c["conteudo"]]
    ]
    return pagina(
        "Estudar",
        h(
            "form",
            campo("Buscar em todas", "busca", busca, type="search", maxlength=80),
            h("button", "Buscar"),
            method="get",
            action="/estudar",
        ),
        h("div", links, class_="assuntos", role="group", aria_label="Assunto"),
        h("p", contagem + (f", página {pagina_atual} de {paginas}." if paginas > 1 else "."), class_="nota"),
        perguntas,
        h("nav", vizinhas, class_="assuntos", aria_label="Páginas") if vizinhas else None,
        atual="/estudar",
    )


def progresso(itens: list[dict], grupos: list[dict], vagas: list[dict], hoje_iso: str) -> str:
    vistos = sum(i["perguntas"] > 0 and i["vistas"] == i["perguntas"] for i in itens)
    fraco = next((g for g in grupos if g["tentativas"] >= 3), None)
    if fraco:
        conselho = f"Ponto mais fraco: {fraco['nome']}, com {fraco['acerto']:.0f}% de acerto."
    else:
        conselho = "O ponto mais fraco aparece depois de 3 tentativas no mesmo assunto."
    desempenho = [(g["nome"], g["grupo"], g["tentativas"], f"{g['acerto']:.0f}%", g["minutos"]) for g in grupos]
    mapa = [
        (
            i["ordem"],
            i["nome"],
            i["trilha"],
            f"{i['vistas']}/{i['perguntas']}",
            i["firmes"],
            i["nivel_prova"].replace("_", " "),
        )
        for i in itens
    ]
    marcas = [
        h("label", h("input", type="checkbox", name="itens", value=i["id"]), i["nome"], class_="marca") for i in itens
    ]
    return pagina(
        "Progresso",
        h("p", f"{vistos} de {len(itens)} itens com todas as perguntas respondidas. {conselho}"),
        h("h2", "Acerto e tempo"),
        tabela(("Assunto", "Grupo", "Tentativas", "Acerto", "Minutos"), desempenho),
        h("h2", "Mapa de cobertura"),
        tabela(("Ordem", "Item", "Trilha", "Vistas", "Firmes", "Uso"), mapa),
        h("h2", "Foco por vaga"),
        h("ul", [h("li", f"{v['nome']}: até {v['ate']}") for v in vagas]) if vagas else None,
        formulario(
            "/vagas",
            campo("Vaga", "nome", required=True, maxlength=100),
            campo("Priorizar até", "ate", type="date", min=hoje_iso, required=True),
            h("fieldset", h("legend", "Itens pedidos"), marcas),
            h("button", "Salvar foco"),
        ),
        atual="/progresso",
    )


def historias(lista: list[dict], sorteada: dict | None) -> str:
    prontas = sum(x["estado"] == "pronta" for x in lista)
    pergunta = None
    if sorteada:
        dados = sorteada["conteudo"]
        servem = [x["titulo"] for x in lista if dados["competencia"] in x["competencias"].split(",")]
        pergunta = h(
            "section",
            h("p", "Pergunta sorteada", class_="rotulo"),
            h("strong", dados["titulo"]),
            h("p", "Histórias que servem: ", ", ".join(servem) or "nenhuma ainda.", class_="nota"),
            h("a", "Responder", href=f"/cartao/{sorteada['id']}?atividade=comportamental"),
        )
    itens = [
        h("li", h("a", h("span", x["estado"], class_="rotulo"), h("strong", x["titulo"]), href=f"/historias/{x['id']}"))
        for x in lista
    ]
    return pagina(
        "Histórias STAR",
        h("p", f"Prontas: {prontas} de 8."),
        h("ul", itens, class_="cartoes"),
        h("a", "Nova história", href="/historias/nova", class_="botao"),
        pergunta,
        atual="/historias",
    )


def historia(x: dict, competencias: list[str], faltas: Sequence[str] = ()) -> str:
    marcadas = x.get("competencias", "").split(",")
    marcas = [
        h("label", h("input", type="checkbox", name="competencias", value=c, checked=c in marcadas), c, class_="marca")
        for c in competencias
    ]
    return pagina(
        x.get("titulo") or "Nova história",
        h("ul", [h("li", f) for f in faltas], class_="erro", role="status") if faltas else None,
        formulario(
            f"/historias/{x['id']}",
            campo("Título", "titulo", x.get("titulo", ""), required=True, maxlength=120),
            [campo(ROTULOS[c], c, x.get(c, ""), linhas=3) for c in CAMPOS],
            campo("Evidência: onde o número pode ser conferido", "evidencia", x.get("evidencia", "")),
            h("fieldset", h("legend", "Competências"), marcas),
            h(
                "label",
                h("input", type="checkbox", required=True),
                "Conferi: sem nome de cliente, volume ou dado sigiloso",
                class_="marca",
            ),
            h("button", "Salvar"),
        ),
        atual="/historias",
    )


def reais(lista: list[dict], itens: list[dict], hoje_iso: str) -> str:
    registros = [
        h(
            "details",
            h("summary", r["texto"], " ", h("span", r["dia"], class_="nota")),
            h("h2", "O que respondi"),
            h("p", r["resposta"], class_="texto"),
            formulario(
                f"/reais/{r['id']}",
                campo("Resposta melhorada", "melhorada", r["melhorada"], linhas=5),
                h("button", "Salvar"),
            ),
        )
        for r in lista
    ]
    return pagina(
        "Perguntas reais",
        h("p", "Registre logo depois da entrevista, sem o nome da empresa."),
        formulario(
            "/reais",
            campo("Pergunta", "texto", linhas=2, required=True),
            escolha("Item", "item_id", [("", "Nenhum"), *((i["id"], i["nome"]) for i in itens)]),
            campo("Data", "dia", hoje_iso, type="date", max=hoje_iso, required=True),
            campo("O que respondi", "resposta", linhas=3),
            campo("Resposta melhorada", "melhorada", linhas=3),
            h("button", "Registrar"),
        ),
        registros,
        atual="/reais",
    )


def simulados(lista: list[dict], vagas: list[dict]) -> str:
    linhas = [
        (
            h("a", s["dia"], href=f"/simulado/{s['id']}"),
            FORMATOS[s["formato"] or "codigo"] + (f" · {s['vaga']}" if s["vaga"] else ""),
            "em aberto"
            if not s["fim"]
            else "completo"
            if s["feitos"] == s["total"]
            else f"{s['feitos']} de {s['total']}",
        )
        for s in lista
    ]
    return pagina(
        "Simulado",
        h(
            "ul",
            h("li", h("b", "Código e perguntas"), ": 1 problema, 5 perguntas e 1 comportamental, em 45 minutos."),
            h("li", h("b", "Conversa técnica"), ": 11 perguntas, uma por vez, da trajetória às suas perguntas."),
            h("li", h("b", "Conversa com o RH"), ": motivação, saída, pontos a desenvolver e pretensão."),
        ),
        h("p", "Há um simulado em aberto. Começar outro encerra o anterior.", class_="nota")
        if any(not s["fim"] for s in lista)
        else None,
        formulario(
            "/simulado",
            escolha("Formato", "formato", list(FORMATOS.items())),
            escolha("Vaga", "vaga_id", [("", "Nenhuma"), *((v["id"], v["nome"]) for v in vagas)]),
            h("button", "Começar"),
        ),
        tabela(("Dia", "Formato", "Estado"), linhas) if linhas else None,
        atual="/simulado",
    )


def simulado(s: dict, restam: int, vencido: bool) -> str:
    resumo = s["resumo"]
    atividade = {"problema": "resolver", "pergunta": "pergunta", "comportamental": "comportamental"}
    itens = [
        h(
            "li",
            h(
                "a",
                h("span", "feito" if c["id"] in s["feitos"] else ROTULO_DO_TIPO[c["tipo"]], class_="rotulo"),
                h("strong", c["titulo"]),
                href=f"/cartao/{c['id']}?atividade={atividade[c['tipo']]}",
            ),
        )
        for c in s["itens"]
    ]
    if s["formato"] not in (None, "codigo") and not s["fim"]:
        # Como numa entrevista: a próxima pergunta só aparece depois da resposta.
        proxima = next((i for i, c in enumerate(s["itens"]) if c["id"] not in s["feitos"]), None)
        itens = [] if proxima is None else [itens[proxima]]
        progresso = "Você respondeu a todas." if proxima is None else f"Pergunta {proxima + 1} de {len(s['itens'])}."
    else:
        progresso = ""
    if vencido and not s["fim"]:
        # Depois do prazo a resposta não conta mais para o simulado: não oferecer a pergunta.
        itens, progresso = [], ""
    titulos = {c["id"]: c["titulo"] for c in s["itens"]}
    situacao = (
        f"Média {resumo['media']} de 5, com {resumo['respondidos']} de {resumo['total']} respondidos em {resumo['minutos']} minutos."
        if s["fim"]
        else f"Restam {restam} minutos."
        if restam > 0
        else "O tempo acabou. Encerre para ver o resumo."
    )
    rever = [h("h2", "Rever"), h("ul", [h("li", titulos[c]) for c in resumo["fracos"]])]
    return pagina(
        FORMATOS[s["formato"] or "codigo"],
        h("p", " ".join((progresso, situacao)).strip()),
        h("ol", itens, class_="cartoes"),
        juntar(rever) if s["fim"] and resumo["fracos"] else None,
        None if s["fim"] else formulario(f"/simulado/{s['id']}/encerrar", h("button", "Encerrar e ver o resumo")),
        atual="/simulado",
    )
