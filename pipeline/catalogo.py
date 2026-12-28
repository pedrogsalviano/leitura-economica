"""Catálogo de séries publicadas. Uma entrada por série; é a única lista do que o site mostra.

Regra da Fase 1: só entram códigos cujo nome foi confirmado numa fonte oficial de metadados
("catalogo_bcb", "sidra", "arquivo_oficial") ou por conferência cruzada com a fonte primária
("conferencia_cruzada"). O que está "pendente" entra marcado e não deve ir para a faixa do site.
"""
from __future__ import annotations

ODBL = "ODbL (dados abertos do BCB)"
IBGE = "IBGE: uso livre com citacao da fonte"
EUA = "Dominio publico (governo federal dos EUA)"

ATRASO_PADRAO = {"diaria": 7, "semanal": 14, "mensal": 100, "trimestral": 200, "anual": 400}

SERIES: list[dict] = []


def serie(id, nome, conector, params, *, secao, unidade, freq, fonte, codigo, url, licenca,
          pais="BR", calendario=None, verificacao="catalogo_bcb", max_atraso=None, **extras):
    SERIES.append({
        "id": id, "nome": nome, "conector": conector, "params": params, "pais": pais, "secao": secao,
        "unidade": unidade, "frequencia": freq, "fonte": fonte, "codigo": codigo, "url": url,
        "licenca": licenca, "calendario": calendario, "verificacao_nome": verificacao,
        "max_atraso_dias": max_atraso or ATRASO_PADRAO[freq], **extras})


def sgs(id, nome, codigo, *, secao, unidade, freq="mensal", orgao="BCB", **kw):
    serie(id, nome, "bcb_sgs", {"codigo": codigo}, secao=secao, unidade=unidade, freq=freq,
          fonte=f"{orgao} (SGS)", codigo=f"SGS {codigo}",
          url=f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json",
          licenca=ODBL, **kw)


def sidra(id, nome, tabela, variavel, periodo, *, secao, unidade, classificacao=None, calendario=None, **kw):
    params = {"tabela": tabela, "variavel": variavel, "periodo": periodo}
    if classificacao:
        params["classificacao"] = classificacao
    caminho = f"/t/{tabela}/n1/all/v/{variavel}/p/all" + (f"/{classificacao}" if classificacao else "")
    serie(id, nome, "ibge_sidra", params, secao=secao, unidade=unidade,
          freq="trimestral" if periodo == "trimestral" else "mensal", fonte="IBGE (SIDRA)",
          codigo=f"SIDRA {tabela} / v{variavel}", url=f"https://apisidra.ibge.gov.br/values{caminho}?formato=json",
          licenca=IBGE, calendario=calendario, verificacao="sidra", **kw)


def derivada(id, nome, funcao, entradas, *, secao, unidade, freq, **kw):
    serie(id, nome, "derivada", {"funcao": funcao, "entradas": entradas}, secao=secao, unidade=unidade,
          freq=freq, fonte="Calculo proprietario sobre " + ", ".join(entradas), codigo=f"{funcao}({', '.join(entradas)})",
          url=None, licenca="derivada das series de origem", verificacao=kw.pop("verificacao", "derivada"),
          derivada=True, **kw)


# ---------------------------------------------------------------- Brasil: juros e câmbio (BCB)
sgs("br.selic.meta", "Meta Selic", 432, secao="juros", unidade="% a.a.", freq="diaria", minimo=0, maximo=60)
sgs("br.selic.diaria", "Selic efetiva diaria", 11, secao="juros", unidade="% a.d.", freq="diaria")
sgs("br.cdi.anualizado", "CDI anualizado (base 252)", 4389, secao="juros", unidade="% a.a.", freq="diaria",
    verificacao="conferencia_cruzada")
sgs("br.selic.anualizada", "Selic efetiva anualizada (base 252)", 1178, secao="juros", unidade="% a.a.", freq="diaria")
serie("br.cambio.ptax_venda", "Dolar PTAX (venda)", "bcb_ptax", {"campo": "cotacaoVenda"}, secao="mercados",
      unidade="R$/US$", freq="diaria", fonte="BCB (Olinda PTAX)", codigo="PTAX CotacaoDolarPeriodo / cotacaoVenda",
      url="https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/", licenca=ODBL,
      verificacao="arquivo_oficial", minimo=0.5, maximo=20)
