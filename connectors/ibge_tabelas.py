"""IBGE — tabelas de um período (Censo, PNAD Contínua), municípios, regiões e malhas.

Diferente de `ibge_sidra.py`, que lê séries no tempo para o Brasil, este módulo lê recortes: uma
tabela num período, com várias categorias, e a população por município. É usado pela página Gente
(`pipeline/gente.py`) e não entra no dicionário CONECTORES porque o contrato é outro.

Uma consulta é um dicionário:

    {"tabela": 9514, "variavel": 93, "periodo": "2022", "nivel": "n1/all",
     "classificacoes": {"2": "all", "287": "100362", "286": "113635"}}

`periodo` aceita um código ("2022", "202603") ou "last 1" (o mais recente).
"""
from __future__ import annotations

import logging

from .base import ErroFonte, Http

log = logging.getLogger("riobrembo.ibge_tabelas")
SIDRA = "https://apisidra.ibge.gov.br/values"
LOCALIDADES = "https://servicodados.ibge.gov.br/api/v1/localidades/municipios?view=nivelado"
MALHA_UF = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
            "?formato=application/json&qualidade=minima&intrarregiao=UF")
MALHA_MUNICIPIOS = ("https://servicodados.ibge.gov.br/api/v3/malhas/paises/BR"
                    "?formato=application/vnd.geo%2Bjson&qualidade=minima&intrarregiao=municipio")
DIA = 24 * 3600
PERIODOS = ("Ano", "Trimestre", "Mês", "Semestre")


def url_tabela(c: dict) -> str:
    variaveis = c["variavel"] if isinstance(c["variavel"], str) else str(c["variavel"])
    u = f"{SIDRA}/t/{c['tabela']}/{c.get('nivel', 'n1/all')}/v/{variaveis}/p/{str(c['periodo']).replace(' ', '%20')}"
    for cid, cats in c.get("classificacoes", {}).items():
        u += f"/c{cid}/{cats}"
    return u + "?formato=json"


def interpretar(linhas: list[dict]) -> list[dict]:
    """Transforma a resposta do SIDRA em linhas simples.

    Cada linha: {"valor": float | None, "variavel": código, "periodo": código, "local": código,
    "local_nome": nome, "cats": {nome da classificação: código}, "rotulos": {nome: rótulo}}.
    Valor "...", "-" ou "X" (sem dado ou sigilo) vira None.
    """
    if not isinstance(linhas, list) or not linhas or "V" not in linhas[0]:
        raise ErroFonte(f"SIDRA: resposta sem cabecalho esperado: {str(linhas)[:200]}")
    cab = linhas[0]
    dims = sorted((k[:-1] for k in cab if k.startswith("D") and k.endswith("C")), key=lambda d: int(d[1:]))
    nomes = {d: cab[d + "N"] for d in dims}
    d_var = next((d for d in dims if nomes[d] == "Variável"), None)
    d_per = next((d for d in dims if nomes[d].split(" ")[0] in PERIODOS), None)
    if not d_var or not d_per or dims[0] in (d_var, d_per):
        raise ErroFonte(f"SIDRA: dimensoes nao reconhecidas em {nomes}")
    d_loc = dims[0]
    d_cats = [d for d in dims if d not in (d_loc, d_var, d_per)]
    saida = []
    for l in linhas[1:]:
        try:
            valor = float(l["V"])
        except (TypeError, ValueError):
            valor = None
        saida.append({"valor": valor, "variavel": l[d_var + "C"], "periodo": l[d_per + "C"],
                      "local": l[d_loc + "C"], "local_nome": l[d_loc + "N"],
                      "cats": {nomes[d]: l[d + "C"] for d in d_cats},
                      "rotulos": {nomes[d]: l[d + "N"] for d in d_cats}})
    return saida


def tabela(http: Http, consulta: dict) -> list[dict]:
    linhas = http.json(url_tabela(consulta), timeout=180)
    return interpretar(linhas)


