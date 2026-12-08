"""Dados da página Gente (sociodemografia): recortes do Censo 2022 e da PNAD Contínua, cidades e malhas.

    python -m pipeline.gente                 # grava data/gente/*.json
    python -m pipeline.gente --dados outra/pasta
    python -m pipeline.gente --sem-malhas    # só os recortes e as cidades

Saídas (esquema em docs/04-esquema.md, seção 10):
    data/gente/recortes.json   um bloco por recorte: base, grupos, quem fica fora da base, apoio
    data/gente/cidades.json    municípios com 50 mil habitantes ou mais e as 133 regiões intermediárias
    data/gente/malha_br.json   contorno dos estados (IBGE, TopoJSON)
    data/gente/mundo.json      contorno dos continentes (Natural Earth; desenho de fundo, não é dado)
    data/gente/_status.json    situação de cada item na última coleta (uso interno)

Regras:
- todo valor oficial guarda a `consulta` (tabela, variável, período e categorias) que o reproduz;
- grupo somado de várias categorias guarda as `partes`; número calculado aqui sai com `derivado: true`
  e a fórmula;
- a soma dos grupos tem de fechar com a base declarada (tolerância só de arredondamento da fonte);
- se um recorte falha, o bloco anterior é mantido e a falha vai para `_status.json`.
"""
from __future__ import annotations

import argparse
import json
import logging
import math
import re
import sys
from datetime import date, datetime, timezone
from pathlib import Path

from connectors import ibge_tabelas as ibge
from connectors import natural_earth
from connectors.base import ErroFonte, Http

from . import armazenamento as arm

log = logging.getLogger("riobrembo.gente")

UNIDADE = 200_000          # habitantes por pessoa desenhada (em teste no protótipo da Fase 2)
CORTE_CIDADE = 50_000      # municípios a partir daqui são listados um a um
PONTOS_POR_REGIAO = 8      # municípios menores usados para espalhar o "interior" de cada região
LICENCA = "IBGE: uso livre com citacao da fonte"
FONTE = "IBGE (SIDRA)"
CENSO = "Censo Demográfico 2022"
PNADC_TRI = "PNAD Contínua trimestral"
PNADC_ANUAL = "PNAD Contínua anual"
DATA_CENSO = "2022-08-01"  # data de referência do Censo 2022
MAX_ATRASO = {"decenal": 5000, "anual": 1000, "trimestral": 200}
C9514 = {"2": "6794", "287": "100362", "286": "113635"}


# ---- utilidades ---------------------------------------------------------------------------------
def _agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def data_do_periodo(codigo: str) -> str:
    """'2025' -> '2025-01-01'; '202603' (3º trimestre) -> '2026-07-01'."""
    if len(codigo) == 4:
        return date(int(codigo), 1, 1).isoformat()
    return date(int(codigo[:4]), (int(codigo[4:6]) - 1) * 3 + 1, 1).isoformat()


def maiores_restos(valores: list[float], n: int) -> list[int]:
    """Reparte n unidades na proporção de `valores`; a soma do resultado é sempre n."""
    total = sum(valores)
    if total <= 0 or n <= 0:
        return [0] * len(valores)
    cotas = [v * n / total for v in valores]
    inteiros = [math.floor(c) for c in cotas]
    ordem = sorted(range(len(valores)), key=lambda i: (-(cotas[i] - inteiros[i]), -valores[i], i))
    for i in ordem[: n - sum(inteiros)]:
        inteiros[i] += 1
    return inteiros


class Fonte:
    """Busca tabelas do SIDRA uma vez por consulta e devolve valores já com a `consulta` que os reproduz."""

    def __init__(self, http: Http):
        self.http = http
        self._memo: dict = {}
        self.usadas: list[str] = []  # enderecos consultados pelo recorte em montagem

    def linhas(self, tabela: int, variavel: int, periodo: str, classificacoes: dict) -> list[dict]:
        c = {"tabela": tabela, "variavel": variavel, "periodo": periodo, "classificacoes": classificacoes}
        u = ibge.url_tabela(c)
        if u not in self._memo:
            self._memo[u] = ibge.tabela(self.http, c)
        if u not in self.usadas:
            self.usadas.append(u)
        return self._memo[u]

    def ponto(self, tabela: int, variavel: int, periodo: str, cats: dict, varia: str | None = None) -> dict:
        """Um valor. `cats` fixa todas as classificações; `varia` é a que a busca traz inteira ("all")."""
        busca = dict(cats)
        if varia:
            busca[varia] = "all"
        linha = ibge.achar(self.linhas(tabela, variavel, periodo, busca), variavel, cats.values())
        return {"valor": _numero(linha["valor"]), "rotulo": " / ".join(linha["rotulos"].values()) or None,
                "consulta": {"tabela": tabela, "variavel": variavel, "periodo": linha["periodo"],
                             "classificacao": {str(k): str(v) for k, v in cats.items()}}}


