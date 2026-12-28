"""Validação, transformações e orquestração (sem rede)."""
import json
from datetime import date

import pytest

from connectors.base import ErroFonte, SemChave
from pipeline import armazenamento as arm
from pipeline import calendario, catalogo, executar, transformacoes
from pipeline.validacao import validar

HOJE = date(2026, 12, 5)


def mensal(n, valor=lambda i: 0.4 + 0.1 * (i % 3), ano=2020):
    return [(f"{ano + i // 12}-{i % 12 + 1:02d}-01", round(valor(i), 4)) for i in range(n)]


# ------------------------------------------------------------------ validação
def test_validacao_aceita_serie_normal():
    antigas = mensal(60)
    erros, avisos = validar({}, antigas + [("2025-01-01", 0.5)], antigas, HOJE)
    assert erros == [] and avisos == []


@pytest.mark.parametrize("obs,trecho", [
    ([], "vazia"),
    ([("2026-01-01", 1.0), ("2026-01-01", 2.0)], "fora de ordem"),
    ([("2026-02-01", 1.0), ("2026-01-01", 2.0)], "fora de ordem"),
    ([("2026-13-01", 1.0)], "data invalida"),
    ([("2026-01-01", float("nan"))], "nao numerico"),
    ([("2026-01-01", "1.0")], "nao numerico"),
    ([("2027-06-01", 1.0)], "data futura"),
])
def test_validacao_rejeita_tipos_e_ordem(obs, trecho):
    erros, _ = validar({}, obs, [], HOJE)
    assert erros and trecho in erros[0]


def test_validacao_limites_do_catalogo():
    erros, _ = validar({"minimo": 0, "maximo": 40}, [("2026-01-01", 5.1), ("2026-02-01", 51.0)], [], HOJE)
    assert "maximo" in erros[0]


def test_validacao_salto_implausivel_so_em_ponto_novo():
    antigas = mensal(60)
    erros, _ = validar({}, antigas + [("2025-01-01", 51.0)], antigas, HOJE)  # 0,5 digitado como 51
    assert erros and "salto implausivel" in erros[0]
    # o mesmo salto no histórico já gravado (primeira carga) não bloqueia
    com_salto = antigas[:30] + [(antigas[30][0], 51.0)] + antigas[31:]
    assert validar({}, com_salto, [], HOJE)[0] == []
    assert validar({"sem_teste_salto": True}, antigas + [("2025-01-01", 51.0)], antigas, HOJE)[0] == []


def test_validacao_serie_em_degraus_aceita_decisao_normal():
    antigas = [(f"2026-{m:02d}-{d:02d}", 13.75 if m > 6 else 13.25) for m in range(1, 12) for d in range(1, 28)]
    assert validar({}, antigas + [("2026-12-01", 14.25)], antigas, HOJE)[0] == []      # +50 bp
    assert validar({}, antigas + [("2026-12-01", 1375.0)], antigas, HOJE)[0] != []     # erro de unidade


def test_validacao_revisao_pequena_avisa_e_revisao_ampla_bloqueia():
    antigas = mensal(24)
    revisada = antigas[:-1] + [(antigas[-1][0], antigas[-1][1] + 0.01)]
    erros, avisos = validar({}, revisada, antigas, HOJE)
    assert erros == [] and "1 valor(es) revisado(s)" in avisos[0]
    rebase = [(d, v * 1.2) for d, v in antigas]
    assert "revisao ampla" in validar({}, rebase, antigas, HOJE)[0][0]
    assert validar({"revisao_ampla_ok": True}, rebase, antigas, HOJE)[0] == []
    assert "desapareceram" in validar({}, antigas[5:], antigas, HOJE)[0][0]


# ------------------------------------------------------------------ transformações
def test_acumulado_12m_confere_com_conta_manual():
    a = mensal(12, lambda i: 0.5)
    assert transformacoes.acumulado_12m(a) == [("2020-12-01", round((1.005 ** 12 - 1) * 100, 4))]
    com_buraco = a[:5] + a[6:] + [("2021-01-01", 0.5)]
    assert transformacoes.acumulado_12m(com_buraco) == []  # sem 12 meses seguidos, não calcula


def test_demais_transformacoes():
    assert transformacoes.diferenca([("a", 10.0), ("b", 13.0), ("c", 12.0)]) == [("b", 3.0), ("c", -1.0)]
    assert transformacoes.subtracao([("a", 5.0), ("b", 6.0)], [("b", 2.5)]) == [("b", 3.5)]
    nivel = [("2025-10-01", 100.0), ("2026-10-01", 104.0), ("2026-11-01", 105.0)]
    assert transformacoes.variacao_12m(nivel) == [("2026-10-01", 4.0)]


