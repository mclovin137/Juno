"""Regras puras: SM-2, montagem do dia, STAR e simulado."""

from datetime import date, timedelta
from random import Random

import pytest
from hypothesis import given
from hypothesis import strategies as st

from juno.nucleo.agenda import Agenda, Tentativa, limitar_nota, refazer, revisar
from juno.nucleo.dia import Atividade, Cartao, dia_de_desenho, montar
from juno.nucleo.entrevista import avaliar_star, resumir, sortear

DIA = date(2026, 12, 28)  # segunda-feira, dia de código
TERCA = DIA + timedelta(days=1)
notas = st.integers(0, 5)
tentativas = st.lists(st.tuples(notas, st.integers(0, 40)), min_size=1, max_size=30)


def historico(pares):
    dia, lista = DIA, []
    for nota, passo in pares:
        dia += timedelta(days=passo)
        lista.append(Tentativa("pergunta", nota, dia))
    return lista


def test_intervalos_do_sm2_no_vencimento():
    agenda, intervalos = Agenda(), []
    for _ in range(4):
        agenda = revisar(agenda, 5, agenda.proxima or DIA)
        intervalos.append(agenda.intervalo)
    assert intervalos == [1, 6, 16, 45]


def test_repetir_no_mesmo_dia_nao_empurra_a_revisao():
    agenda, moveram = refazer([Tentativa("pergunta", 5, DIA)] * 4)
    assert (agenda.intervalo, agenda.proxima) == (1, TERCA)
    assert moveram == [True, False, False, False]


def test_nota_baixa_recomeca():
    agenda, _ = refazer([Tentativa("pergunta", 5, DIA), Tentativa("pergunta", 1, TERCA)])
    assert (agenda.repeticoes, agenda.intervalo) == (0, 1)


@given(tentativas)
def test_propriedades_da_agenda(pares):
    lista = historico(pares)
    agenda, moveram = refazer(lista)
    assert agenda.facilidade >= 1.3
    assert agenda.intervalo >= 1
    assert moveram[0]
    ultima = max(t.dia for t, m in zip(lista, moveram, strict=True) if m)
    assert agenda.proxima == ultima + timedelta(days=agenda.intervalo)


@given(tentativas)
def test_antecipada_nao_muda_a_agenda(pares):
    lista = historico(pares)
    antes, _ = refazer(lista)
    if antes.proxima > lista[-1].dia:
        assert refazer([*lista, Tentativa("pergunta", 5, lista[-1].dia)])[0] == antes


@given(notas)
def test_teste_que_falha_limita_a_nota(nota):
    assert limitar_nota(nota, False) == min(nota, 2)
    assert limitar_nota(nota, True) == limitar_nota(nota, None) == nota


def test_nota_fora_da_escala():
    with pytest.raises(ValueError):
        limitar_nota(6, True)


def test_linguagem_alterna_so_quando_resolve():
    def resolver(linguagem, passou, dia=DIA):
        return Tentativa("resolver", 4 if passou else 1, dia, linguagem, passou)

    ordem = ("java", "python")
    assert refazer([], ordem)[0].proxima_linguagem == "java"
    assert refazer([resolver("java", False)], ordem)[0].proxima_linguagem == "java"
    assert refazer([resolver("java", True)], ordem)[0].proxima_linguagem == "python"
    assert refazer([resolver("java", True), resolver("python", True)], ordem)[0].proxima_linguagem == "java"
    relembrou = Tentativa("relembrar", 5, TERCA)
    assert refazer([resolver("java", True), relembrou], ordem)[0].proxima_linguagem == "python"


def perguntas(n, **extra):
    return [Cartao(f"p{i:03}", "pergunta", 1, i, **extra) for i in range(n)]


def problemas(n, **extra):
    return [Cartao(f"x{i:03}", "problema", 1, i, **extra) for i in range(n)]


def test_dia_de_codigo_tem_um_problema_e_dia_de_pergunta_nenhum():
    cartoes = perguntas(20) + problemas(5)
    codigo, pergunta = montar(cartoes, DIA, 45), montar(cartoes, TERCA, 45)
    assert [a.tipo for a in codigo] == ["resolver", "pergunta", "pergunta", "pergunta"]
    assert [a.tipo for a in pergunta] == ["pergunta"] * 5


def test_problema_nao_cabe_em_30_minutos():
    assert all(a.tipo == "pergunta" for a in montar(perguntas(9) + problemas(2), DIA, 30))


def test_vencidos_antes_dos_novos_e_problema_vira_relembrar():
    cartoes = perguntas(9) + problemas(1, proxima=DIA) + [Cartao("velho", "pergunta", 4, 1, DIA - timedelta(9))]
    dia = montar(cartoes, TERCA, 45)
    assert [(a.cartao, a.tipo) for a in dia[:2]] == [("velho", "pergunta"), ("x000", "relembrar")]


def test_o_que_ja_foi_feito_desconta_tempo_e_novas():
    feitas = [Atividade("a", "resolver", True, 35)] + [Atividade(str(i), "pergunta", True, 3) for i in range(2)]
    dia = montar(perguntas(9) + problemas(3), DIA, 45, feitas)
    assert [a.tipo for a in dia] == ["pergunta"]