serie("br.cambio.ptax_compra", "Dolar PTAX (compra)", "bcb_ptax", {"campo": "cotacaoCompra"}, secao="mercados",
      unidade="R$/US$", freq="diaria", fonte="BCB (Olinda PTAX)", codigo="PTAX CotacaoDolarPeriodo / cotacaoCompra",
      url="https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/", licenca=ODBL,
      verificacao="arquivo_oficial", minimo=0.5, maximo=20)

# ---------------------------------------------------------------- Brasil: inflação
IPCA_CAL = ("ibge", "Índice Nacional de Preços ao Consumidor Amplo")
sidra("br.ipca.mensal", "IPCA - variacao mensal", 1737, 63, "mensal", secao="inflacao", unidade="%", calendario=IPCA_CAL)
sidra("br.ipca.12m", "IPCA - acumulado em 12 meses", 1737, 2265, "mensal", secao="inflacao", unidade="%", calendario=IPCA_CAL)
# tabela 3065 (série histórica desde 2000); a 7062, testada na Fase 1, só começa em fev/2020
sidra("br.ipca15.mensal", "IPCA-15 - variacao mensal", 3065, 355, "mensal", secao="inflacao", unidade="%",
      calendario=("ibge", "Índice Nacional de Preços ao Consumidor Amplo 15"))
sidra("br.ipca15.12m", "IPCA-15 - acumulado em 12 meses", 3065, 1120, "mensal", secao="inflacao", unidade="%",
      calendario=("ibge", "Índice Nacional de Preços ao Consumidor Amplo 15"))
sidra("br.inpc.mensal", "INPC - variacao mensal", 1736, 44, "mensal", secao="inflacao", unidade="%", calendario=IPCA_CAL)
sgs("br.igpm.mensal", "IGP-M - variacao mensal (FGV, via BCB)", 189, secao="inflacao", unidade="%",
    orgao="FGV via BCB", verificacao="conferencia_cruzada")  # = Ipeadata IGP12_IGPMG12 em 167 de 167 meses (06/12/2026)
for _id, _nome, _cod in [
    ("nucleo_ex0", "Nucleo EX0 (sem monitorados e alimentos no domicilio)", 11427),
    ("nucleo_ex2", "Nucleo EX2", 16121),
    ("nucleo_ms", "Nucleo de medias aparadas com suavizacao (MS)", 4466),
    ("nucleo_ma", "Nucleo de medias aparadas sem suavizacao", 11426),
    ("nucleo_dp", "Nucleo de dupla ponderacao (DP)", 16122),
    ("monitorados", "IPCA - precos monitorados", 4449),
    ("livres", "IPCA - itens livres", 11428),
    ("comercializaveis", "IPCA - comercializaveis", 4447),
    ("nao_comercializaveis", "IPCA - nao comercializaveis", 4448),
    ("servicos", "IPCA - servicos", 10844),
    ("nao_duraveis", "IPCA - bens nao duraveis", 10841),
    ("semiduraveis", "IPCA - bens semiduraveis", 10842),
    ("duraveis", "IPCA - bens duraveis", 10843),
]:
    sgs(f"br.ipca.{_id}.mensal", f"{_nome} - variacao mensal", _cod, secao="inflacao", unidade="%")
    derivada(f"br.ipca.{_id}.12m", f"{_nome} - acumulado em 12 meses", "acumulado_12m",
             [f"br.ipca.{_id}.mensal"], secao="inflacao", unidade="%", freq="mensal")
sgs("br.inflacao.meta", "Meta para a inflacao (CMN), por ano-calendario", 13521, secao="inflacao", unidade="%",
    freq="anual", verificacao="conferencia_cruzada", max_atraso=800)
sgs("br.ipca.difusao", "IPCA - indice de difusao", 21379, secao="inflacao", unidade="%", minimo=0, maximo=100)

