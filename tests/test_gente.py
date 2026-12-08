"""Testes da página Gente: leitura das tabelas do IBGE, bases, repartição das pessoas e cidades."""
import json

import pytest

from connectors import ibge_tabelas as ibge
from connectors import natural_earth
from connectors.base import ErroFonte
from pipeline import gente


def sidra(classificacoes: list[str], linhas: list[tuple], *, periodo="Ano", local=("1", "Brasil")) -> list[dict]:
    """Monta uma resposta no formato do SIDRA. linhas: (valor, variável, período, [(código, rótulo), ...])."""
    cab = {"NC": "Nível Territorial (Código)", "V": "Valor", "D1C": "Brasil (Código)", "D1N": "Brasil",
           "D2C": "Variável (Código)", "D2N": "Variável", "D3C": f"{periodo} (Código)", "D3N": periodo}
    for i, nome in enumerate(classificacoes, start=4):
        cab[f"D{i}C"], cab[f"D{i}N"] = f"{nome} (Código)", nome
    saida = [cab]
    for valor, variavel, per, cats in linhas:
        l = {"NC": "1", "V": str(valor), "D1C": local[0], "D1N": local[1], "D2C": str(variavel), "D2N": "x",
             "D3C": per, "D3N": per}
        for i, (cod, rot) in enumerate(cats, start=4):
            l[f"D{i}C"], l[f"D{i}N"] = cod, rot
        saida.append(l)
    return saida


TOTAL_9514 = sidra(["Sexo", "Idade", "Forma de declaração da idade"],
                   [(1000, 93, "2022", [("6794", "Total"), ("100362", "Total"), ("113635", "Total")])])
SITUACAO = sidra(["Situação do domicílio"], [(1000, 93, "2022", [("6795", "Total")]),
                                             (870, 93, "2022", [("1", "Urbana")]),
                                             (130, 93, "2022", [("2", "Rural")])])


# ------------------------------------------------------------------ conector
def test_url_tabela_monta_classificacoes_e_periodo():
    u = ibge.url_tabela({"tabela": 4092, "variavel": 1641, "periodo": "last 1", "classificacoes": {"629": "all"}})
    assert u == "https://apisidra.ibge.gov.br/values/t/4092/n1/all/v/1641/p/last%201/c629/all?formato=json"


def test_interpretar_separa_dimensoes_e_trata_sem_dado():
    linhas = ibge.interpretar(sidra(["Sexo"], [("...", 93, "2022", [("6794", "Total")]),
                                               (7, 93, "2022", [("5", "Mulheres")])]))
    assert linhas[0]["valor"] is None
    assert linhas[1] == {"valor": 7.0, "variavel": "93", "periodo": "2022", "local": "1", "local_nome": "Brasil",
                         "cats": {"Sexo": "5"}, "rotulos": {"Sexo": "Mulheres"}}
    with pytest.raises(ErroFonte):
        ibge.interpretar({"erro": "tabela nao existe"})


def test_achar_nao_confunde_categoria_com_codigo_do_territorio():
    # na tabela 9923 a categoria "Urbana" tem código 1, o mesmo do Brasil na dimensão de território
    linhas = ibge.interpretar(SITUACAO)
    assert ibge.achar(linhas, 93, ["1"])["valor"] == 870
    assert ibge.achar(linhas, 93, ["6795"])["valor"] == 1000
    with pytest.raises(ErroFonte):
        ibge.achar(linhas, 93, ["999"])


def test_achar_recusa_valor_ausente():
    linhas = ibge.interpretar(sidra(["Sexo"], [("...", 93, "2022", [("6794", "Total")])]))
    with pytest.raises(ErroFonte, match="sem valor"):
        ibge.achar(linhas, 93, ["6794"])


def test_centroide_de_um_quadrado_e_de_um_anel_degenerado():
    assert ibge.centroide([[0, 0], [2, 0], [2, 2], [0, 2]]) == (1.0, 1.0)
    assert ibge.centroide([[1, 1], [1, 1], [1, 1]]) == (1.0, 1.0)