def _numero(v: float):
    return int(v) if float(v).is_integer() else v


def grupo(id: str, pt: str, en: str, partes: list[dict]) -> dict:
    return {"id": id, "nome": pt, "nome_en": en, "valor": _numero(sum(p["valor"] for p in partes)),
            "derivado": len(partes) > 1, "partes": partes}


def derivado(id: str, pt: str, en: str, valor, formula: str) -> dict:
    return {"id": id, "nome": pt, "nome_en": en, "valor": _numero(valor), "derivado": True,
            "formula": formula, "partes": []}


def recorte(id: str, *, pesquisa: str, frequencia: str, tabela: int, variavel: int, unidade: str,
            base: dict, base_nome: tuple[str, str], grupos: list[dict], fora: list[dict] | None = None,
            apoio: list[dict] | None = None, tolerancia: float = 0, resto: tuple[str, str, str] | None = None,
            urls: list[str] | None = None, **extras) -> dict:
    """Monta e valida um recorte: fecha a soma com a base e calcula os percentuais."""
    soma = sum(g["valor"] for g in grupos)
    dif = base["valor"] - soma
    if abs(dif) > tolerancia:
        if not resto or dif < 0:
            raise ErroFonte(f"{id}: grupos somam {soma} e a base e {base['valor']} (diferenca {dif})")
        grupos = grupos + [derivado(resto[0], resto[1], resto[2], dif,
                                    "base menos a soma dos grupos publicados")]
        dif = 0
    for g in grupos:
        if g["valor"] < 0:
            raise ErroFonte(f"{id}: grupo {g['id']} negativo")
        g["pct"] = round(100 * g["valor"] / base["valor"], 2)
    periodo = base["consulta"]["periodo"]
    return {
        "id": id, "pesquisa": pesquisa, "fonte": FONTE, "codigo": f"SIDRA {tabela} / v{variavel}",
        "url": (urls or [None])[0], "urls": urls or [], "licenca": LICENCA, "frequencia": frequencia,
        "max_atraso_dias": MAX_ATRASO[frequencia], "periodo": periodo,
        "data_referencia": DATA_CENSO if pesquisa == CENSO else data_do_periodo(periodo),
        "unidade": unidade,
        "base": {"nome": base_nome[0], "nome_en": base_nome[1], **base},
        "diferenca_arredondamento": _numero(dif), "grupos": grupos, "fora_da_base": fora or [],
        "apoio": apoio or [], **extras}


def desenhar(rec: dict, n: int) -> None:
    """Reparte as n pessoas desenhadas entre os grupos e quem está fora da base."""
    universo = rec["grupos"] + rec["fora_da_base"]
    for item, k in zip(universo, maiores_restos([x["valor"] for x in universo], n)):
        item["pessoas"] = k
        if k == 0 and item["valor"] > 0:
            item["menos_de_uma_unidade"] = True


# ---- Censo 2022: peças comuns ---------------------------------------------------------------------
def censo_total(f: Fonte) -> dict:
    return f.ponto(9514, 93, "2022", C9514)


def censo_faixas(f: Fonte) -> list[tuple[int, int | None, dict]]:
    """Faixas de cinco anos da tabela 9514 (0 a 4 ... 95 a 99, 100 ou mais), com a soma conferida."""
    busca = dict(C9514, **{"287": "all"})
    linhas = f.linhas(9514, 93, "2022", busca)
    faixas = []
    for l in linhas:
        rotulo, codigo = l["rotulos"]["Idade"], l["cats"]["Idade"]
        m = re.fullmatch(r"(\d+) a (\d+) anos", rotulo)
        if m and int(m[2]) - int(m[1]) == 4:
            lo, hi = int(m[1]), int(m[2])
        elif rotulo == "100 anos ou mais":
            lo, hi = 100, None
        else:
            continue
        faixas.append((lo, hi, f.ponto(9514, 93, "2022", dict(C9514, **{"287": codigo}), varia="287")))
    faixas.sort(key=lambda x: x[0])
    total = censo_total(f)["valor"]
    if len(faixas) != 21 or sum(p["valor"] for _, _, p in faixas) != total:
        raise ErroFonte(f"9514: {len(faixas)} faixas de idade somam "
                        f"{sum(p['valor'] for _, _, p in faixas)} e o total e {total}")
    return faixas