# ---------------------------------------------------------------- Brasil: atividade
PIB_CAL = ("ibge", "Sistema de Contas Nacionais Trimestrais")
sidra("br.pib.tt_dessaz", "PIB - variacao contra o trimestre anterior, com ajuste sazonal", 5932, 6564,
      "trimestral", secao="atividade", unidade="%", classificacao="c11255/90707", calendario=PIB_CAL)
sidra("br.pib.aa", "PIB - variacao contra o mesmo trimestre do ano anterior", 5932, 6561, "trimestral",
      secao="atividade", unidade="%", classificacao="c11255/90707", calendario=PIB_CAL)
sidra("br.pib.4tri", "PIB - acumulado em quatro trimestres", 5932, 6562, "trimestral", secao="atividade",
      unidade="%", classificacao="c11255/90707", calendario=PIB_CAL)
sidra("br.pib.indice_dessaz", "PIB - indice de volume com ajuste sazonal (1995 = 100)", 1621, 584, "trimestral",
      secao="atividade", unidade="indice", classificacao="c11255/90707", calendario=PIB_CAL, revisao_ampla_ok=True)
sgs("br.ibcbr.dessaz", "IBC-Br com ajuste sazonal", 24364, secao="atividade", unidade="indice", revisao_ampla_ok=True)
sgs("br.ibcbr", "IBC-Br sem ajuste", 24363, secao="atividade", unidade="indice", revisao_ampla_ok=True)
sidra("br.pim.mm_dessaz", "Producao industrial (PIM-PF) - variacao mensal com ajuste sazonal", 8888, 11601, "mensal",
      secao="atividade", unidade="%", classificacao="c544/129314", calendario=("ibge", "PIM-PF Brasil"),
      revisao_ampla_ok=True)
sidra("br.pmc.mm_dessaz", "Varejo restrito (PMC) - variacao mensal com ajuste sazonal", 8880, 11708, "mensal",
      secao="atividade", unidade="%", classificacao="c11046/56734",
      calendario=("ibge", "Pesquisa Mensal de Comércio"), revisao_ampla_ok=True)
sidra("br.pmc_ampliado.mm_dessaz", "Varejo ampliado (PMC) - variacao mensal com ajuste sazonal", 8881, 11708,
      "mensal", secao="atividade", unidade="%", classificacao="c11046/56736",
      calendario=("ibge", "Pesquisa Mensal de Comércio"), revisao_ampla_ok=True)
sidra("br.pms.mm_dessaz", "Volume de servicos (PMS) - variacao mensal com ajuste sazonal", 5906, 11623, "mensal",
      secao="atividade", unidade="%", classificacao="c11046/56726",
      calendario=("ibge", "Pesquisa Mensal de Serviços"), revisao_ampla_ok=True)
sgs("br.confianca.consumidor", "Indice de Confianca do Consumidor (Fecomercio-SP, via BCB)", 4393,
    secao="atividade", unidade="indice", orgao="Fecomercio-SP via BCB")

# ---------------------------------------------------------------- Brasil: trabalho
PNAD_CAL = ("ibge", "Divulgação mensal")
sidra("br.desocupacao", "Taxa de desocupacao (PNAD Continua, trimestre movel)", 6381, 4099, "trimestre_movel",
      secao="trabalho", unidade="%", calendario=PNAD_CAL, minimo=0, maximo=40)
sidra("br.rendimento.real", "Rendimento medio real habitual (PNAD Continua)", 6390, 5933, "trimestre_movel",
      secao="trabalho", unidade="R$", calendario=PNAD_CAL, revisao_ampla_ok=True)
sidra("br.pnad.ocupados", "Pessoas ocupadas (PNAD Continua, trimestre movel)", 6320, 4090, "trimestre_movel",
      secao="trabalho", unidade="mil pessoas", calendario=PNAD_CAL, revisao_ampla_ok=True)
sidra("br.rendimento.nominal", "Rendimento medio nominal habitual (PNAD Continua)", 6390, 5929, "trimestre_movel",
      secao="trabalho", unidade="R$", calendario=PNAD_CAL, revisao_ampla_ok=True)
