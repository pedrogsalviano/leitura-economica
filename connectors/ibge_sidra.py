"""IBGE — SIDRA (API de valores).

Parâmetros no catálogo:
  {"tabela": 1737, "variavel": 63, "periodo": "mensal"}
  {"tabela": 5932, "variavel": 6564, "classificacao": "c11255/90707", "periodo": "trimestral"}
  periodo: "mensal" (AAAAMM), "trimestral" (AAAA0T) ou "trimestre_movel" (AAAAMM = mês final)

Datas gravadas: primeiro dia do mês (mensal e trimestre móvel) ou do trimestre.
"""
from __future__ import annotations

import logging
from datetime import date

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.ibge_sidra")
BASE = "https://apisidra.ibge.gov.br/values"


def data_do_periodo(codigo: str, tipo: str) -> str:
    ano = int(codigo[:4])
    if tipo == "trimestral":
        return date(ano, (int(codigo[4:6]) - 1) * 3 + 1, 1).isoformat()
    return date(ano, int(codigo[4:6]), 1).isoformat()


def url_da_serie(p: dict, periodos: str) -> str:
    u = f"{BASE}/t/{p['tabela']}/n1/all/v/{p['variavel']}/p/{periodos}"
    if p.get("classificacao"):
        u += "/" + p["classificacao"]
    return u + "?formato=json"


def interpretar(linhas: list[dict], tipo: str) -> list[tuple[str, float]]:
    if not linhas or "V" not in linhas[0]:
        raise ErroFonte("SIDRA: resposta sem cabecalho esperado")
    # a coluna do período é a única cujo nome (no cabeçalho) começa com Mês/Trimestre/Ano
    cab = linhas[0]
    col = next((k for k, v in cab.items() if k.endswith("C") and k.startswith("D")
                and str(v).split(" ")[0] in ("Mês", "Trimestre", "Ano")), None)
    if not col:
        raise ErroFonte(f"SIDRA: coluna de periodo nao encontrada em {cab}")
    obs = {}
    for l in linhas[1:]:
        try:
            obs[data_do_periodo(l[col], tipo)] = float(l["V"])
        except ValueError:
            continue  # "...", "-", "X": sem dado
    return ordenar(obs)


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    saida = {}
    carga_completa = (fim - inicio).days > 365 * 3
    for s in series:
        p = s["params"]
        periodos = "all" if carga_completa else "last%2036"
        try:
            linhas = http.json(url_da_serie(p, periodos), timeout=120)
            if not isinstance(linhas, list):
                raise ErroFonte(f"SIDRA {p['tabela']}: {str(linhas)[:200]}")
            obs = [(d, v) for d, v in interpretar(linhas, p["periodo"]) if d >= inicio.isoformat()]
            saida[s["id"]] = obs
            log.info("SIDRA %s/v%s (%s): %d observacoes", p["tabela"], p["variavel"], s["id"], len(obs))
        except ErroFonte as e:
            log.error("SIDRA %s (%s) falhou: %s", p["tabela"], s["id"], e)
            saida[s["id"]] = e
    return saida