# ------------------------------------------------------------------ catálogo e calendário
def test_catalogo_coerente():
    from connectors import CONECTORES
    for s in catalogo.SERIES:
        assert s["conector"] in CONECTORES or s["conector"] == "derivada", s["id"]
        assert s["fonte"] and s["codigo"] and s["unidade"] and s["licenca"], s["id"]
        if s["conector"] == "derivada":
            assert all(e in catalogo.POR_ID for e in s["params"]["entradas"]), s["id"]
    assert all(sid in catalogo.POR_ID for _, sid in catalogo.FAIXA)


def test_calendario_hora_do_ibge_em_utc_e_regra_do_focus(http_falso):
    from datetime import datetime, timezone
    agora = datetime(2026, 12, 5, 21, 0, tzinfo=timezone.utc)  # sábado
    h = http_falso({"ibge": {"items": [{"nome_produto": "PIM-PF Brasil#pimpf1", "data_divulgacao": "08/01/2027 12:00:00"}]},
                    "bea": {"Gross Domestic Product": {"release_dates": ["2026-12-23T13:30:00+00:00", "2025-01-30T13:30:00+00:00"]}},
                    "federalreserve": {"events": [
                        {"type": "FOMC", "title": "FOMC Meeting", "month": "2026-12", "days": "8-9", "time": "2:00 p.m."},
                        {"type": "FOMC", "title": "FOMC Minutes", "month": "2026-12", "days": "30"},
                        {"type": "FOMC", "title": "FOMC Meeting", "month": "2026-07", "days": "29"}]}})
    cal = calendario.carregar(h, agora)
    # decisão às 14:00 de Nova York (inverno dos EUA) = 16:00 de Brasília; atas e reuniões passadas ficam fora
    assert cal["fed"] == {"fomc meeting": ["2026-12-09T16:00:00-03:00"]}
    assert calendario.proxima(cal, ("fed", "FOMC Meeting")) == "2026-12-09T16:00:00-03:00"
    assert calendario.proxima(cal, ("ibge", "PIM-PF Brasil")) == "2027-01-08T09:00:00-03:00"
    assert calendario.proxima(cal, ("bea", "Gross Domestic Product")) == "2026-12-23T10:30:00-03:00"
    assert calendario.proxima(cal, ("regra", "focus")) == "2026-12-07T08:25:00-03:00"
    assert calendario.proxima(cal, None) is None


# ------------------------------------------------------------------ orquestração
@pytest.fixture
def mini(monkeypatch):
    """Catálogo de 3 séries e um conector de mentira cujo retorno o teste controla."""
    series = []
    monkeypatch.setattr(catalogo, "SERIES", series)
    antigo = catalogo.SERIES
    catalogo.serie("t.a", "Serie A", "falso", {}, secao="teste", unidade="%", freq="mensal", fonte="F", codigo="A", url="u", licenca="l")
    catalogo.serie("t.b", "Serie B", "falso", {}, secao="teste", unidade="%", freq="mensal", fonte="F", codigo="B", url="u", licenca="l")
    catalogo.derivada("t.a12", "A 12m", "acumulado_12m", ["t.a"], secao="teste", unidade="%", freq="mensal")
    monkeypatch.setattr(catalogo, "FAIXA", [("A", "t.a"), ("Nao existe ainda", "t.b")])
    retorno = {}

    class Falso:
        @staticmethod
        def coletar(http, specs, inicio, fim):
            return {s["id"]: retorno[s["id"]] for s in specs}
    from connectors import CONECTORES
    monkeypatch.setitem(CONECTORES, "falso", Falso)
    assert series is antigo
    return retorno


def rodar(tmp_path):
    return executar.executar(tmp_path, http=object(), hoje=date(2025, 2, 10), com_curva=False, com_calendario=False)