sidra("br.massa.nominal", "Massa de rendimento nominal habitual (PNAD Continua)", 6392, 6288, "trimestre_movel",
      secao="trabalho", unidade="R$ milhoes", calendario=PNAD_CAL, revisao_ampla_ok=True)
sidra("br.massa.real", "Massa de rendimento real habitual (PNAD Continua)", 6392, 6293, "trimestre_movel",
      secao="trabalho", unidade="R$ milhoes", calendario=PNAD_CAL, revisao_ampla_ok=True)
sgs("br.caged.estoque", "Novo CAGED - estoque de empregos formais (MTE, via BCB)", 28763, secao="trabalho",
    unidade="vinculos", orgao="MTE via BCB", verificacao="conferencia_cruzada", revisao_ampla_ok=True)
# a variação do estoque = "Empregados - saldo - com ajuste - novo Caged" do Ipeadata (CAGED12_SALDONAJU12)
# em 79 de 81 meses desde fev/2020, inclusive o último (conferido em 06/12/2026)
derivada("br.caged.saldo", "Novo CAGED - saldo mensal com ajuste (variacao do estoque)", "diferenca", ["br.caged.estoque"],
         secao="trabalho", unidade="vinculos", freq="mensal", revisao_ampla_ok=True)

# ---------------------------------------------------------------- Brasil: fiscal
sgs("br.fiscal.primario_12m_pib", "Resultado primario do setor publico, 12 meses (NFSP: positivo = deficit)", 5793,
    secao="fiscal", unidade="% do PIB", revisao_ampla_ok=True)
sgs("br.fiscal.nominal_12m_pib", "Resultado nominal do setor publico, 12 meses (NFSP: positivo = deficit)", 5727,
    secao="fiscal", unidade="% do PIB", revisao_ampla_ok=True)
sgs("br.fiscal.primario_mensal", "Resultado primario do setor publico, fluxo mensal (NFSP)", 4649, secao="fiscal",
    unidade="R$ milhoes")
sgs("br.pib.nominal_12m", "PIB acumulado em 12 meses, valores correntes (BCB)", 4382, secao="fiscal",
    unidade="R$ milhoes", verificacao="conferencia_cruzada", revisao_ampla_ok=True)
sgs("br.fiscal.dlsp_pib", "Divida liquida do setor publico", 4513, secao="fiscal", unidade="% do PIB", revisao_ampla_ok=True)
sgs("br.fiscal.dbgg_pib", "Divida bruta do governo geral", 13762, secao="fiscal", unidade="% do PIB", revisao_ampla_ok=True)

# ---------------------------------------------------------------- Brasil: crédito
sgs("br.credito.saldo", "Saldo da carteira de credito - total", 20539, secao="credito", unidade="R$ milhoes")
sgs("br.credito.saldo_livres", "Saldo de credito com recursos livres", 20542, secao="credito", unidade="R$ milhoes")
sgs("br.credito.saldo_pib", "Saldo de credito em relacao ao PIB", 20622, secao="credito", unidade="% do PIB", revisao_ampla_ok=True)
sgs("br.credito.concessoes", "Concessoes de credito - total", 20631, secao="credito", unidade="R$ milhoes")
sgs("br.credito.taxa_media", "Taxa media de juros do credito - total", 20714, secao="credito", unidade="% a.a.")
sgs("br.credito.taxa_media_pf_livres", "Taxa media de juros - recursos livres, pessoas fisicas", 20740, secao="credito", unidade="% a.a.")
sgs("br.credito.spread", "Spread medio do credito - total", 20783, secao="credito", unidade="p.p.")
sgs("br.credito.inadimplencia", "Inadimplencia da carteira de credito - total", 21082, secao="credito", unidade="%")
sgs("br.credito.inadimplencia_pf", "Inadimplencia - pessoas fisicas", 21084, secao="credito", unidade="%")
sgs("br.familias.endividamento", "Endividamento das familias", 29037, secao="credito", unidade="% da renda", max_atraso=140, revisao_ampla_ok=True)
sgs("br.familias.comprometimento", "Comprometimento de renda das familias (com ajuste sazonal)", 29034,
    secao="credito", unidade="% da renda", max_atraso=140, revisao_ampla_ok=True)

