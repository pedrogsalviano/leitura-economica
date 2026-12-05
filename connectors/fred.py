"""FRED (Federal Reserve Bank of St. Louis) — API oficial, exige chave gratuita.

Parâmetros no catálogo: {"serie": "GDPNOW"}
A chave vem da variável de ambiente FRED_API_KEY (GitHub Secret). Sem chave, cada série devolve
SemChave: o pipeline registra "sem_chave" e segue, sem abrir alerta.
"""
from __future__ import annotations

import logging
import os
from datetime import date

from .base import ErroFonte, Http, SemChave, ordenar

log = logging.getLogger("riobrembo.fred")
URL = "https://api.stlouisfed.org/fred/series/observations"


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    chave = os.environ.get("FRED_API_KEY", "").strip()
    if not chave:
        log.warning("FRED_API_KEY ausente: %d serie(s) do FRED puladas", len(series))
        return {s["id"]: SemChave("FRED_API_KEY nao configurada") for s in series}
    saida = {}
    for s in series:
        try:
            dados = http.json(URL, params={
                "series_id": s["params"]["serie"], "api_key": chave, "file_type": "json",
                "observation_start": inicio.isoformat(), "observation_end": fim.isoformat()})
            obs = {o["date"]: float(o["value"]) for o in dados.get("observations", [])
                   if o.get("value") not in (".", "", None)}
            saida[s["id"]] = ordenar(obs)
            log.info("FRED %s (%s): %d observacoes", s["params"]["serie"], s["id"], len(obs))
        except ErroFonte as e:
            # nunca registrar a URL com a chave
            msg = str(e).replace(chave, "***")
            log.error("FRED %s falhou: %s", s["params"]["serie"], msg)
            saida[s["id"]] = ErroFonte(msg)
    return saida