def test_desenho_so_entra_em_dia_sem_codigo_e_um_por_dia():
    desenhos = [Cartao(f"d{i}", "pergunta", 1, 0, minutos=20) for i in range(3)]
    codigo = montar(desenhos + perguntas(9) + problemas(2), DIA, 60)
    assert [a.minutos for a in codigo if a.minutos >= 20] == [35]
    assert sum(a.minutos for a in montar(desenhos + perguntas(9), TERCA, 45)) == 20 + 4 * 3
    assert montar(desenhos, TERCA, 60, [Atividade("d9", "pergunta", True, 20)]) == []


def test_uma_sexta_a_cada_quatro_e_do_desenho():
    cartoes = [Cartao("d0", "pergunta", 4, 9, minutos=20)] + perguntas(9) + problemas(2)
    sextas = [DIA + timedelta(days=4 + 7 * n) for n in range(8)]
    assert sum(map(dia_de_desenho, sextas)) == 2
    for sexta in sextas:
        longas = [a.cartao for a in montar(cartoes, sexta, 45) if a.minutos >= 20]
        assert longas == (["d0"] if dia_de_desenho(sexta) else ["x000"])


def test_desenho_que_nao_cabe_da_lugar_a_outra_nova():
    cartoes = [Cartao("d0", "pergunta", 1, 0, minutos=20)] + perguntas(9)
    assert [a.minutos for a in montar(cartoes, TERCA, 15)] == [3] * 5


@given(st.integers(0, 120), st.integers(0, 60), st.integers(0, 6), st.integers(0, 60))
def test_o_dia_cabe_no_tempo(minutos, novas, dia, vencidas):
    cartoes = perguntas(novas) + [Cartao(f"v{i}", "pergunta", 1, i, DIA) for i in range(vencidas)] + problemas(4)
    plano = montar(cartoes, DIA + timedelta(days=dia), minutos)
    assert sum(a.minutos for a in plano) <= minutos
    assert sum(a.nova and a.tipo == "pergunta" for a in plano) <= 5
    assert len({a.cartao for a in plano}) == len(plano)


def simular(semente, dias=90):
    """Notas supostas: mostra ordem de grandeza, não previsão."""
    sorteio, cartoes, historicos = Random(semente), perguntas(126) + problemas(24), {}
    for n in range(dias):
        hoje = DIA + timedelta(days=n)
        atuais = [
            Cartao(
                c.id, c.tipo, c.ordem, c.posicao, refazer(historicos[c.id])[0].proxima if c.id in historicos else None
            )
            for c in cartoes
        ]
        for a in montar(atuais, hoje, 45):
            nota = sorteio.choices(range(6), (2, 6, 10, 28, 34, 20))[0]
            historicos.setdefault(a.cartao, []).append(Tentativa(a.tipo, nota, hoje))
    return sum(c[0] == "p" for c in historicos), sum(c[0] == "x" for c in historicos)


def test_em_90_dias_a_rotina_cobre_a_maior_parte_do_acervo():
    vistas = [simular(s) for s in range(5)]
    assert min(p for p, _ in vistas) >= 90
    assert min(x for _, x in vistas) >= 12


HISTORIA = {
    "situacao": "A fila de integração parava aos domingos.",
    "tarefa": "Eu precisava achar a causa e impedir a volta.",
    "acao": "Reproduzi a falha, isolei a mensagem e criei um alerta.",
    "resultado": "O atraso médio caiu 80% em três meses.",
    "evidencia": "Painel de atraso da fila",
}


def test_historia_completa_fica_pronta():
    assert avaliar_star(HISTORIA) == ("pronta", [])


@pytest.mark.parametrize(
    "mudanca", [{"evidencia": " "}, {"resultado": "O atraso médio caiu bastante."}, {"acao": "curta"}]
)
def test_historia_sem_evidencia_numero_ou_campo_vira_rascunho(mudanca):
    estado, faltas = avaliar_star(HISTORIA | mudanca)
    assert estado == "rascunho" and faltas


def test_avisos_nao_impedem_a_historia():
    estado, avisos = avaliar_star(
        HISTORIA | {"resultado": "Passamos a processar 48213 pedidos.", "acao": "Nós criamos um alerta novo."}
    )
    assert estado == "pronta" and len(avisos) == 2


def test_sorteio_do_simulado():
    cartoes = [{"id": f"p{i}", "tipo": "pergunta", "item_id": "java" if i < 3 else "sql"} for i in range(20)]
    cartoes += [{"id": f"x{i}", "tipo": "problema", "item_id": None} for i in range(3)]
    cartoes += [{"id": f"c{i}", "tipo": "comportamental", "item_id": None} for i in range(3)]
    escolha = sortear(cartoes, "s1", ["java"])
    assert escolha == sortear(cartoes, "s1", ["java"])
    assert [i[0] for i in escolha] == ["x", "p", "p", "p", "p", "p", "c"]
    assert {"p0", "p1", "p2"} <= set(escolha)
    assert sortear([], "s1") == []


def test_resumo_conta_o_que_faltou_como_zero():
    feitas = [{"cartao_id": "a", "nota": 1, "minutos": 3}, {"cartao_id": "a", "nota": 4, "minutos": 2}]
    r = resumir(["a", "b"], feitas)
    assert r == {"respondidos": 1, "total": 2, "media": 2.0, "minutos": 2, "fracos": ["b"]}