# ---------------------------------------------------------------- Brasil: setor externo
sgs("br.externo.tc_mensal", "Transacoes correntes - saldo mensal", 22701, secao="externo", unidade="US$ milhoes")
sgs("br.externo.tc_12m_pib", "Transacoes correntes - 12 meses", 23079, secao="externo", unidade="% do PIB", revisao_ampla_ok=True)
sgs("br.externo.idp_mensal", "Investimento direto no pais - liquido mensal", 22885, secao="externo", unidade="US$ milhoes")
sgs("br.externo.reservas", "Reservas internacionais - conceito liquidez", 13982, secao="externo",
    unidade="US$ milhoes", freq="diaria", max_atraso=10)

# ---------------------------------------------------------------- Brasil: expectativas (Focus)
# Depois do último Copom do ano, o Focus deixa de trazer a Selic do ano corrente e só volta em janeiro. Foi assim
# em todos os anos desde 2013 (último dado entre 25/11 e 13/12). A pausa não conta como atraso enquanto a Selic do
# ano seguinte, da mesma pesquisa, estiver em dia.
PAUSA_SELIC = {"inicio": "11-20", "fim": "01-15", "referencia": "br.focus.selic.ano1"}
FOCUS_URL = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
for _ind, _slug, _un in [("IPCA", "ipca", "%"), ("PIB Total", "pib", "%"), ("Selic", "selic", "% a.a."), ("Câmbio", "cambio", "R$/US$")]:
    for _off, _rot in [(0, "ano corrente"), (1, "ano seguinte")]:
        serie(f"br.focus.{_slug}.ano{_off}", f"Focus - mediana {_ind}, {_rot}", "bcb_focus",
              {"recurso": "ExpectativasMercadoAnuais", "indicador": _ind, "ano_offset": _off}, secao="expectativas",
              unidade=_un, freq="semanal", fonte="BCB (Focus, Olinda)",
              codigo=f"ExpectativasMercadoAnuais / {_ind} / ano+{_off} / baseCalculo 0", url=FOCUS_URL + "ExpectativasMercadoAnuais",
              licenca=ODBL, calendario=("regra", "focus"), verificacao="arquivo_oficial", sem_teste_salto=True,
              pausa_anual=PAUSA_SELIC if (_slug, _off) == ("selic", 0) else None)
serie("br.focus.ipca.12m_suavizada", "Focus - mediana IPCA 12 meses a frente (suavizada)", "bcb_focus",
      {"recurso": "ExpectativasMercadoInflacao12Meses", "indicador": "IPCA", "suavizada": "S"}, secao="expectativas",
      unidade="%", freq="semanal", fonte="BCB (Focus, Olinda)",
      codigo="ExpectativasMercadoInflacao12Meses / IPCA / suavizada / baseCalculo 0",
      url=FOCUS_URL + "ExpectativasMercadoInflacao12Meses", licenca=ODBL, calendario=("regra", "focus"),
      verificacao="arquivo_oficial")

# ---------------------------------------------------------------- Brasil: curva de juros (Anbima) e bolsa (B3)
ANBIMA_URL = "https://www.anbima.com.br/informacoes/est-termo/CZ.asp"
for _curva, _rot, _un in [("pre", "Juro prefixado", "% a.a."), ("ipca", "Juro real (IPCA+)", "% a.a."),
                          ("implicita", "Inflacao implicita", "% a.a.")]:
    for _du, _anos in [(252, 1), (504, 2), (1260, 5), (2520, 10)]:
        serie(f"br.ettj.{_curva}.{_anos}a", f"{_rot} - {_anos} ano(s) (ETTJ Anbima)", "anbima",
              {"curva": _curva, "vertice": _du}, secao="juros", unidade=_un, freq="diaria", fonte="Anbima (ETTJ)",
              codigo=f"ETTJ {_curva.upper()} / vertice {_du} d.u.", url=ANBIMA_URL,
              licenca="Anbima: termos de uso a confirmar antes de publicar (decisao D1)",
              verificacao="arquivo_oficial", historico="a partir da primeira coleta (a fonte guarda ~5 dias uteis)",
              substituta=f"br.ettj.{_curva}.9a5" if _anos == 10 and _curva != "ipca" else None)
