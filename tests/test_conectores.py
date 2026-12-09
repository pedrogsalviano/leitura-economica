"""Testes unitários: um bloco por conector, com respostas gravadas das fontes reais (05/12/2026)."""
import io
import zipfile
from datetime import date

import pytest
import requests

from connectors import (anbima, b3, bcb_focus, bcb_ptax, bcb_sgs, bea, bls, fred, ibge_sidra, nyfed, tesouro,
                        treasury)
from connectors.base import ErroFonte, Http, NaoPublicado, SemChave, de_br, numero_br

I, F = date(2026, 1, 1), date(2026, 12, 5)


def S(id, **params):
    return {"id": id, "params": params}


# ------------------------------------------------------------------ base
class _Resp:
    def __init__(self, status, corpo=b"ok"):
        self.status_code, self.content, self.text = status, corpo, corpo.decode()


def test_http_tenta_de_novo_e_desiste(monkeypatch):
    esperas, respostas = [], [_Resp(502), _Resp(304, b""), _Resp(200, b"dados")]
    h = Http(cache_dir=None, dormir=esperas.append)
    monkeypatch.setattr(h.sessao, "request", lambda *a, **k: respostas.pop(0))
    assert h.bytes("http://x") == b"dados"
    assert len(esperas) == 2 and esperas[1] > esperas[0] - 1  # espera cresce (2 s, 4 s + ruído)

    def sempre_cai(*a, **k):
        raise requests.ConnectionError("fora do ar")
    monkeypatch.setattr(h.sessao, "request", sempre_cai)
    with pytest.raises(ErroFonte, match="4 tentativas"):
        h.bytes("http://x")


def test_http_4xx_nao_repete_e_cache_evita_chamada(monkeypatch, tmp_path):
    h = Http(cache_dir=tmp_path, dormir=lambda s: None)
    chamadas = []
    monkeypatch.setattr(h.sessao, "request", lambda *a, **k: chamadas.append(1) or _Resp(403, b"negado"))
    with pytest.raises(ErroFonte, match="HTTP 403"):
        h.bytes("http://x")
    assert len(chamadas) == 1
    monkeypatch.setattr(h.sessao, "request", lambda *a, **k: chamadas.append(1) or _Resp(200, b"grande"))
    assert h.bytes("http://y", ttl=60) == b"grande" and h.bytes("http://y", ttl=60) == b"grande"
    assert len(chamadas) == 2  # a segunda leitura veio do cache


def test_formatos_brasileiros():
    assert de_br("04/12/2026") == "2026-12-04"
    assert numero_br("21.532,762277") == 21532.762277
    assert numero_br("7,06987345599626E-02") == pytest.approx(0.0706987345599626)


# ------------------------------------------------------------------ BCB SGS
def test_sgs_le_valores_e_descarta_data_futura(http_falso):
    h = http_falso({"sgs.432": [{"data": "04/11/2026", "valor": "13.75"}, {"data": "31/12/2099", "valor": "13.75"}]})
    r = bcb_sgs.coletar(h, [S("selic", codigo=432)], I, F)
    assert r["selic"] == [("2026-11-04", 13.75)]


def test_sgs_divide_janela_de_10_anos_e_isola_falha(http_falso):
    h = http_falso({"sgs.11/": [{"data": "02/01/2013", "valor": "0.02"}], "sgs.999": ErroFonte("HTTP 502")})
    r = bcb_sgs.coletar(h, [S("ok", codigo=11), S("ruim", codigo=999)], date(2013, 1, 1), F)
    assert r["ok"] == [("2013-01-02", 0.02)]
    assert isinstance(r["ruim"], ErroFonte)
    assert sum("sgs.11/" in u for u, _ in h.pedidos) == 2  # 2013-2022 e 2023-2026


