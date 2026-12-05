"""BCB — PTAX (serviço Olinda): dólar de fechamento, compra e venda.

Parâmetros no catálogo: {"campo": "cotacaoVenda"} ou {"campo": "cotacaoCompra"}
"""
from __future__ import annotations

import logging
from datetime import date

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.bcb_ptax")
URL = ("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
       "CotacaoDolarPeriodo(dataInicial=@a,dataFinalCotacao=@b)")


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    try:
        dados = http.json(URL, timeout=120, params={
            "@a": f"'{inicio.strftime('%m-%d-%Y')}'", "@b": f"'{fim.strftime('%m-%d-%Y')}'",
            "$format": "json"})
        linhas = dados["value"]
    except (ErroFonte, KeyError) as e:
        log.error("PTAX falhou: %s", e)
        return {s["id"]: ErroFonte(str(e)) for s in series}
    saida = {}
    for s in series:
        campo = s["params"]["campo"]
        saida[s["id"]] = ordenar({l["dataHoraCotacao"][:10]: float(l[campo]) for l in linhas})
        log.info("PTAX %s: %d observacoes", s["id"], len(saida[s["id"]]))
    return saida