# A Anbima não extrapola: quando o prefixado mais longo do Tesouro fica com menos de 2.520 dias úteis, o vértice
# de 10 anos do prefixado e da implícita vem em branco (desde 11/12/2026). `substituta` é a série mostrada no
# lugar enquanto tiver dado mais novo; quando o vértice de 10 anos voltar, ele volta sozinho ao site.
for _curva, _rot in [("pre", "Juro prefixado"), ("implicita", "Inflacao implicita")]:
    serie(f"br.ettj.{_curva}.9a5", f"{_rot} - 9,5 anos (ETTJ Anbima)", "anbima",
          {"curva": _curva, "vertice": 2394}, secao="juros", unidade="% a.a.", freq="diaria", fonte="Anbima (ETTJ)",
          codigo=f"ETTJ {_curva.upper()} / vertice 2394 d.u.", url=ANBIMA_URL,
          licenca="Anbima: termos de uso a confirmar antes de publicar (decisao D1)",
          verificacao="arquivo_oficial", historico="a partir de 16/12/2026 (a fonte guarda ~5 dias uteis)")
derivada("br.ettj.inclinacao_10a_2a", "Inclinacao da curva prefixada: 10 anos - 2 anos", "subtracao",
         ["br.ettj.pre.10a", "br.ettj.pre.2a"], secao="juros", unidade="p.p.", freq="diaria",
         substituta="br.ettj.inclinacao_9a5_2a")
derivada("br.ettj.inclinacao_9a5_2a", "Inclinacao da curva prefixada: 9,5 anos - 2 anos", "subtracao",
         ["br.ettj.pre.9a5", "br.ettj.pre.2a"], secao="juros", unidade="p.p.", freq="diaria")
serie("br.ibovespa", "Ibovespa - fechamento", "b3", {"indice": "IBOV"}, secao="mercados", unidade="pontos",
      freq="diaria", fonte="B3 (boletim diario, BVBG.087)", codigo="IR{aammdd}.zip / IBOV / ClsgPric",
      url="https://www.b3.com.br/pesquisapregao/download?filelist=IR{aammdd}.zip",
      licenca="B3: politica de market data a confirmar antes de publicar (decisao D1)",
      verificacao="arquivo_oficial", historico="a partir de ~45 dias antes da primeira coleta")
for _tipo, _venc, _slug, _hist in [
        ("Tesouro IPCA+ com Juros Semestrais", "15/05/2035", "ntnb_2035", None),
        ("Tesouro IPCA+ com Juros Semestrais", "15/05/2045", "ntnb_2045", None),
        ("Tesouro Prefixado com Juros Semestrais", "01/01/2031", "ntnf_2031", "titulo ofertado desde fev/2020"),
        ("Tesouro Prefixado com Juros Semestrais", "01/01/2037", "ntnf_2037", "titulo ofertado desde fev/2026")]:
    serie(f"br.tesouro_direto.{_slug}", f"Tesouro Direto - {_tipo} {_venc[-4:]} - taxa de compra", "tesouro",
          {"tipo": _tipo, "vencimento": _venc, "campo": "Taxa Compra Manha"}, secao="juros", unidade="% a.a.",
          freq="diaria", fonte="Tesouro Nacional (Tesouro Direto)", codigo=f"PrecoTaxaTesouroDireto.csv / {_tipo} / {_venc}",
          url="https://www.tesourotransparente.gov.br/ckan/dataset/taxas-dos-titulos-ofertados-pelo-tesouro-direto",
          licenca="ODbL (Tesouro Transparente)", verificacao="arquivo_oficial", max_atraso=10,
          **({"historico": _hist} if _hist else {}))

# ---------------------------------------------------------------- Estados Unidos
def _eua(id, nome, conector, params, *, unidade, freq, fonte, codigo, url, **kw):
    serie(id, nome, conector, params, pais="US", secao="eua", unidade=unidade, freq=freq, fonte=fonte,
          codigo=codigo, url=url, licenca=kw.pop("licenca", EUA), verificacao=kw.pop("verificacao", "arquivo_oficial"), **kw)

