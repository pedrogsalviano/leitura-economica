"""Monitor de prazos (sem rede): cada regra com um caso que passa e um que acusa."""
import json
from datetime import datetime, timezone

from pipeline import monitor

AGORA = datetime(2026, 12, 13, 15, 0, tzinfo=timezone.utc)


def montar(tmp_path, *, status_em="2026-12-13T09:31:00+00:00", series=None, situacoes=None, verif=None):
    series = series or [{"id": "s.ok", "fonte": "F", "data_referencia": "2026-11-01", "frequencia": "mensal",
                         "max_atraso_dias": 100, "atualizado_em": "2026-12-11T09:40:00+00:00", "proxima_divulgacao": None}]
    (tmp_path / "status.json").write_text(json.dumps({
        "gerado_em": status_em, "series": situacoes or {s["id"]: {"situacao": "sem_novidade"} for s in series}}), encoding="utf-8")
    (tmp_path / "catalogo.json").write_text(json.dumps({"series": series}), encoding="utf-8")
    (tmp_path / "verificacao.json").write_text(json.dumps(
        verif or {"executado_em": "2026-12-13T09:33:00+00:00", "conferem": 30, "total": 30}), encoding="utf-8")
    return monitor.avaliar(tmp_path, AGORA)


def tipos(r):
    return sorted(p["tipo"] for p in r["problemas"])


def test_tudo_em_dia(tmp_path):
    r = montar(tmp_path)
    assert r["ok"] and r["problemas"] == [] and "tudo dentro do prazo" in monitor.em_markdown(r)


def test_coleta_que_nao_rodou(tmp_path):
    r = montar(tmp_path, status_em="2026-12-11T09:31:00+00:00")
    assert tipos(r) == ["coleta"] and "53 horas" in r["problemas"][0]["motivo"]


def test_arquivos_ausentes(tmp_path):
    r = monitor.avaliar(tmp_path, AGORA)
    assert not r["ok"] and tipos(r) == ["coleta", "coleta", "verificacao"]


def test_divulgacao_vencida_e_tolerancia(tmp_path):
    base = {"id": "br.ipca", "fonte": "IBGE", "data_referencia": "2026-10-01", "frequencia": "mensal",
            "max_atraso_dias": 100, "atualizado_em": "2026-11-11T09:40:00+00:00"}
    vencida = dict(base, proxima_divulgacao="2026-12-11T09:00:00-03:00")       # passou há 51 h, série não mudou
    recente = dict(base, id="b", proxima_divulgacao="2026-12-12T12:00:00-03:00")  # passou há 24 h: dentro da tolerância
    entrou = dict(base, id="c", proxima_divulgacao="2026-12-11T09:00:00-03:00", atualizado_em="2026-12-12T09:40:00+00:00")
    futura = dict(base, id="d", proxima_divulgacao="2026-12-20T09:00:00-03:00")
    r = montar(tmp_path, series=[vencida, recente, entrou, futura])
    assert [p["item"] for p in r["problemas"]] == ["br.ipca"]
    assert "11/12/2026" in r["problemas"][0]["motivo"] and "IBGE" in r["problemas"][0]["motivo"]


def test_dado_velho_pelo_limite_da_frequencia(tmp_path):
    diaria = {"id": "br.ptax", "fonte": "BCB", "data_referencia": "2026-12-01", "frequencia": "diaria", "max_atraso_dias": 7}
    mensal = {"id": "br.credito", "fonte": "BCB", "data_referencia": "2026-10-01", "frequencia": "mensal", "max_atraso_dias": 100}
    r = montar(tmp_path, series=[diaria, mensal])
    assert [p["item"] for p in r["problemas"]] == ["br.ptax"] and "12 dias; limite 7" in r["problemas"][0]["motivo"]


def test_serie_com_falha_e_verificacao(tmp_path):
    r = montar(tmp_path, situacoes={"s.ok": {"situacao": "rejeitada", "detalhe": "salto implausivel"},
                                    "us.x": {"situacao": "sem_chave"}},
               verif={"executado_em": "2026-12-10T09:33:00+00:00", "conferem": 29, "total": 30})
    assert tipos(r) == ["serie", "verificacao", "verificacao"]
    texto = monitor.em_markdown(r)
    assert "29 de 30" in texto and "salto implausivel" in texto and "`s.ok`" in texto


def test_linha_de_comando(tmp_path, capsys):
    montar(tmp_path, status_em="2020-01-01T00:00:00+00:00")
    saida = tmp_path / "corpo.md"
    assert monitor.main(["--dados", str(tmp_path), "--saida", str(saida)]) == 1
    assert "Coleta" in saida.read_text(encoding="utf-8")


def test_serie_com_substituta_em_dia_nao_acusa(tmp_path):
    dez = {"id": "x.10a", "fonte": "Anbima", "data_referencia": "2026-11-20", "frequencia": "diaria",
           "max_atraso_dias": 7, "substituta": "x.9a5"}
    nove = {"id": "x.9a5", "fonte": "Anbima", "data_referencia": "2026-12-11", "frequencia": "diaria", "max_atraso_dias": 7}
    assert montar(tmp_path, series=[dez, nove])["ok"]
    r = montar(tmp_path, series=[dez, dict(nove, data_referencia="2026-11-30")])  # as duas paradas: acusa as duas
    assert [p["item"] for p in r["problemas"]] == ["x.10a", "x.9a5"]


def test_pausa_anual_do_focus_da_selic():
    from datetime import date

    from pipeline import catalogo
    pausa = next(s for s in catalogo.SERIES if s["id"] == "br.focus.selic.ano0")["pausa_anual"]
    assert [s["id"] for s in catalogo.SERIES if s.get("pausa_anual")] == ["br.focus.selic.ano0"]

    def motivo(agora, ultimo="2026-12-09", ref="2026-12-18"):
        selic = {"id": "br.focus.selic.ano0", "data_referencia": ultimo, "max_atraso_dias": 14, "pausa_anual": pausa}
        outra = {"id": pausa["referencia"], "data_referencia": ref, "max_atraso_dias": 14}
        return monitor.defasagem(selic, agora, {s["id"]: s for s in (selic, outra)})

    dez, jan = datetime(2026, 12, 27, 19, 0, tzinfo=timezone.utc), datetime(2027, 1, 16, 19, 0, tzinfo=timezone.utc)
    assert motivo(dez) is None                                   # pausa normal
    assert "18 dias" in motivo(dez, ref="2026-12-09")            # o Focus inteiro parou: acusa
    assert motivo(jan.replace(day=15), ref="2027-01-08") is None
    assert "38 dias" in motivo(jan, ref="2027-01-08")            # não voltou até 15/01: acusa
    assert motivo(datetime(2026, 7, 1, tzinfo=timezone.utc), ultimo="2026-06-01", ref="2026-06-26")  # fora da época
    # todo último dado do ano, de 2013 a 2025, cai dentro da janela
    doc = json.loads((monitor.Path(__file__).parents[1] / "data/series/br.focus.selic.ano0.json").read_text(encoding="utf-8"))
    datas = [o[0] for o in doc["observacoes"]]
    for ano in range(2013, 2026):
        ultimo, volta = max(d for d in datas if d[:4] == str(ano)), min(d for d in datas if d > f"{ano}-12-31")
        assert ultimo[5:] >= pausa["inicio"] and volta < f"{ano + 1}-{pausa['fim']}"
        assert monitor.em_pausa_anual(pausa, ultimo, date.fromisoformat(volta), {"data_referencia": volta})