def _faixa(faixas, lo: int, hi: int | None) -> list[dict]:
    return [p for a, b, p in faixas if a >= lo and (hi is None or (b is not None and b <= hi))]


def _fora_por_idade(f: Fonte, id: str, pt: str, en: str, base: dict, ate: int) -> dict:
    """Quem fica fora de uma base do Censo por idade (ex.: menores de 10 anos) = total menos a base.

    A base de questionário da amostra é uma estimativa; confere-se que a diferença bate com a soma das
    faixas de idade da contagem (tabela 9514) com folga de 1%.
    """
    total = censo_total(f)["valor"]
    valor = total - base["valor"]
    pela_idade = sum(p["valor"] for p in _faixa(censo_faixas(f), 0, ate))
    if valor <= 0 or abs(valor - pela_idade) > 0.01 * pela_idade:
        raise ErroFonte(f"{id}: total menos base = {valor}, mas as faixas de idade somam {pela_idade}")
    d = derivado(id, pt, en, valor, "populacao residente (SIDRA 9514) menos a base do recorte")
    d["conferencia_pela_idade"] = _numero(pela_idade)
    return d


# ---- recortes -------------------------------------------------------------------------------------
def r_populacao(f: Fonte) -> dict:
    total = censo_total(f)
    est = f.ponto(6579, 9324, "last 1", {})
    apoio = [{"id": "estimativa", "nome": "População residente estimada", "nome_en": "Estimated resident population",
              "unidade": "pessoas", "codigo": "SIDRA 6579 / v9324", "pesquisa": "Estimativas de População",
              "data_referencia": data_do_periodo(est["consulta"]["periodo"]), **est}]
    return recorte("populacao", pesquisa=CENSO, frequencia="decenal", tabela=9514, variavel=93, unidade="pessoas",
                   base=total, base_nome=("População residente", "Resident population"),
                   grupos=[grupo("todos", "População residente", "Resident population", [total])],
                   apoio=apoio)


def r_sexo(f: Fonte) -> dict:
    p = lambda c: f.ponto(9514, 93, "2022", dict(C9514, **{"2": c}), varia="2")
    return recorte("sexo", pesquisa=CENSO, frequencia="decenal", tabela=9514, variavel=93, unidade="pessoas",
                   base=censo_total(f), base_nome=("População residente", "Resident population"),
                   grupos=[grupo("mulheres", "Mulheres", "Women", [p("5")]),
                           grupo("homens", "Homens", "Men", [p("4")])])


def r_idade(f: Fonte) -> dict:
    faixas = censo_faixas(f)
    g = [grupo("0_14", "0 a 14 anos", "Ages 0 to 14", _faixa(faixas, 0, 14)),
         grupo("15_64", "15 a 64 anos", "Ages 15 to 64", _faixa(faixas, 15, 64)),
         grupo("65_mais", "65 anos ou mais", "Ages 65 and over", _faixa(faixas, 65, None))]
    razao = round(100 * (g[0]["valor"] + g[2]["valor"]) / g[1]["valor"], 1)
    apoio = [{"id": "razao_dependencia", "nome": "Dependentes (0 a 14 e 65 ou mais) para cada 100 pessoas de 15 a 64 anos",
              "nome_en": "Dependents (0-14 and 65+) per 100 people aged 15-64", "unidade": "por 100",
              "valor": razao, "derivado": True, "formula": "100 * (0_14 + 65_mais) / 15_64"}]
    return recorte("idade", pesquisa=CENSO, frequencia="decenal", tabela=9514, variavel=93, unidade="pessoas",
                   base=censo_total(f), base_nome=("População residente", "Resident population"), grupos=g,
                   apoio=apoio,
                   faixas=[{"de": a, "ate": b, "valor": p["valor"], "consulta": p["consulta"]} for a, b, p in faixas])