TSY = "https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
for _col, _slug in [("3 Mo", "3m"), ("2 Yr", "2a"), ("5 Yr", "5a"), ("10 Yr", "10a"), ("30 Yr", "30a")]:
    _eua(f"us.treasury.{_slug}", f"Treasury {_col} (curva par)", "treasury", {"curva": "nominal", "coluna": _col},
         unidade="% a.a.", freq="diaria", fonte="U.S. Treasury", codigo=f"daily_treasury_yield_curve / {_col}", url=TSY)
_eua("us.treasury.real_10a", "Treasury 10 anos - juro real (TIPS)", "treasury", {"curva": "real", "coluna": "10 YR"},
     unidade="% a.a.", freq="diaria", fonte="U.S. Treasury", codigo="daily_treasury_real_yield_curve / 10 YR", url=TSY)
derivada("us.treasury.inclinacao_10a_2a", "EUA - inclinacao 10 anos - 2 anos", "subtracao",
         ["us.treasury.10a", "us.treasury.2a"], secao="eua", unidade="p.p.", freq="diaria", pais="US")
derivada("us.treasury.implicita_10a", "EUA - inflacao implicita de 10 anos (nominal - real)", "subtracao",
         ["us.treasury.10a", "us.treasury.real_10a"], secao="eua", unidade="p.p.", freq="diaria", pais="US")
NYFED = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"
_eua("us.fed.effr", "Taxa efetiva dos Fed funds (EFFR)", "nyfed", {"campo": "percentRate"}, unidade="% a.a.",
     freq="diaria", fonte="Federal Reserve Bank of New York", codigo="EFFR / percentRate", url=NYFED, licenca="NY Fed: termos de uso")
_eua("us.fed.meta_min", "Fed funds - piso da faixa-alvo", "nyfed", {"campo": "targetRateFrom"}, unidade="% a.a.",
     freq="diaria", fonte="Federal Reserve Bank of New York", codigo="EFFR / targetRateFrom", url=NYFED, licenca="NY Fed: termos de uso")
_eua("us.fed.meta_max", "Fed funds - teto da faixa-alvo", "nyfed", {"campo": "targetRateTo"}, unidade="% a.a.",
     freq="diaria", fonte="Federal Reserve Bank of New York", codigo="EFFR / targetRateTo", url=NYFED, licenca="NY Fed: termos de uso",
     calendario=("fed", "FOMC Meeting"))
BLS = "https://api.bls.gov/publicAPI/v2/timeseries/data/"
for _cod, _slug, _nome, _un in [
    ("CES0000000001", "payroll.nivel", "Emprego nao agricola (payroll), nivel", "mil pessoas"),
    ("LNS14000000", "desemprego", "Taxa de desemprego (U-3)", "%"),
    ("LNS11300000", "participacao", "Taxa de participacao na forca de trabalho", "%"),
    ("CES0500000003", "ganho_hora", "Ganho medio por hora, setor privado", "US$"),
    ("CUSR0000SA0", "cpi.indice", "CPI - indice com ajuste sazonal", "indice"),
    ("CUSR0000SA0L1E", "cpi_nucleo.indice", "CPI nucleo - indice com ajuste sazonal", "indice"),
]:
    _eua(f"us.{_slug}", _nome, "bls", {"serie": _cod}, unidade=_un, freq="mensal", fonte="BLS", codigo=_cod,
         url=BLS + _cod, revisao_ampla_ok=True)
derivada("us.payroll.variacao", "EUA - payroll, variacao mensal", "diferenca", ["us.payroll.nivel"], secao="eua",
         unidade="mil pessoas", freq="mensal", pais="US", revisao_ampla_ok=True)
derivada("us.cpi.12m", "EUA - CPI, variacao em 12 meses", "variacao_12m", ["us.cpi.indice"], secao="eua",
         unidade="%", freq="mensal", pais="US", revisao_ampla_ok=True)
derivada("us.cpi_nucleo.12m", "EUA - CPI nucleo, variacao em 12 meses", "variacao_12m", ["us.cpi_nucleo.indice"],
         secao="eua", unidade="%", freq="mensal", pais="US", revisao_ampla_ok=True)