def test_natural_earth_arredonda_tira_repetidos_e_exige_volume(http_falso):
    quadrado = [[0.001, 0.001], [1.004, 0.0], [1.004, 0.001], [1.0, 1.0], [0.0, 1.0], [0.001, 0.001]]
    geo = {"features": [{"geometry": {"type": "Polygon", "coordinates": [quadrado]}} for _ in range(60)]}
    aneis = natural_earth.continentes(http_falso({"ne_110m_land": geo}))
    assert len(aneis) == 60
    assert aneis[0] == [[0.0, 0.0], [1.0, 0.0], [1.0, 1.0], [0.0, 1.0], [0.0, 0.0]]
    with pytest.raises(ErroFonte):
        natural_earth.continentes(http_falso({"ne_110m_land": {"features": geo["features"][:3]}}))


# ------------------------------------------------------------------ contas
def test_maiores_restos_fecha_a_soma():
    assert gente.maiores_restos([104548325, 98532431], 1015) == [523, 492]
    r = gente.maiores_restos([92083286, 88252121, 20656458, 1227642, 850130, 11119], 1015)
    assert sum(r) == 1015 and r[-1] == 0
    assert gente.maiores_restos([1, 1, 1], 2) == [1, 1, 0]      # empate: o primeiro leva
    assert gente.maiores_restos([0, 0], 5) == [0, 0]


def test_data_do_periodo():
    assert gente.data_do_periodo("2025") == "2025-01-01"
    assert gente.data_do_periodo("202603") == "2026-07-01"


def _ponto(valor, periodo="2022"):
    return {"valor": valor, "rotulo": None, "consulta": {"tabela": 1, "variavel": 1, "periodo": periodo,
                                                         "classificacao": {}}}


def _recorte(grupos, base, **kw):
    return gente.recorte("x", pesquisa=gente.CENSO, frequencia="decenal", tabela=1, variavel=1, unidade="pessoas",
                         base=_ponto(base), base_nome=("Base", "Base"), grupos=grupos, **kw)


def test_recorte_percentual_e_sobre_a_base_declarada():
    r = _recorte([gente.grupo("a", "A", "A", [_ponto(30)]), gente.grupo("b", "B", "B", [_ponto(50), _ponto(20)])], 100)
    assert [g["pct"] for g in r["grupos"]] == [30.0, 70.0]
    assert r["grupos"][1]["derivado"] is True and r["grupos"][0]["derivado"] is False
    assert r["data_referencia"] == "2022-08-01" and r["diferenca_arredondamento"] == 0


def test_recorte_rejeita_soma_que_nao_fecha_com_a_base():
    # é o erro do vídeo: grupos de uma base somados contra outra
    with pytest.raises(ErroFonte, match="base"):
        _recorte([gente.grupo("a", "A", "A", [_ponto(30)])], 100)
    with pytest.raises(ErroFonte):   # grupos maiores que a base nunca viram "resto"
        _recorte([gente.grupo("a", "A", "A", [_ponto(130)])], 100, resto=("r", "R", "R"))


def test_recorte_aceita_arredondamento_da_fonte_e_cria_resto_declarado():
    r = _recorte([gente.grupo("a", "A", "A", [_ponto(99)])], 100, tolerancia=1)
    assert r["diferenca_arredondamento"] == 1 and len(r["grupos"]) == 1
    r = _recorte([gente.grupo("a", "A", "A", [_ponto(90)])], 100, resto=("sem", "Sem declaração", "Not declared"))
    assert r["grupos"][-1]["id"] == "sem" and r["grupos"][-1]["valor"] == 10 and r["grupos"][-1]["derivado"] is True


def test_desenhar_inclui_quem_esta_fora_da_base_e_marca_grupo_pequeno():
    r = _recorte([gente.grupo("a", "A", "A", [_ponto(599)]), gente.grupo("b", "B", "B", [_ponto(1)])], 600,
                 fora=[gente.grupo("criancas", "Crianças", "Children", [_ponto(400)])])
    gente.desenhar(r, 10)
    assert [g["pessoas"] for g in r["grupos"]] == [6, 0] and r["fora_da_base"][0]["pessoas"] == 4
    assert r["grupos"][1]["menos_de_uma_unidade"] is True


def test_recorte_situacao_guarda_a_consulta_que_reproduz_cada_valor(http_falso):
    f = gente.Fonte(http_falso({"/t/9514/": TOTAL_9514, "/t/9923/": SITUACAO}))
    r = gente.r_situacao(f)
    urbana = r["grupos"][0]
    assert urbana["valor"] == 870 and urbana["pct"] == 87.0
    assert urbana["partes"][0]["consulta"] == {"tabela": 9923, "variavel": 93, "periodo": "2022",
                                               "classificacao": {"1": "1"}}
    assert r["base"]["valor"] == 1000 and r["codigo"] == "SIDRA 9923 / v93"


