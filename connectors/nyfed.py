"""Federal Reserve Bank of New York — Markets API: taxa efetiva dos Fed funds e faixa-alvo.

Parâmetros no catálogo: {"campo": "percentRate" | "targetRateFrom" | "targetRateTo"}
Sem chave. O dado de um dia útil sai às 9:00 ET do dia útil seguinte.
"""
from __future__ import annotations

import logging
from datetime import date

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.nyfed")
URL = "https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json"


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    try:
        dados = http.json(URL, timeout=120, params={"startDate": inicio.isoformat(), "endDate": fim.isoformat()})
        linhas = dados["refRates"]
    except (ErroFonte, KeyError) as e:
        log.error("NY Fed falhou: %s", e)
        return {s["id"]: ErroFonte(f"NY Fed: {e}") for s in series}
    saida = {}
    for s in series:
        campo = s["params"]["campo"]
        saida[s["id"]] = ordenar({l["effectiveDate"]: float(l[campo]) for l in linhas if l.get(campo) is not None})
        log.info("NY Fed %s (%s): %d observacoes", campo, s["id"], len(saida[s["id"]]))
    return saida