BEA = "https://apps.bea.gov/national/Release/TXT/FlatFiles.zip"
_eua("us.pib.tt_anualizado", "PIB real - variacao trimestral anualizada", "bea", {"codigo": "A191RL", "arquivo": "Q"},
     unidade="%", freq="trimestral", fonte="BEA (NIPA)", codigo="A191RL (Tabela 1.1.1)", url=BEA,
     calendario=("bea", "Gross Domestic Product"))
_eua("us.pce.indice", "PCE - indice de precos", "bea", {"codigo": "DPCERG", "arquivo": "M"}, unidade="indice",
     freq="mensal", fonte="BEA (NIPA)", codigo="DPCERG (Tabela 2.8.4)", url=BEA,
     calendario=("bea", "Personal Income and Outlays"), revisao_ampla_ok=True)
_eua("us.pce_nucleo.indice", "PCE nucleo - indice de precos", "bea", {"codigo": "DPCCRG", "arquivo": "M"},
     unidade="indice", freq="mensal", fonte="BEA (NIPA)", codigo="DPCCRG (Tabela 2.8.4)", url=BEA,
     calendario=("bea", "Personal Income and Outlays"), revisao_ampla_ok=True)
derivada("us.pce.12m", "EUA - PCE, variacao em 12 meses", "variacao_12m", ["us.pce.indice"], secao="eua",
         unidade="%", freq="mensal", pais="US", revisao_ampla_ok=True)
derivada("us.pce_nucleo.12m", "EUA - PCE nucleo, variacao em 12 meses", "variacao_12m", ["us.pce_nucleo.indice"],
         secao="eua", unidade="%", freq="mensal", pais="US", revisao_ampla_ok=True)
FRED = "https://api.stlouisfed.org/fred/series/observations?series_id="
for _cod, _slug, _nome, _un, _freq in [
    ("GDPNOW", "gdpnow", "GDPNow (Atlanta Fed)", "%", "trimestral"),
    ("MEDCPIM158SFRBCLE", "cpi_mediana", "CPI mediana (Cleveland Fed), mensal anualizada", "%", "mensal"),
    ("EXPINF10YR", "expectativa_inflacao_10a", "Expectativa de inflacao de 10 anos (Cleveland Fed)", "%", "mensal"),
    ("NROU", "desemprego_natural", "Taxa natural de desemprego de longo prazo (CBO, via FRED)", "%", "trimestral"),
]:
    _eua(f"us.{_slug}", _nome, "fred", {"serie": _cod}, unidade=_un, freq=_freq,
         fonte="FRED (Federal Reserve Bank of St. Louis)", codigo=f"FRED {_cod}", url=FRED + _cod,
         licenca="Termos de uso do FRED", verificacao="catalogo_fred")

# ---------------------------------------------------------------- faixa de indicadores (latest.json)
FAIXA = [
    ("PIB (t/t, com ajuste sazonal)", "br.pib.tt_dessaz"),
    ("Empregos formais (saldo CAGED)", "br.caged.saldo"),
    ("Desocupacao", "br.desocupacao"),
    ("IPCA 12 meses", "br.ipca.12m"),
    ("IPCA-15 12 meses", "br.ipca15.12m"),
    ("Nucleo MS 12 meses", "br.ipca.nucleo_ms.12m"),
    ("Meta Selic", "br.selic.meta"),
    ("Prefixado 10 anos", "br.ettj.pre.10a"),
    ("Inclinacao 10a - 2a", "br.ettj.inclinacao_10a_2a"),
    ("Ibovespa", "br.ibovespa"),
    ("Dolar PTAX", "br.cambio.ptax_venda"),
    ("Divida bruta (DBGG)", "br.fiscal.dbgg_pib"),
]

# rótulo do cartão quando a substituta está no lugar da série da faixa
ROTULO_SUBSTITUTA = {"br.ettj.pre.9a5": "Prefixado 9,5 anos", "br.ettj.inclinacao_9a5_2a": "Inclinacao 9,5a - 2a"}

POR_ID = {s["id"]: s for s in SERIES}
assert len(POR_ID) == len(SERIES), "id de serie repetido no catalogo"