def test_pipeline_grava_rejeita_e_mantem_ultimo_valido(mini, tmp_path):
    base = mensal(60)
    mini.update({"t.a": base, "t.b": ErroFonte("fonte fora do ar")})
    r = rodar(tmp_path)
    assert r["status"]["t.a"]["situacao"] == "atualizada"
    assert r["status"]["t.b"]["situacao"] == "erro_fonte"
    assert r["status"]["t.a12"]["situacao"] == "atualizada"
    doc = json.loads((tmp_path / "series" / "t.a.json").read_text(encoding="utf-8"))
    assert doc["data_referencia"] == "2024-12-01" and doc["n_observacoes"] == 60 and doc["fonte"] == "F"
    assert doc["observacoes"][0] == ["2020-01-01", 0.4]
    latest = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))["indicadores"]
    assert latest[0]["ultimo_valor"] == doc["ultimo_valor"] and latest[1]["disponivel"] is False
    assert [a["tipo"] for a in r["alertas"]] == ["erro_fonte"]

    # segunda coleta: valor absurdo -> rejeitada, arquivo intacto, alerta aberto
    antes = (tmp_path / "series" / "t.a.json").read_text(encoding="utf-8")
    mini.update({"t.a": base[-3:] + [("2025-01-01", 51.0)], "t.b": SemChave("sem chave")})
    r = rodar(tmp_path)
    assert r["status"]["t.a"]["situacao"] == "rejeitada"
    assert r["status"]["t.b"]["situacao"] == "sem_chave"
    assert (tmp_path / "series" / "t.a.json").read_text(encoding="utf-8") == antes
    alertas = json.loads((tmp_path / "_alertas.json").read_text(encoding="utf-8"))["alertas"]
    assert [a["tipo"] for a in alertas] == ["validacao"] and "salto implausivel" in alertas[0]["mensagem"]

    # terceira coleta: dado bom -> incremental acrescenta um ponto e preserva o histórico
    mini.update({"t.a": base[-3:] + [("2025-01-01", 0.5)], "t.b": []})
    r = rodar(tmp_path)
    assert r["status"]["t.a"]["situacao"] == "atualizada" and r["status"]["t.a"]["n_observacoes"] == 61
    assert arm.observacoes(arm.ler_serie(tmp_path, "t.a"))[0] == ("2020-01-01", 0.4)
    secao = json.loads((tmp_path / "secoes" / "teste.json").read_text(encoding="utf-8"))
    assert {s["id"] for s in secao["series"]} == {"t.a", "t.a12"}


def test_pipeline_alerta_serie_desatualizada_e_sem_novidade(mini, tmp_path):
    mini.update({"t.a": mensal(24), "t.b": mensal(24)})  # último dado dez/2021, "hoje" fev/2025
    r = rodar(tmp_path)
    assert r["status"]["t.a"]["desatualizada"] is True
    assert {a["tipo"] for a in r["alertas"]} == {"desatualizada"}
    assert rodar(tmp_path)["status"]["t.a"]["situacao"] == "sem_novidade"


def test_conector_que_quebra_nao_derruba_os_outros(mini, tmp_path, monkeypatch):
    from connectors import CONECTORES

    class Quebrado:
        @staticmethod
        def coletar(*a):
            raise RuntimeError("bug")
    monkeypatch.setitem(CONECTORES, "falso", Quebrado)
    r = rodar(tmp_path)
    assert r["status"]["t.a"]["situacao"] == "erro_fonte" and (tmp_path / "status.json").exists()


def test_substituta_entra_na_faixa_e_cala_o_alerta(mini, tmp_path, monkeypatch):
    catalogo.SERIES[0]["substituta"] = "t.b"
    monkeypatch.setitem(catalogo.ROTULO_SUBSTITUTA, "t.b", "B no lugar de A")
    base = mensal(60)
    mini.update({"t.a": base[:-8], "t.b": base})
    r = rodar(tmp_path)
    cartao = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))["indicadores"][0]
    assert cartao["serie"] == "t.b" and cartao["rotulo"] == "B no lugar de A"
    assert "t.a" not in [a["serie"] for a in r["alertas"]]

    # a série principal voltou: ela reassume o lugar
    mini.update({"t.a": base, "t.b": base})
    rodar(tmp_path)
    assert json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))["indicadores"][0]["serie"] == "t.a"


def test_pausa_anual_cala_o_alerta_so_com_a_referencia_em_dia(mini, tmp_path):
    """O alerta da coleta segue a mesma regra do monitor, e a pausa chega ao catalogo.json."""
    from datetime import date

    from pipeline import executar
    a, b = catalogo.SERIES[0], catalogo.SERIES[1]
    a["max_atraso_dias"] = b["max_atraso_dias"] = 14
    a["pausa_anual"] = {"inicio": "11-20", "fim": "01-15", "referencia": b["id"]}

    def alertas(ref):
        saida = []
        executar._conferir_atraso(tmp_path, date(2026, 12, 27), {
            a["id"]: {"data_referencia": "2026-12-09", "situacao": "sem_novidade"},
            b["id"]: {"data_referencia": ref, "situacao": "sem_novidade"}}, saida)
        return {x["serie"] for x in saida}
    assert alertas("2026-12-18") == set()
    assert alertas("2026-12-09") == {a["id"], b["id"]}
    mini.update({"t.a": mensal(60), "t.b": mensal(60)})
    rodar(tmp_path)
    cat = json.loads((tmp_path / "catalogo.json").read_text(encoding="utf-8"))["series"]
    assert {s["id"]: s.get("pausa_anual") for s in cat}[a["id"]] == a["pausa_anual"]
