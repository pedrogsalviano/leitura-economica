"""Anbima — Estrutura a Termo das Taxas de Juros (ETTJ): curva zero prefixada, real e implícita.

Parâmetros no catálogo: {"curva": "pre" | "ipca" | "implicita", "vertice": 2520}  (dias úteis)

Limite verificado: o site aberto só guarda os últimos ~5 dias úteis. Não há carga histórica desde
2013 por esta fonte; a série cresce um dia por coleta. Dia sem arquivo (feriado, ainda não
publicado, ou fora da janela) devolve corpo vazio e é ignorado.
"""
from __future__ import annotations

import logging
from datetime import date, timedelta

from .base import ErroFonte, Http, de_br, dias_uteis, numero_br, ordenar

log = logging.getLogger("riobrembo.anbima")
URL = "https://www.anbima.com.br/informacoes/est-termo/CZ-down.asp"
JANELA_DIAS = 9  # dias corridos para trás que vale a pena pedir
COLUNA = {"ipca": 0, "pre": 1, "implicita": 2}  # posição na tupla devolvida por interpretar()


def interpretar(texto: str) -> tuple[str, dict[int, tuple[float | None, float | None, float | None]]]:
    """Devolve (data_iso, {vertice: (ipca, pre, implicita)}) do bloco 'ETTJ Inflação Implícita'."""
    linhas = [l.strip() for l in texto.splitlines()]
    if not linhas or ";" not in linhas[0]:
        raise ErroFonte("ETTJ: arquivo sem cabecalho")
    data_ref = de_br(linhas[0].split(";")[0])
    try:
        i = next(n for n, l in enumerate(linhas) if l.startswith("Vertices;ETTJ IPCA;ETTJ PREF"))
    except StopIteration:
        raise ErroFonte("ETTJ: bloco de vertices nao encontrado")
    curva = {}
    for l in linhas[i + 1:]:
        partes = l.split(";")
        if len(partes) < 4 or not partes[0].replace(".", "").isdigit():
            break
        curva[int(partes[0].replace(".", ""))] = tuple(
            numero_br(x) if x.strip() else None for x in partes[1:4])
    if not curva:
        raise ErroFonte("ETTJ: nenhum vertice lido")
    return data_ref, curva


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    obs: dict[str, dict[str, float]] = {s["id"]: {} for s in series}
    primeiro = max(inicio, fim - timedelta(days=JANELA_DIAS))
    lidos, erro = 0, None
    for dia in dias_uteis(primeiro, fim):
        try:
            corpo = http.bytes(URL, metodo="POST", aceitar_vazio=True, ttl=3600, dados={
                "Idioma": "PT", "Dt_Ref": dia.strftime("%d/%m/%Y"), "saida": "csv"})
            if not corpo.strip():
                log.info("ETTJ %s: sem arquivo (feriado, nao publicado ou fora da janela)", dia)
                continue
            data_ref, curva = interpretar(corpo.decode("latin-1"))
            if data_ref != dia.isoformat():
                log.warning("ETTJ: pedi %s e veio %s; ignorado", dia, data_ref)
                continue
            lidos += 1
            for s in series:
                ponto = curva.get(s["params"]["vertice"])
                valor = ponto[COLUNA[s["params"]["curva"]]] if ponto else None
                if valor is not None:
                    obs[s["id"]][data_ref] = valor
        except ErroFonte as e:
            erro = e
            log.error("ETTJ %s falhou: %s", dia, e)
    if lidos == 0 and erro is not None:
        return {s["id"]: erro for s in series}
    log.info("ETTJ: %d dia(s) lido(s)", lidos)
    return {sid: ordenar(o) for sid, o in obs.items()}