def test_sgs_intervalo_sem_dados_nao_e_erro(http_falso):
    h = http_falso({"sgs.1/": {"error": "Value(s) not found", "message": "x"}})
    assert bcb_sgs.coletar(h, [S("s", codigo=1)], I, F)["s"] == []


# ------------------------------------------------------------------ Focus e PTAX
FOCUS = {"value": [
    {"Data": "2026-11-27", "DataReferencia": "2026", "Mediana": 5.1715},
    {"Data": "2026-11-27", "DataReferencia": "2027", "Mediana": 5.1885},
    {"Data": "2026-11-27", "DataReferencia": "2028", "Mediana": 4.0}]}


def test_focus_separa_ano_corrente_e_seguinte(http_falso):
    h = http_falso({"ExpectativasMercadoAnuais": FOCUS})
    series = [S("a0", recurso="ExpectativasMercadoAnuais", indicador="IPCA", ano_offset=0),
              S("a1", recurso="ExpectativasMercadoAnuais", indicador="IPCA", ano_offset=1)]
    r = bcb_focus.coletar(h, series, I, F)
    assert r["a0"] == [("2026-11-27", 5.1715)] and r["a1"] == [("2026-11-27", 5.1885)]
    assert h.chamadas == 1 and "%20" in h.pedidos[0][0] and "+" not in h.pedidos[0][0]


def test_focus_12_meses_filtra_suavizada(http_falso):
    h = http_falso({"Inflacao12Meses": {"value": [
        {"Data": "2026-11-27", "Suavizada": "N", "Mediana": 5.481},
        {"Data": "2026-11-27", "Suavizada": "S", "Mediana": 5.418}]}})
    r = bcb_focus.coletar(h, [S("s", recurso="ExpectativasMercadoInflacao12Meses", indicador="IPCA", suavizada="S")], I, F)
    assert r["s"] == [("2026-11-27", 5.418)]


def test_ptax(http_falso):
    h = http_falso({"CotacaoDolarPeriodo": {"value": [
        {"cotacaoCompra": 5.6928, "cotacaoVenda": 5.6934, "dataHoraCotacao": "2026-12-04 13:09:23.81"}]}})
    r = bcb_ptax.coletar(h, [S("v", campo="cotacaoVenda"), S("c", campo="cotacaoCompra")], I, F)
    assert r["v"] == [("2026-12-04", 5.6934)] and r["c"] == [("2026-12-04", 5.6928)]


# ------------------------------------------------------------------ IBGE SIDRA
def _sidra(nome_periodo, linhas):
    cab = {"V": "Valor", "D1C": "Brasil (Código)", "D2C": "Variável (Código)", "D3C": f"{nome_periodo} (Código)"}
    return [cab] + [{"V": v, "D1C": "1", "D2C": "63", "D3C": p} for p, v in linhas]


def test_sidra_mensal_trimestral_e_valor_ausente(http_falso):
    h = http_falso({"/t/1737/": _sidra("Mês", [("202609", "0.82"), ("202610", "0.14"), ("202611", "...")]),
                    "/t/5932/": _sidra("Trimestre", [("202602", "0.3"), ("202603", "-0.4")]),
                    "/t/6381/": _sidra("Trimestre Móvel", [("202610", "5.1")])})
    r = ibge_sidra.coletar(h, [S("ipca", tabela=1737, variavel=63, periodo="mensal"),
                               S("pib", tabela=5932, variavel=6564, periodo="trimestral", classificacao="c11255/90707"),
                               S("des", tabela=6381, variavel=4099, periodo="trimestre_movel")], I, F)
    assert r["ipca"] == [("2026-09-01", 0.82), ("2026-10-01", 0.14)]
    assert r["pib"] == [("2026-04-01", 0.3), ("2026-07-01", -0.4)]
    assert r["des"] == [("2026-10-01", 5.1)]
    assert "last%2036" in h.pedidos[0][0] and "c11255/90707" in h.pedidos[1][0]