def r_cor(f: Fonte) -> dict:
    p = lambda c: f.ponto(9605, 93, "2022", {"86": c}, varia="86")
    base = p("95251")
    if base["valor"] != censo_total(f)["valor"]:
        raise ErroFonte("9605: total difere da populacao residente da 9514")
    return recorte("cor", pesquisa=CENSO, frequencia="decenal", tabela=9605, variavel=93, unidade="pessoas",
                   base=base, base_nome=("População residente", "Resident population"),
                   grupos=[grupo("parda", "Parda", "Brown (parda)", [p("2779")]),
                           grupo("branca", "Branca", "White", [p("2776")]),
                           grupo("preta", "Preta", "Black", [p("2777")]),
                           grupo("indigena", "Indígena", "Indigenous", [p("2780")]),
                           grupo("amarela", "Amarela", "Asian (amarela)", [p("2778")])],
                   resto=("sem_declaracao", "Sem declaração", "Not declared"))


def r_situacao(f: Fonte) -> dict:
    p = lambda c: f.ponto(9923, 93, "2022", {"1": c}, varia="1")
    base = p("6795")
    if base["valor"] != censo_total(f)["valor"]:
        raise ErroFonte("9923: total difere da populacao residente da 9514")
    return recorte("situacao", pesquisa=CENSO, frequencia="decenal", tabela=9923, variavel=93, unidade="pessoas",
                   base=base, base_nome=("População residente", "Resident population"),
                   grupos=[grupo("urbana", "Área urbana", "Urban areas", [p("1")]),
                           grupo("rural", "Área rural", "Rural areas", [p("2")])])


def _forca(f: Fonte) -> dict:
    """PNAD Contínua trimestral: os quatro grupos que cobrem a população inteira, no mesmo trimestre."""
    c = lambda cod: f.ponto(4092, 1641, "last 1", {"629": cod}, varia="629")
    d = {"ocupados": c("32387"), "desocupados": c("32446"), "fora_forca": c("32447"), "pop_14_mais": c("32385")}
    tri = d["ocupados"]["consulta"]["periodo"]
    d["menores_14"] = f.ponto(5918, 606, tri, {"58": "40288"}, varia="58")
    d["populacao"] = f.ponto(5918, 606, tri, {"58": "95253"}, varia="58")
    return d


def _fora_do_trabalho(d: dict) -> list[dict]:
    return [grupo("desocupados", "Desocupados (procuram trabalho)", "Unemployed (looking for work)", [d["desocupados"]]),
            grupo("fora_forca", "Fora da força de trabalho", "Outside the labor force", [d["fora_forca"]]),
            grupo("menores_14", "Menores de 14 anos", "Under 14", [d["menores_14"]])]


def r_trabalho(f: Fonte) -> dict:
    d = _forca(f)
    forca = d["ocupados"]["valor"] + d["desocupados"]["valor"]
    apoio = [{"id": "participacao", "nome": "Taxa de participação na força de trabalho (14 anos ou mais)",
              "nome_en": "Labor force participation rate (14 and over)", "unidade": "%",
              "valor": round(100 * forca / d["pop_14_mais"]["valor"], 1), "derivado": True,
              "formula": "100 * (ocupados + desocupados) / pessoas de 14 anos ou mais"},
             {"id": "pop_14_mais", "nome": "Pessoas de 14 anos ou mais", "nome_en": "People aged 14 and over",
              "unidade": "mil pessoas", "codigo": "SIDRA 4092 / v1641", **d["pop_14_mais"]}]
    return recorte("trabalho", pesquisa=PNADC_TRI, frequencia="trimestral", tabela=4092, variavel=1641,
                   unidade="mil pessoas", base=d["populacao"], base_nome=("População", "Population"),
                   grupos=[grupo("ocupados", "Ocupados", "Employed", [d["ocupados"]])] + _fora_do_trabalho(d),
                   apoio=apoio, tolerancia=4, codigo_extra="SIDRA 5918 / v606 (população e menores de 14 anos)")


