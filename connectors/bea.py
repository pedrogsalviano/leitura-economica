"""BEA (Bureau of Economic Analysis) — contas nacionais pelos arquivos planos, sem chave.

Parâmetros no catálogo: {"codigo": "A191RL", "arquivo": "Q"}   (arquivo: "Q" trimestral, "M" mensal)

Fonte: https://apps.bea.gov/national/Release/TXT/FlatFiles.zip (~20 MB), regravado no segundo da
divulgação (verificado: Last-Modified 13:30:01 GMT num dia de divulgação às 8:30 ET).
"""
from __future__ import annotations

import io
import logging
import zipfile
from datetime import date

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.bea")
URL = "https://apps.bea.gov/national/Release/TXT/FlatFiles.zip"


def data_do_periodo(p: str) -> str:
    if "Q" in p:
        ano, tri = p.split("Q")
        return date(int(ano), (int(tri) - 1) * 3 + 1, 1).isoformat()
    ano, mes = p.split("M")
    return date(int(ano), int(mes), 1).isoformat()


def interpretar(texto: str, codigos: set[str]) -> dict[str, dict[str, float]]:
    """Linhas no formato  CODIGO,2026Q3,"24,665,201"."""
    saida: dict[str, dict[str, float]] = {c: {} for c in codigos}
    for linha in texto.splitlines():
        codigo, _, resto = linha.partition(",")
        if codigo in saida:
            periodo, _, valor = resto.partition(",")
            try:
                saida[codigo][data_do_periodo(periodo)] = float(valor.strip().strip('"').replace(",", ""))
            except ValueError:
                continue
    return saida


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    try:
        pacote = zipfile.ZipFile(io.BytesIO(http.bytes(URL, ttl=6 * 3600, timeout=300)))
        lidos = {}
        for arquivo in {s["params"]["arquivo"] for s in series}:
            codigos = {s["params"]["codigo"] for s in series if s["params"]["arquivo"] == arquivo}
            lidos[arquivo] = interpretar(pacote.read(f"nipadata{arquivo}.txt").decode("utf-8", "replace"), codigos)
    except (ErroFonte, zipfile.BadZipFile, KeyError) as e:
        log.error("BEA falhou: %s", e)
        return {s["id"]: ErroFonte(f"BEA: {e}") for s in series}
    saida = {}
    corte = inicio.replace(day=1).isoformat()
    for s in series:
        obs = {d: v for d, v in lidos[s["params"]["arquivo"]][s["params"]["codigo"]].items() if d >= corte}
        saida[s["id"]] = ordenar(obs) if obs else ErroFonte(f"BEA: codigo {s['params']['codigo']} sem dados")
        log.info("BEA %s (%s): %d observacoes", s["params"]["codigo"], s["id"], len(obs))
    return saida