def test_sidra_carga_completa_pede_tudo(http_falso):
    h = http_falso({"/t/1737/": _sidra("Mês", [("201301", "0.86")])})
    ibge_sidra.coletar(h, [S("ipca", tabela=1737, variavel=63, periodo="mensal")], date(2013, 1, 1), F)
    assert "/p/all" in h.pedidos[0][0]


# ------------------------------------------------------------------ Tesouro Direto
TD = ("Tipo Titulo;Data Vencimento;Data Base;Taxa Compra Manha;Taxa Venda Manha;PU Compra Manha;PU Venda Manha;PU Base Manha\n"
      "Tesouro Selic;01/03/2031;04/12/2026;0,12;0,13;20345,49;20326,46;20326,46\n"
      "Tesouro IPCA+ com Juros Semestrais;15/05/2035;04/12/2026;7,50;7,62;4000,10;3990,00;3990,00\n"
      "Tesouro IPCA+ com Juros Semestrais;15/05/2035;03/12/2026;7,45;7,57;4010,10;3999,00;3999,00\n")


def test_tesouro_direto(http_falso):
    alvo = S("ntnb", tipo="Tesouro IPCA+ com Juros Semestrais", vencimento="15/05/2035", campo="Taxa Compra Manha")
    r = tesouro.coletar(http_falso({"PrecoTaxaTesouroDireto": TD.encode("latin-1")}), [alvo], I, F)
    assert r["ntnb"] == [("2026-12-03", 7.45), ("2026-12-04", 7.5)]
    with pytest.raises(ErroFonte):
        tesouro.interpretar("coluna errada;x\n", [alvo], I)


# ------------------------------------------------------------------ Anbima
ETTJ = ("04/12/2026;Beta 1;Beta 2;Beta 3;Beta 4;Lambda 1;Lambda 2\r\nPREFIXADOS;0,12;0,01;-0,01;0,06;0,98;0,22\r\n\r\n"
        "ETTJ Inflação Implicita (IPCA)\r\nVertices;ETTJ IPCA;ETTJ PREF;Inflação Implícita\r\n"
        "252;5,8419;13,6684;7,3945\r\n2.520;7,4300;14,6878;6,7560\r\n\r\nErro Título\r\n21;1;2;3\r\n")


def test_anbima_le_bloco_certo_e_ignora_dia_vazio(http_falso):
    def resposta(url, kw):
        return ETTJ.encode("latin-1") if kw["dados"]["Dt_Ref"] == "04/12/2026" else b""
    series = [S("pre10", curva="pre", vertice=2520), S("real1", curva="ipca", vertice=252),
              S("imp10", curva="implicita", vertice=2520)]
    r = anbima.coletar(http_falso({"CZ-down": resposta}), series, I, F)
    assert r["pre10"] == [("2026-12-04", 14.6878)]
    assert r["real1"] == [("2026-12-04", 5.8419)]
    assert r["imp10"] == [("2026-12-04", 6.756)]
    data, curva = anbima.interpretar(ETTJ)
    assert data == "2026-12-04" and sorted(curva) == [252, 2520]  # o bloco "Erro Título" não entra


# ------------------------------------------------------------------ B3
def _zip_duplo(nome, conteudo: bytes) -> bytes:
    def zipar(n, c):
        b = io.BytesIO()
        with zipfile.ZipFile(b, "w", zipfile.ZIP_DEFLATED) as z:
            z.writestr(n, c)
        return b.getvalue()
    return zipar("interno.zip", zipar(nome, conteudo + b" " * 400))


IR = (b"<Doc><TradDt>\n <Dt>2026-12-04</Dt></TradDt><IndxInf><SctyInf><TckrSymb>IBOV</TckrSymb>"
      b'<ClsgPric Ccy="BRL">170284.48</ClsgPric></SctyInf></IndxInf>'
      b'<IndxInf><TckrSymb>SMLL</TckrSymb><ClsgPric Ccy="BRL">2111</ClsgPric></IndxInf></Doc>')