def test_recorte_situacao_falha_se_o_total_difere_do_censo(http_falso):
    outro = sidra(["Sexo", "Idade", "Forma de declaração da idade"],
                  [(999, 93, "2022", [("6794", "Total"), ("100362", "Total"), ("113635", "Total")])])
    with pytest.raises(ErroFonte, match="difere"):
        gente.r_situacao(gente.Fonte(http_falso({"/t/9514/": outro, "/t/9923/": SITUACAO})))


# ------------------------------------------------------------------ cidades
def _cidades():
    pop = {"1": 60000, "2": 30000, "3": 10000, "4": 900000}
    locais = {"1": {"nome": "A", "uf": "XX", "regiao": "10", "regiao_nome": "Norte"},
              "2": {"nome": "B", "uf": "XX", "regiao": "10", "regiao_nome": "Norte"},
              "3": {"nome": "C", "uf": "XX", "regiao": "10", "regiao_nome": "Norte"},
              "4": {"nome": "D", "uf": "YY", "regiao": "20", "regiao_nome": "Sul"}}
    pontos = {"1": (0.0, 0.0), "2": (10.0, 0.0), "3": (0.0, 10.0), "4": (-50.0, -20.0)}
    return pop, locais, pontos


def test_montar_cidades_separa_cidades_e_interior_sem_perder_ninguem():
    pop, locais, pontos = _cidades()
    d = gente.montar_cidades("url", pop, locais, pontos, 1_000_000)
    assert [c[1] for c in d["cidades"]] == ["D", "A"]                     # só 50 mil ou mais, da maior para a menor
    norte = next(r for r in d["regioes"] if r["codigo"] == "10")
    assert (norte["populacao"], norte["pop_cidades"], norte["pop_menores"], norte["n_menores"]) == (100000, 60000, 40000, 2)
    assert norte["pontos"] == [[10.0, 0.0, 30000], [0.0, 10.0, 10000]]
    assert (norte["lon"], norte["lat"]) == (3.0, 1.0)                     # centro ponderado pela população
    assert sum(c[6] for c in d["cidades"]) + sum(r["pop_menores"] for r in d["regioes"]) == 1_000_000


def test_montar_cidades_rejeita_soma_diferente_do_censo_e_municipio_sem_ponto():
    pop, locais, pontos = _cidades()
    with pytest.raises(ErroFonte, match="somam"):
        gente.montar_cidades("url", pop, locais, pontos, 999_999)
    del pontos["3"]
    with pytest.raises(ErroFonte, match="sem regiao ou sem ponto"):
        gente.montar_cidades("url", pop, locais, pontos, 1_000_000)


# ------------------------------------------------------------------ gravação e falhas
def test_texto_compacto_e_json_valido_com_um_item_por_linha():
    doc = {"id": "x", "nota": "ação", "colunas": ["a", "b"], "cidades": [["1", "São Paulo", 1.5], ["2", "Rio", 2]]}
    texto = gente._texto_compacto(doc, ("cidades",))
    assert json.loads(texto) == doc
    assert '  ["1","São Paulo",1.5],\n' in texto


def test_falha_da_fonte_mantem_o_json_anterior_e_registra_alerta(http_falso, tmp_path):
    pasta = tmp_path / "gente"
    pasta.mkdir()
    antigo = {"esquema": "1.0", "id": "gente.recortes", "unidade_desenho": 200000, "n_pessoas": 1015,
              "populacao_desenho": 203080756, "recortes": [{"id": "sexo", "grupos": [], "marca": "antigo"}]}
    (pasta / "recortes.json").write_text(json.dumps(antigo), encoding="utf-8")
    r = gente.executar(tmp_path, http=http_falso({"": ErroFonte("fora do ar")}))
    novo = json.loads((pasta / "recortes.json").read_text(encoding="utf-8"))
    assert novo["recortes"] == antigo["recortes"] and novo["n_pessoas"] == 1015
    assert r["status"]["sexo"]["situacao"] == "erro_fonte" and r["status"]["cidades"]["situacao"] == "erro_fonte"
    assert not (pasta / "cidades.json").exists()
    assert len(r["alertas"]) >= 14 and json.loads((pasta / "_status.json").read_text(encoding="utf-8"))["alertas"]
