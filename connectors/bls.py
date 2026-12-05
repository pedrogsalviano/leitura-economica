"""BLS (Bureau of Labor Statistics) — API pública v2.

Parâmetros no catálogo: {"serie": "CES0000000001"}

Sem chave: 25 consultas por dia, até 25 séries e 10 anos por consulta. Com BLS_API_KEY (opcional):
500 consultas, 50 séries, 20 anos. Todas as séries vão juntas em uma consulta por bloco de anos.
"""
from __future__ import annotations

import logging
import os
from datetime import date

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.bls")
URL = "https://api.bls.gov/publicAPI/v2/timeseries/data/"


def interpretar(resposta: dict) -> dict[str, dict[str, float]]:
    if resposta.get("status") != "REQUEST_SUCCEEDED":
        raise ErroFonte(f"BLS: {resposta.get('status')} {resposta.get('message')}")
    saida = {}
    for serie in resposta["Results"]["series"]:
        obs = {}
        for d in serie["data"]:
            if not d["period"].startswith("M") or d["period"] == "M13":
                continue
            try:
                obs[f"{d['year']}-{d['period'][1:]}-01"] = float(d["value"])
            except ValueError:
                continue  # "-" = mês não coletado
        saida[serie["seriesID"]] = obs
    return saida


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    chave = os.environ.get("BLS_API_KEY", "").strip()
    passo = 20 if chave else 10
    codigos = [s["params"]["serie"] for s in series]
    acumulado: dict[str, dict[str, float]] = {c: {} for c in codigos}
    try:
        ano = inicio.year
        while ano <= fim.year:
            corpo = {"seriesid": codigos, "startyear": str(ano), "endyear": str(min(ano + passo - 1, fim.year))}
            if chave:
                corpo["registrationkey"] = chave
            for codigo, obs in interpretar(http.json(URL, metodo="POST", json=corpo, timeout=120)).items():
                acumulado.setdefault(codigo, {}).update(obs)
            ano += passo
    except ErroFonte as e:
        msg = str(e).replace(chave, "***") if chave else str(e)
        log.error("BLS falhou: %s", msg)
        return {s["id"]: ErroFonte(msg) for s in series}
    saida = {}
    corte = inicio.replace(day=1).isoformat()
    for s in series:
        obs = {d: v for d, v in acumulado.get(s["params"]["serie"], {}).items() if d >= corte}
        saida[s["id"]] = ordenar(obs) if obs else ErroFonte(f"BLS: serie {s['params']['serie']} sem dados")
        log.info("BLS %s (%s): %d observacoes", s["params"]["serie"], s["id"], len(obs))
    return saida