PR = (b"<Doc><PricRpt><TradDt>\n<Dt>2026-12-04</Dt></TradDt><TckrSymb>DI1F28</TckrSymb>"
      b'<AdjstdQt Ccy="BRL">87094.5</AdjstdQt><AdjstdQtTax Ccy="BRL">13.765</AdjstdQtTax></PricRpt>'
      b"<PricRpt><TckrSymb>DI1F27</TckrSymb><AdjstdQtTax>13.664</AdjstdQtTax></PricRpt>"
      b"<PricRpt><TckrSymb>PETR4</TckrSymb><AdjstdQtTax>1</AdjstdQtTax></PricRpt></Doc>")


def test_b3_ibovespa_e_arquivo_inexistente(http_falso):
    def resposta(url, kw):
        return _zip_duplo("BVBG.087.xml", IR) if kw["params"]["filelist"] == "IR261204.zip" else b"PK-vazio"
    r = b3.coletar(http_falso({"pesquisapregao": resposta}), [S("ibov", indice="IBOV")], date(2026, 12, 1), F)
    assert r["ibov"] == [("2026-12-04", 170284.48)]


def test_b3_curva_di(http_falso):
    h = http_falso({"pesquisapregao": _zip_duplo("BVBG.086.xml", PR)})
    data, curva = b3.curva_di(h, date(2026, 12, 4))
    assert data == "2026-12-04"
    assert curva == [("DI1F27", "2027-01", 13.664), ("DI1F28", "2028-01", 13.765)]
    with pytest.raises(NaoPublicado):
        b3.curva_di(http_falso({"pesquisapregao": b"x"}), date(2026, 12, 4))


# ------------------------------------------------------------------ EUA
def test_fred_sem_chave_e_com_chave(http_falso, monkeypatch):
    monkeypatch.delenv("FRED_API_KEY", raising=False)
    r = fred.coletar(http_falso({}), [S("g", serie="GDPNOW")], I, F)
    assert isinstance(r["g"], SemChave)
    monkeypatch.setenv("FRED_API_KEY", "chave-de-teste")
    h = http_falso({"stlouisfed": {"observations": [{"date": "2026-10-01", "value": "3.1"}, {"date": "2026-10-02", "value": "."}]}})
    assert fred.coletar(h, [S("g", serie="GDPNOW")], I, F)["g"] == [("2026-10-01", 3.1)]


def test_fred_nao_vaza_chave_no_erro(http_falso, monkeypatch):
    monkeypatch.setenv("FRED_API_KEY", "segredo123")
    h = http_falso({"stlouisfed": ErroFonte("HTTP 500 em https://api...&api_key=segredo123")})
    assert "segredo123" not in str(fred.coletar(h, [S("g", serie="GDPNOW")], I, F)["g"])


BLS = {"status": "REQUEST_SUCCEEDED", "Results": {"series": [{"seriesID": "CES0000000001", "data": [
    {"year": "2026", "period": "M11", "value": "159209"}, {"year": "2026", "period": "M10", "value": "159215"},
    {"year": "2025", "period": "M10", "value": "-"}, {"year": "2025", "period": "M13", "value": "158000"}]}]}}


def test_bls(http_falso, monkeypatch):
    monkeypatch.delenv("BLS_API_KEY", raising=False)
    h = http_falso({"api.bls.gov": BLS})
    r = bls.coletar(h, [S("p", serie="CES0000000001")], date(2013, 1, 1), F)
    assert r["p"] == [("2026-10-01", 159215.0), ("2026-11-01", 159209.0)]
    assert h.chamadas == 2  # 2013-2022 e 2023-2026 (limite de 10 anos sem chave)
    ruim = http_falso({"api.bls.gov": {"status": "REQUEST_NOT_PROCESSED", "message": ["limite diario"]}})
    assert isinstance(bls.coletar(ruim, [S("p", serie="CES0000000001")], I, F)["p"], ErroFonte)