def achar(linhas: list[dict], variavel, codigos) -> dict:
    """A única linha da variável cujas categorias são exatamente `codigos` (em qualquer ordem)."""
    alvo = sorted(str(c) for c in codigos)
    achadas = [l for l in linhas if l["variavel"] == str(variavel) and sorted(l["cats"].values()) == alvo]
    if len(achadas) != 1:
        raise ErroFonte(f"SIDRA: esperava 1 linha para v{variavel} {alvo}, vieram {len(achadas)}")
    if achadas[0]["valor"] is None:
        raise ErroFonte(f"SIDRA: v{variavel} {alvo} veio sem valor")
    return achadas[0]


# ---- municípios -------------------------------------------------------------------------------
def populacao_municipios(http: Http) -> tuple[str, dict[str, int]]:
    """Censo 2022, tabela 4714: população residente de todos os municípios. Devolve (url, {código: pessoas})."""
    c = {"tabela": 4714, "variavel": 93, "periodo": "2022", "nivel": "n6/all"}
    linhas = tabela(http, c)
    pop = {l["local"]: int(l["valor"]) for l in linhas if l["valor"] is not None}
    if len(pop) < 5500:
        raise ErroFonte(f"SIDRA 4714: vieram so {len(pop)} municipios")
    return url_tabela(c), pop


def localidades(http: Http) -> dict[str, dict]:
    """Nome, UF e região geográfica intermediária de cada município (API de localidades)."""
    dados = http.json(LOCALIDADES, timeout=180, ttl=30 * DIA)
    saida = {}
    for m in dados:
        saida[str(m["municipio-id"])] = {
            "nome": m["municipio-nome"], "uf": m["UF-sigla"],
            "regiao": str(m["regiao-intermediaria-id"]), "regiao_nome": m["regiao-intermediaria-nome"]}
    if len(saida) < 5500:
        raise ErroFonte(f"localidades: vieram so {len(saida)} municipios")
    return saida


def malha_uf(http: Http) -> dict:
    """Contorno dos estados em TopoJSON, qualidade mínima (cerca de 31 KB)."""
    topo = http.json(MALHA_UF, timeout=180, ttl=30 * DIA)
    if topo.get("type") != "Topology" or not topo.get("arcs"):
        raise ErroFonte("malha UF: TopoJSON inesperado")
    return topo


def centroide(anel: list) -> tuple[float, float]:
    """Centro de área de um anel [lon, lat] (fórmula do polígono; em graus, sem projeção)."""
    a = cx = cy = 0.0
    for (x0, y0), (x1, y1) in zip(anel, anel[1:] + anel[:1]):
        f = x0 * y1 - x1 * y0
        a += f
        cx += (x0 + x1) * f
        cy += (y0 + y1) * f
    if abs(a) < 1e-12:  # anel degenerado: média simples
        return (sum(p[0] for p in anel) / len(anel), sum(p[1] for p in anel) / len(anel))
    return cx / (3 * a), cy / (3 * a)


def _area(anel: list) -> float:
    return abs(sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(anel, anel[1:] + anel[:1]))) / 2


def pontos_municipios(http: Http) -> dict[str, tuple[float, float]]:
    """Um ponto por município: centro de área do maior polígono da malha municipal (qualidade mínima).

    É aproximação: em municípios muito grandes o centro de área fica longe da sede.
    """
    geo = http.json(MALHA_MUNICIPIOS, timeout=300, ttl=30 * DIA)
    saida = {}
    for f in geo.get("features", []):
        g = f["geometry"]
        poligonos = g["coordinates"] if g["type"] == "MultiPolygon" else [g["coordinates"]]
        maior = max((p[0] for p in poligonos), key=_area)
        lon, lat = centroide(maior)
        saida[str(f["properties"]["codarea"])] = (round(lon, 3), round(lat, 3))
    if len(saida) < 5500:
        raise ErroFonte(f"malha municipal: vieram so {len(saida)} municipios")
    return saida