def r_setor(f: Fonte) -> dict:
    d = _forca(f)
    tri = d["ocupados"]["consulta"]["periodo"]
    p = lambda c: f.ponto(5434, 4090, tri, {"888": c}, varia="888")
    informal = f.ponto(8529, 12466, tri, {})
    apoio = [{"id": "informalidade", "nome": "Taxa de informalidade dos ocupados", "nome_en": "Informality rate among the employed",
              "unidade": "%", "codigo": "SIDRA 8529 / v12466", **informal}]
    servicos = ["47950", "56622", "56623", "56624", "60032", "56627", "56628"]
    return recorte("setor", pesquisa=PNADC_TRI, frequencia="trimestral", tabela=5434, variavel=4090,
                   unidade="mil pessoas", base=p("47946"), base_nome=("Ocupados", "Employed"),
                   grupos=[grupo("servicos", "Comércio e serviços", "Trade and services", [p(c) for c in servicos]),
                           grupo("industria", "Indústria e construção", "Industry and construction", [p("47948"), p("47949")]),
                           grupo("agro", "Agropecuária", "Agriculture", [p("47947")]),
                           grupo("mal_definidas", "Atividades mal definidas", "Ill-defined activities", [p("60033")])],
                   fora=_fora_do_trabalho(d), apoio=apoio, tolerancia=11)


def r_vinculo(f: Fonte) -> dict:
    d = _forca(f)
    tri = d["ocupados"]["consulta"]["periodo"]
    p = lambda c: f.ponto(4097, 4090, tri, {"11913": c}, varia="11913")
    return recorte("vinculo", pesquisa=PNADC_TRI, frequencia="trimestral", tabela=4097, variavel=4090,
                   unidade="mil pessoas", base=p("96165"), base_nome=("Ocupados", "Employed"),
                   grupos=[grupo("privado_com_carteira", "Empregado do setor privado com carteira",
                                 "Private-sector employee with a formal contract", [p("31722")]),
                           grupo("conta_propria", "Conta própria", "Self-employed", [p("96171")]),
                           grupo("privado_sem_carteira", "Empregado do setor privado sem carteira",
                                 "Private-sector employee without a formal contract", [p("31723")]),
                           grupo("setor_publico", "Empregado do setor público", "Public-sector employee", [p("31727")]),
                           grupo("domestico", "Trabalhador doméstico", "Domestic worker", [p("31724")]),
                           grupo("empregador", "Empregador", "Employer", [p("96170")]),
                           grupo("familiar", "Trabalhador familiar auxiliar", "Contributing family worker", [p("31731")])],
                   fora=_fora_do_trabalho(d), tolerancia=7)


PERCENTIS = [(5, "49259"), (10, "49260"), (20, "49261"), (30, "49262"), (40, "49263"), (50, "49264"),
             (60, "49265"), (70, "49266"), (80, "49267"), (90, "49268"), (95, "49269"), (99, "49270")]


def r_renda(f: Fonte) -> dict:
    pontos = [{"p": k, **f.ponto(7438, 10769, "last 1", {"1019": c}, varia="1019")} for k, c in PERCENTIS]
    valores = [x["valor"] for x in pontos]
    if valores != sorted(valores) or valores[0] <= 0:
        raise ErroFonte(f"7438: limites de renda fora de ordem: {valores}")
    periodo = pontos[0]["consulta"]["periodo"]
    return {"id": "renda", "tipo": "percentis", "pesquisa": PNADC_ANUAL, "fonte": FONTE,
            "codigo": "SIDRA 7438 / v10769", "url": None, "urls": [], "licenca": LICENCA,
            "frequencia": "anual", "max_atraso_dias": MAX_ATRASO["anual"], "periodo": periodo,
            "data_referencia": data_do_periodo(periodo), "unidade": "R$ por pessoa do domicílio, por mês",
            "nota": "Limite superior de cada classe de percentual das pessoas, em ordem crescente de rendimento "
                    "domiciliar per capita, a preços médios do ano.",
            "pontos": pontos}


def r_escolaridade(f: Fonte) -> dict:
    p = lambda c: f.ponto(10061, 2667, "2022", {"1568": c, "58": "108866", "2": "6794", "86": "95251"}, varia="1568")
    base = p("120704")
    return recorte("escolaridade", pesquisa=CENSO, frequencia="decenal", tabela=10061, variavel=2667,
                   unidade="pessoas", base=base, base_nome=("Pessoas de 25 anos ou mais", "People aged 25 and over"),
                   grupos=[grupo("sem_fundamental", "Sem instrução ou fundamental incompleto",
                                 "No schooling or incomplete primary", [p("9493")]),
                           grupo("fundamental", "Fundamental completo ou médio incompleto",
                                 "Primary complete or incomplete secondary", [p("9494")]),
                           grupo("medio", "Médio completo ou superior incompleto",
                                 "Secondary complete or incomplete higher education", [p("9495")]),
                           grupo("superior", "Superior completo", "Higher education complete", [p("99713")])],
                   fora=[_fora_por_idade(f, "menores_25", "Menores de 25 anos", "Under 25", base, 24)], tolerancia=5)


