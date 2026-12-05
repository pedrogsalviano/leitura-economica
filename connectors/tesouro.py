"""Tesouro Nacional — Tesouro Direto: preços e taxas de todos os títulos (CSV único, desde 2004).

Parâmetros no catálogo:
  {"tipo": "Tesouro IPCA+ com Juros Semestrais", "vencimento": "15/05/2035", "campo": "Taxa Compra Manha"}

O arquivo tem ~15 MB e é regravado todo dia por volta das 07:20 de Brasília com a data-base do dia
útil anterior. Como a coleta roda às 06:30, este conector chega com um dia a mais de atraso que
Anbima/B3; serve de conferência e de histórico longo (decisão D1/D3).
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date

from .base import ErroFonte, Http, de_br, numero_br, ordenar

log = logging.getLogger("riobrembo.tesouro")
URL = ("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
       "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv")


def interpretar(texto: str, series: list[dict], inicio: date) -> dict:
    leitor = csv.reader(io.StringIO(texto), delimiter=";")
    cab = next(leitor)
    if cab[:3] != ["Tipo Titulo", "Data Vencimento", "Data Base"]:
        raise ErroFonte(f"Tesouro Direto: cabecalho inesperado {cab}")
    alvo = {(s["params"]["tipo"], s["params"]["vencimento"]): (s["id"], cab.index(s["params"]["campo"]))
            for s in series}
    obs: dict[str, dict[str, float]] = {s["id"]: {} for s in series}
    corte = inicio.isoformat()
    for linha in leitor:
        chave = (linha[0], linha[1]) if len(linha) > 3 else None
        if chave in alvo:
            sid, col = alvo[chave]
            d = de_br(linha[2])
            if d >= corte and linha[col].strip():
                obs[sid][d] = numero_br(linha[col])
    return {sid: ordenar(o) for sid, o in obs.items()}


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    try:
        texto = http.texto(URL, codificacao="latin-1", ttl=6 * 3600, timeout=300)
        saida = interpretar(texto, series, inicio)
    except ErroFonte as e:
        log.error("Tesouro Direto falhou: %s", e)
        return {s["id"]: e for s in series}
    for s in series:
        if not saida[s["id"]] and (fim - inicio).days > 30:
            saida[s["id"]] = ErroFonte(f"titulo nao encontrado no arquivo: {s['params']}")
        else:
            log.info("Tesouro Direto %s: %d observacoes", s["id"], len(saida[s["id"]]))
    return saida
