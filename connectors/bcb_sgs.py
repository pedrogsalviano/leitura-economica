"""BCB — Sistema Gerenciador de Séries Temporais (SGS).

Parâmetros da série no catálogo: {"codigo": 433}

Particularidades verificadas na Fase 1:
- janela máxima de 10 anos por consulta (erro 406) -> consultas em blocos;
- o servidor às vezes devolve 304/corpo vazio -> o cliente HTTP tenta de novo;
- a meta Selic (432) vem preenchida até a próxima reunião -> datas futuras são descartadas;
- intervalo sem dados devolve 404 -> tratado como "nada novo".
"""
from __future__ import annotations

import logging
import time
from datetime import date, timedelta

from .base import ErroFonte, Http, de_br, ordenar

log = logging.getLogger("riobrembo.bcb_sgs")
URL = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados"
JANELA_DIAS = 3650  # < 10 anos
PAUSA = 0.15


def _blocos(inicio: date, fim: date):
    a = inicio
    while a <= fim:
        b = min(a + timedelta(days=JANELA_DIAS), fim)
        yield a, b
        a = b + timedelta(days=1)


def coletar_codigo(http: Http, codigo: int, inicio: date, fim: date) -> list[tuple[str, float]]:
    obs: dict[str, float] = {}
    hoje = date.today().isoformat()
    for a, b in _blocos(inicio, fim):
        corpo = http.bytes(URL.format(codigo=codigo), aceitar_status=(404,),
                           params={"formato": "json", "dataInicial": a.strftime("%d/%m/%Y"),
                                   "dataFinal": b.strftime("%d/%m/%Y")})
        time.sleep(PAUSA)
        import json
        try:
            linhas = json.loads(corpo.decode("utf-8-sig"))
        except ValueError:
            raise ErroFonte(f"SGS {codigo}: resposta nao e JSON: {corpo[:100]!r}")
        if isinstance(linhas, dict):  # {"error": ...} ou 404 "Value(s) not found"
            msg = str(linhas)
            if "not found" in msg.lower() or "não encontrad" in msg.lower():
                continue
            raise ErroFonte(f"SGS {codigo}: {msg[:200]}")
        for linha in linhas:
            if linha.get("valor") in (None, ""):
                continue
            d = de_br(linha["data"])
            if d <= hoje:
                obs[d] = float(linha["valor"])
    return ordenar(obs)


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    saida = {}
    for s in series:
        codigo = s["params"]["codigo"]
        try:
            saida[s["id"]] = coletar_codigo(http, codigo, inicio, fim)
            log.info("SGS %s (%s): %d observacoes", codigo, s["id"], len(saida[s["id"]]))
        except ErroFonte as e:
            log.error("SGS %s (%s) falhou: %s", codigo, s["id"], e)
            saida[s["id"]] = e
    return saida