def test_bea(http_falso):
    b = io.BytesIO()
    with zipfile.ZipFile(b, "w") as z:
        z.writestr("nipadataQ.txt", '%SeriesCode,Period,Value\nA191RL,2026Q2,"3.4"\nA191RL,2026Q3,"4.3"\nA191RX,2026Q3,"24,665,201"\n')
        z.writestr("nipadataM.txt", '%SeriesCode,Period,Value\nDPCERG,2026M10,"132.703"\n')
    r = bea.coletar(http_falso({"FlatFiles": b.getvalue()}),
                    [S("pib", codigo="A191RL", arquivo="Q"), S("pce", codigo="DPCERG", arquivo="M"),
                     S("nada", codigo="XXXX", arquivo="M")], I, F)
    assert r["pib"] == [("2026-04-01", 3.4), ("2026-07-01", 4.3)]
    assert r["pce"] == [("2026-10-01", 132.703)]
    assert isinstance(r["nada"], ErroFonte)


def test_treasury(http_falso):
    nominal = 'Date,"1 Mo","2 Yr","10 Yr"\n12/03/2026,4.29,4.86,5.08\n12/02/2026,4.29,4.86,N/A\n'
    real = 'Date,"5 YR","10 YR"\n12/03/2026,2.77,2.95\n'
    h = http_falso({"daily_treasury_yield_curve": nominal, "daily_treasury_real_yield_curve": real})
    r = treasury.coletar(h, [S("n10", curva="nominal", coluna="10 Yr"), S("r10", curva="real", coluna="10 YR"),
                             S("x", curva="nominal", coluna="99 Yr")], I, F)
    assert r["n10"] == [("2026-12-03", 5.08)] and r["r10"] == [("2026-12-03", 2.95)]
    assert isinstance(r["x"], ErroFonte)


def test_nyfed(http_falso):
    h = http_falso({"newyorkfed": {"refRates": [{"effectiveDate": "2026-12-03", "percentRate": 3.89,
                                                 "targetRateFrom": 3.75, "targetRateTo": 4.0}]}})
    r = nyfed.coletar(h, [S("e", campo="percentRate"), S("t", campo="targetRateTo")], I, F)
    assert r["e"] == [("2026-12-03", 3.89)] and r["t"] == [("2026-12-03", 4.0)]


def test_b3_fora_do_ar_nao_prende_a_coleta(http_falso):
    """08/12/2026: a B3 não respondeu e cada arquivo esperou 4 x 300 s. Agora a primeira falha encerra
    os pedidos à B3 daquela coleta (outros dias e curva de DI falham na hora) e a espera é curta."""
    h = http_falso({"pesquisapregao": ErroFonte("Read timed out")})
    r = b3.coletar(h, [S("ibov", indice="IBOV")], date(2026, 11, 20), F)
    assert isinstance(r["ibov"], ErroFonte)
    assert h.chamadas == 1                      # não insistiu nos outros dias
    assert h.pedidos[0][1]["timeout"] == b3.TIMEOUT_S and h.pedidos[0][1]["tentativas"] == b3.TENTATIVAS
    with pytest.raises(ErroFonte):
        b3.curva_di(h, date(2026, 12, 4))
    assert h.chamadas == 1                      # a curva de DI nem chegou a pedir


def test_b3_teto_de_tempo(http_falso, monkeypatch):
    h = http_falso({"pesquisapregao": _zip_duplo("BVBG.086.xml", PR)})
    b3.curva_di(h, date(2026, 12, 4))
    monkeypatch.setattr(b3.time, "monotonic", lambda: h._b3_estado["inicio"] + b3.ORCAMENTO_S + 1)
    with pytest.raises(ErroFonte):
        b3.curva_di(h, date(2026, 12, 4))
    assert h.chamadas == 1