def r_internet(f: Fonte) -> dict:
    p = lambda c: f.ponto(6793, 140, "last 1", {"1": "6795", "2": "6794", "422": c}, varia="422")
    base = p("10979")
    ano = base["consulta"]["periodo"]
    criancas = [f.ponto(6407, 606, ano, {"2": "6794", "58": c}, varia="58") for c in ("1140", "1141")]
    return recorte("internet", pesquisa=PNADC_ANUAL, frequencia="anual", tabela=6793, variavel=140,
                   unidade="mil pessoas", base=base, base_nome=("Pessoas de 10 anos ou mais", "People aged 10 and over"),
                   grupos=[grupo("usaram", "Usaram a internet nos últimos três meses",
                                 "Used the internet in the last three months", [p("48578")]),
                           grupo("nao_usaram", "Não usaram", "Did not use it", [p("48579")])],
                   fora=[grupo("menores_10", "Menores de 10 anos", "Under 10", criancas)], tolerancia=3,
                   codigo_extra="SIDRA 6407 / v606 (menores de 10 anos)")


def r_religiao(f: Fonte) -> dict:
    p = lambda c: f.ponto(9537, 140, "2022", {"133": c, "2": "6794", "58": "95253"}, varia="133")
    base = p("95278")
    return recorte("religiao", pesquisa=CENSO, frequencia="decenal", tabela=9537, variavel=140, unidade="pessoas",
                   base=base, base_nome=("Pessoas de 10 anos ou mais", "People aged 10 and over"),
                   grupos=[grupo("catolica", "Católica apostólica romana", "Roman Catholic", [p("95263")]),
                           grupo("evangelicas", "Evangélicas", "Evangelical", [p("95277")]),
                           grupo("sem_religiao", "Sem religião", "No religion", [p("2836")]),
                           grupo("outras", "Outras religiosidades", "Other religions", [p("95275")]),
                           grupo("espirita", "Espírita", "Spiritist", [p("2826")]),
                           grupo("umbanda_candomble", "Umbanda e candomblé", "Umbanda and Candomblé", [p("2827")]),
                           grupo("demais", "Tradições indígenas, não sabe e sem declaração",
                                 "Indigenous traditions, unknown and not declared",
                                 [p("95274"), p("12890"), p("2837")])],
                   fora=[_fora_por_idade(f, "menores_10", "Menores de 10 anos", "Under 10", base, 9)], tolerancia=10)


RECORTES = [("populacao", r_populacao), ("sexo", r_sexo), ("idade", r_idade), ("cor", r_cor),
            ("situacao", r_situacao), ("trabalho", r_trabalho), ("setor", r_setor), ("vinculo", r_vinculo),
            ("renda", r_renda), ("escolaridade", r_escolaridade), ("internet", r_internet),
            ("religiao", r_religiao)]


