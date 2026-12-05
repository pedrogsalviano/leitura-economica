"""U.S. Treasury — curva par diária (nominal) e curva real (TIPS), CSV por ano.

Parâmetros no catálogo: {"curva": "nominal", "coluna": "10 Yr"}  ou  {"curva": "real", "coluna": "10 YR"}

Observação da Fase 1: o endpoint apareceu com um dia de atraso em relação ao esperado. A data de
referência gravada é sempre a do próprio arquivo, nunca a data da coleta.
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date, datetime

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.treasury")
URL = ("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
       "daily-treasury-rates.csv/{ano}/all")
TIPO = {"nominal": "daily_treasury_yield_curve", "real": "daily_treasury_real_yield_curve"}


def interpretar(texto: str) -> dict[str, dict[str, float]]:
    """{coluna: {data_iso: valor}}"""
    leitor = csv.DictReader(io.StringIO(texto))
    if not leitor.fieldnames or leitor.fieldnames[0] != "Date":
        raise ErroFonte(f"Treasury: cabecalho inesperado {leitor.fieldnames}")
    saida: dict[str, dict[str, float]] = {c: {} for c in leitor.fieldnames[1:]}
    for linha in leitor:
        d = datetime.strptime(linha["Date"], "%m/%d/%Y").date().isoformat()
        for coluna, valor in linha.items():
            if coluna != "Date" and valor not in (None, "", "N/A"):
                saida[coluna][d] = float(valor)
    return saida


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    saida = {}
    for curva in {s["params"]["curva"] for s in series}:
        membros = [s for s in series if s["params"]["curva"] == curva]
        acumulado: dict[str, dict[str, float]] = {}
        try:
            for ano in range(inicio.year, fim.year + 1):
                ttl = 0 if ano == fim.year else 30 * 24 * 3600  # anos fechados não mudam
                texto = http.texto(URL.format(ano=ano), ttl=ttl, params={
                    "type": TIPO[curva], "field_tdr_date_value": str(ano), "page": "", "_format": "csv"})
                for coluna, obs in interpretar(texto).items():
                    acumulado.setdefault(coluna, {}).update(obs)
        except ErroFonte as e:
            log.error("Treasury (%s) falhou: %s", curva, e)
            for s in membros:
                saida[s["id"]] = e
            continue
        for s in membros:
            obs = {d: v for d, v in acumulado.get(s["params"]["coluna"], {}).items() if d >= inicio.isoformat()}
            saida[s["id"]] = ordenar(obs) if obs else ErroFonte(
                f"Treasury: coluna {s['params']['coluna']!r} sem dados")
            log.info("Treasury %s %s (%s): %d observacoes", curva, s["params"]["coluna"], s["id"], len(obs))
    return saida
