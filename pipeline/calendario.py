"""Calendário de divulgações a partir das fontes oficiais (IBGE e BEA) e de regras fixas (Focus).

Cada série do catálogo pode ter `calendario`:
  ("ibge", "<nome do produto no calendário do IBGE>")  — casamento exato do trecho antes de "#"
  ("bea", "<nome da divulgação no release_dates.json>")
  ("regra", "focus")                                     — toda segunda-feira, 08:25 de Brasília
Falha ao ler um calendário não derruba a coleta: a próxima divulgação fica nula.
"""
from __future__ import annotations

import logging
from datetime import datetime, timedelta, timezone

from connectors.base import ErroFonte, Http

log = logging.getLogger("riobrembo.calendario")
BRT = timezone(timedelta(hours=-3))
URL_IBGE = "https://servicodados.ibge.gov.br/api/v3/calendario/"
URL_BEA = "https://apps.bea.gov/API/signup/release_dates.json"
URL_FED = "https://www.federalreserve.gov/json/calendar.json"


def _ibge(http: Http, agora: datetime) -> dict[str, list[str]]:
    dados = http.json(URL_IBGE, params={"qtd": 500, "de": agora.astimezone(BRT).strftime("%m-%d-%Y")}, timeout=60)
    eventos: dict[str, list[str]] = {}
    for item in dados.get("items", []):
        nome = (item.get("nome_produto") or item.get("titulo") or "").split("#")[0].strip()
        try:
            # a API devolve a hora em UTC (12:00:00 = 09:00 de Brasília, horário das divulgações do IBGE)
            quando = datetime.strptime(item["data_divulgacao"], "%d/%m/%Y %H:%M:%S").replace(
                tzinfo=timezone.utc).astimezone(BRT)
        except (KeyError, ValueError):
            continue
        if nome and quando >= agora:
            eventos.setdefault(nome.casefold(), []).append(quando.isoformat())
    return {k: sorted(v) for k, v in eventos.items()}


def _bea(http: Http, agora: datetime) -> dict[str, list[str]]:
    dados = http.json(URL_BEA, timeout=60)
    eventos = {}
    for nome, corpo in dados.items():
        datas = []
        for texto in corpo.get("release_dates", []) if isinstance(corpo, dict) else []:
            try:
                quando = datetime.fromisoformat(texto)
            except ValueError:
                continue
            if quando >= agora:
                datas.append(quando.astimezone(BRT).isoformat())
        eventos[nome.casefold()] = sorted(datas)
    return eventos


def _fed(http: Http, agora: datetime) -> dict[str, list[str]]:
    """Reuniões do FOMC (decisão às 14:00 de Nova York no dia indicado) do calendário oficial do Fed."""
    from zoneinfo import ZoneInfo
    ny = ZoneInfo("America/New_York")
    dados = http.json(URL_FED, timeout=60)
    datas = []
    for e in dados.get("events", []):
        if e.get("type") != "FOMC" or e.get("title") != "FOMC Meeting":
            continue
        try:
            ano, mes = (int(x) for x in e["month"].split("-"))
            dia = int(str(e["days"]).replace(",", "-").split("-")[-1].strip())  # "8-9" -> dia da decisão
            quando = datetime(ano, mes, dia, 14, 0, tzinfo=ny)
        except (KeyError, ValueError):
            continue
        if quando >= agora:
            datas.append(quando.astimezone(BRT).isoformat())
    return {"fomc meeting": sorted(datas)}


def _proxima_focus(agora: datetime) -> str:
    local = agora.astimezone(BRT)
    alvo = local.replace(hour=8, minute=25, second=0, microsecond=0) + timedelta(days=(7 - local.weekday()) % 7)
    if alvo <= local:
        alvo += timedelta(days=7)
    return alvo.isoformat()


def carregar(http: Http, agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    cal = {"ibge": {}, "bea": {}, "fed": {}, "regra": {"focus": [_proxima_focus(agora)]}}
    for nome, funcao in (("ibge", _ibge), ("bea", _bea), ("fed", _fed)):
        try:
            cal[nome] = funcao(http, agora)
        except (ErroFonte, KeyError, TypeError, AttributeError, ImportError, LookupError) as e:
            log.warning("calendario %s indisponivel: %s", nome, e)
    return cal


def proxima(cal: dict, referencia) -> str | None:
    if not referencia:
        return None
    origem, nome = referencia
    datas = cal.get(origem, {}).get(nome.casefold() if origem != "regra" else nome, [])
    return datas[0] if datas else None


def agenda(cal: dict, series: list[dict], limite: int = 60) -> list[dict]:
    """Lista cronológica dos próximos eventos ligados a séries do catálogo."""
    eventos: dict[tuple, dict] = {}
    for s in series:
        if not s.get("calendario"):
            continue
        origem, nome = s["calendario"]
        chave_cal = nome if origem == "regra" else nome.casefold()
        for quando in cal.get(origem, {}).get(chave_cal, [])[:6]:
            e = eventos.setdefault((quando, origem, nome), {"quando": quando, "origem": origem, "evento": nome, "series": []})
            e["series"].append(s["id"])
    return sorted(eventos.values(), key=lambda e: e["quando"])[:limite]