# ---- cidades e regiões ------------------------------------------------------------------------------
def montar_cidades(url: str, pop: dict[str, int], locais: dict[str, dict], pontos: dict[str, tuple],
                   total_censo: int) -> dict:
    if sum(pop.values()) != total_censo:
        raise ErroFonte(f"4714: municipios somam {sum(pop.values())} e o Censo conta {total_censo}")
    faltam = [c for c in pop if c not in locais or c not in pontos]
    if faltam:
        raise ErroFonte(f"{len(faltam)} municipio(s) sem regiao ou sem ponto na malha: {faltam[:5]}")
    cidades, regioes = [], {}
    for cod, n in pop.items():
        loc, (lon, lat) = locais[cod], pontos[cod]
        r = regioes.setdefault(loc["regiao"], {"codigo": loc["regiao"], "nome": loc["regiao_nome"], "uf": loc["uf"],
                                               "populacao": 0, "pop_cidades": 0, "pop_menores": 0, "n_menores": 0,
                                               "_sx": 0.0, "_sy": 0.0, "_menores": []})
        r["populacao"] += n
        r["_sx"] += lon * n
        r["_sy"] += lat * n
        if n >= CORTE_CIDADE:
            cidades.append([cod, loc["nome"], loc["uf"], loc["regiao"], lon, lat, n])
            r["pop_cidades"] += n
        else:
            r["pop_menores"] += n
            r["n_menores"] += 1
            r["_menores"].append((n, lon, lat))
    cidades.sort(key=lambda c: (-c[6], c[0]))
    lista = []
    for r in sorted(regioes.values(), key=lambda r: r["codigo"]):
        r["lon"] = round(r.pop("_sx") / r["populacao"], 3)
        r["lat"] = round(r.pop("_sy") / r["populacao"], 3)
        r["pontos"] = [[lon, lat, n] for n, lon, lat in sorted(r.pop("_menores"), reverse=True)[:PONTOS_POR_REGIAO]]
        lista.append(r)
    return {
        "esquema": arm.VERSAO_ESQUEMA, "id": "gente.cidades", "pesquisa": CENSO, "fonte": FONTE,
        "codigo": "SIDRA 4714 / v93", "url": url, "licenca": LICENCA, "frequencia": "decenal",
        "max_atraso_dias": MAX_ATRASO["decenal"], "periodo": "2022", "data_referencia": DATA_CENSO,
        "unidade": "pessoas", "corte_cidade": CORTE_CIDADE,
        "populacao_total": total_censo, "n_municipios": len(pop),
        "fonte_regioes": "IBGE (API de localidades): regioes geograficas intermediarias",
        "url_regioes": ibge.LOCALIDADES,
        "fonte_posicao": "Calculo proprietario sobre a malha municipal do IBGE: centro de area do maior poligono",
        "url_posicao": ibge.MALHA_MUNICIPIOS,
        "nota_posicao": "A posição é o centro de área do município, não a sede. Em municípios muito grandes "
                        "os dois pontos ficam distantes.",
        "colunas": ["codigo", "nome", "uf", "regiao", "lon", "lat", "populacao"],
        "cidades": cidades, "regioes": lista}


# ---- execução ---------------------------------------------------------------------------------------
def _texto_compacto(doc: dict, listas: tuple[str, ...]) -> str:
    """Metadados indentados; cada item das `listas` numa linha; o resto das chaves grandes sem espaços.

    Coordenadas com um número por linha triplicariam o tamanho do arquivo.
    """
    partes = []
    for k, v in doc.items():
        chave = json.dumps(k, ensure_ascii=False)
        if k in listas:
            itens = ",\n".join("  " + json.dumps(x, ensure_ascii=False, separators=(",", ":")) for x in v)
            partes.append(f" {chave}: [\n{itens}\n ]")
        elif isinstance(v, (dict, list)):
            partes.append(f" {chave}: " + json.dumps(v, ensure_ascii=False, separators=(",", ":")))
        else:
            partes.append(f" {chave}: " + json.dumps(v, ensure_ascii=False))
    return "{\n" + ",\n".join(partes) + "\n}\n"


def _gravar_se_mudou(caminho: Path, doc: dict, agora: str, listas: tuple[str, ...] | None = None) -> str:
    """Grava com coletado_em sempre e atualizado_em só quando o conteúdo muda."""
    antigo = arm.ler_json(caminho) or {}
    tempo = ("coletado_em", "atualizado_em", "gerado_em")
    mudou = {k: v for k, v in antigo.items() if k not in tempo} != {k: v for k, v in doc.items() if k not in tempo}
    doc["coletado_em"] = agora
    doc["atualizado_em"] = agora if mudou or "atualizado_em" not in antigo else antigo["atualizado_em"]
    if listas is None:
        arm.gravar_json(caminho, doc)
    else:
        arm._gravar_atomico(caminho, _texto_compacto(doc, listas))
    return "atualizada" if mudou else "sem_novidade"


def executar(dados: Path, *, http: Http | None = None, com_malhas: bool = True) -> dict:
    http = http or Http()
    agora = _agora()
    pasta = dados / "gente"
    status: dict = {}
    alertas: list = []

    def falhou(item: str, e: Exception) -> None:
        log.error("gente/%s falhou (mantido o JSON anterior): %s", item, e)
        status[item] = {"situacao": "erro_fonte", "detalhe": str(e)[:300]}
        alertas.append({"serie": f"gente.{item}", "tipo": "erro_fonte", "mensagem": str(e)[:300]})

    # recortes: cada um falha sozinho; o bloco anterior é mantido
    f = Fonte(http)
    antigo = arm.ler_json(pasta / "recortes.json") or {}
    antigos = {r["id"]: r for r in antigo.get("recortes", [])}
    total = n = None
    try:
        total = censo_total(f)["valor"]
        n = round(total / UNIDADE)
    except ErroFonte as e:
        falhou("populacao_desenho", e)
    recortes = []
    for rid, funcao in RECORTES:
        try:
            if n is None:
                raise ErroFonte("sem a populacao do Censo nao ha como repartir as pessoas desenhadas")
            f.usadas = []
            rec = funcao(f)
            tabela = rec["codigo"].split()[1]
            rec["urls"] = list(f.usadas)
            rec["url"] = next((u for u in f.usadas if f"/t/{tabela}/" in u), None)
            if rec.get("tipo") != "percentis":
                desenhar(rec, n)
            recortes.append(rec)
            status[rid] = {"situacao": "sem_novidade" if antigos.get(rid) == rec else "atualizada",
                           "data_referencia": rec["data_referencia"]}
        except Exception as e:  # um recorte quebrado não derruba os outros
            falhou(rid, e)
            if rid in antigos:
                recortes.append(antigos[rid])
    if recortes:
        doc = {"esquema": arm.VERSAO_ESQUEMA, "id": "gente.recortes",
               "unidade_desenho": UNIDADE if n else antigo.get("unidade_desenho"),
               "n_pessoas": n or antigo.get("n_pessoas"),
               "populacao_desenho": total or antigo.get("populacao_desenho"),
               "nota_desenho": "Cada pessoa desenhada vale unidade_desenho habitantes do Censo 2022. Em recortes de "
                               "outra pesquisa as pessoas são repartidas pelas proporções daquela pesquisa.",
               "recortes": recortes}
        _gravar_se_mudou(pasta / "recortes.json", doc, agora)

    # cidades
    try:
        if total is None:
            raise ErroFonte("sem a populacao do Censo nao ha como conferir a soma dos municipios")
        url, pop = ibge.populacao_municipios(http)
        doc = montar_cidades(url, pop, ibge.localidades(http), ibge.pontos_municipios(http), total)
        status["cidades"] = {"situacao": _gravar_se_mudou(pasta / "cidades.json", doc, agora, ("cidades", "regioes")),
                             "data_referencia": DATA_CENSO}
    except Exception as e:
        falhou("cidades", e)

    if com_malhas:
        try:
            doc = {"esquema": arm.VERSAO_ESQUEMA, "id": "gente.malha_br", "fonte": "IBGE (API de malhas)",
                   "codigo": "malhas v3 / paises/BR / intrarregiao=UF / qualidade=minima", "url": ibge.MALHA_UF,
                   "licenca": LICENCA, "formato": "TopoJSON", "topojson": ibge.malha_uf(http)}
            status["malha_br"] = {"situacao": _gravar_se_mudou(pasta / "malha_br.json", doc, agora, ())}
        except Exception as e:
            falhou("malha_br", e)
        try:
            doc = {"esquema": arm.VERSAO_ESQUEMA, "id": "gente.mundo", "oficial": False,
                   "fonte": f"Natural Earth {natural_earth.VERSAO} (ne_110m_land)", "url": natural_earth.URL,
                   "licenca": "Dominio publico (Natural Earth)",
                   "nota": "Contorno dos continentes: desenho de fundo do globo. Não é fonte oficial e nenhum "
                           "número do site sai daqui.",
                   "aneis": natural_earth.continentes(http)}
            status["mundo"] = {"situacao": _gravar_se_mudou(pasta / "mundo.json", doc, agora, ("aneis",))}
        except Exception as e:
            falhou("mundo", e)

    arm.gravar_json(pasta / "_status.json", {"gerado_em": agora, "itens": dict(sorted(status.items())),
                                             "alertas": alertas})
    log.info("GENTE: %s | alertas: %d | chamadas HTTP: %d",
             {k: v["situacao"] for k, v in status.items()}, len(alertas), getattr(http, "chamadas", 0))
    return {"status": status, "alertas": alertas}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Dados da pagina Gente")
    p.add_argument("--dados", default="data", help="pasta de saida")
    p.add_argument("--sem-malhas", action="store_true", help="nao baixa os contornos")
    p.add_argument("-v", "--verboso", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verboso else logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s", datefmt="%H:%M:%S")
    r = executar(Path(a.dados), com_malhas=not a.sem_malhas)
    return 1 if r["alertas"] else 0


if __name__ == "__main__":
    sys.exit(main())
