"""Insumos oficiais que as análises usam e que não são séries simples do catálogo.

- Focus (BCB/Olinda): painéis por data de pesquisa x período de referência (mensal, trimestral,
  anual, Selic por reunião). Sempre baseCalculo = 0 (mediana divulgada no relatório).
- Tesouro Direto (Tesouro Transparente): CSV com taxas de todos os títulos desde 2004.
- Copom (BCB): comunicados com data e número de cada reunião; próxima reunião pela série SGS 432,
  que o BCB preenche até a véspera da próxima decisão.
- B3: curva de DI em pregões passados (só os necessários para o backtest do Copom).

Tudo passa pelo cliente HTTP dos conectores (novas tentativas, timeout, cache em disco).
"""
from __future__ import annotations

import csv
import io
import logging
from datetime import date, timedelta
from functools import lru_cache
from urllib.parse import quote

import pandas as pd

from connectors import b3
from connectors.base import ErroFonte, Http, NaoPublicado, de_br, numero_br

log = logging.getLogger("riobrembo.analise.insumos")
FOCUS = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
TESOURO = ("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
           "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv")
COPOM = "https://www.bcb.gov.br/api/servico/sitebcb/copom/comunicados?quantidade=400"

_HTTP: Http | None = None


def http() -> Http:
    global _HTTP
    if _HTTP is None:
        _HTTP = Http()
    return _HTTP


def _focus(recurso: str, filtro: str, campos: str, ttl: float = 12 * 3600) -> pd.DataFrame:
    url = f"{FOCUS}{recurso}?$filter={quote(filtro)}&$select={campos}&$format=json"
    dados = http().json(url, timeout=300, ttl=ttl)
    if "value" not in dados:
        raise ErroFonte(f"Focus {recurso}: resposta sem 'value'")
    df = pd.DataFrame(dados["value"])
    if not df.empty:
        df["Data"] = pd.to_datetime(df["Data"])
    return df


@lru_cache(maxsize=None)
def focus_mensal(indicador: str, desde: str = "2012-06-01") -> pd.DataFrame:
    """Colunas: Data (pesquisa), ref (1º dia do mês de referência), Mediana."""
    df = _focus("ExpectativaMercadoMensais",
                f"Indicador eq '{indicador}' and baseCalculo eq 0 and Data ge '{desde}'",
                "Data,DataReferencia,Mediana")
    df["ref"] = pd.to_datetime(df["DataReferencia"], format="%m/%Y")
    return df[["Data", "ref", "Mediana"]].sort_values(["ref", "Data"]).reset_index(drop=True)


@lru_cache(maxsize=None)
def focus_trimestral(indicador: str, desde: str = "2012-06-01") -> pd.DataFrame:
    """Colunas: Data, ref (1º dia do trimestre), Mediana. DataReferencia vem como 'T/AAAA'."""
    df = _focus("ExpectativasMercadoTrimestrais",
                f"Indicador eq '{indicador}' and baseCalculo eq 0 and Data ge '{desde}'",
                "Data,DataReferencia,Mediana")
    tri = df["DataReferencia"].str.split("/", expand=True)
    df["ref"] = pd.to_datetime(tri[1] + "-" + ((tri[0].astype(int) - 1) * 3 + 1).astype(str) + "-01")
    return df[["Data", "ref", "Mediana"]].sort_values(["ref", "Data"]).reset_index(drop=True)


@lru_cache(maxsize=None)
def focus_anual(indicador: str, desde: str = "2012-06-01") -> pd.DataFrame:
    """Colunas: Data, ano (int), Mediana."""
    df = _focus("ExpectativasMercadoAnuais",
                f"Indicador eq '{indicador}' and baseCalculo eq 0 and Data ge '{desde}'",
                "Data,DataReferencia,Mediana")
    df["ano"] = df["DataReferencia"].astype(int)
    return df[["Data", "ano", "Mediana"]].sort_values(["ano", "Data"]).reset_index(drop=True)


@lru_cache(maxsize=None)
def focus_selic_reunioes(desde: str = "2020-01-01") -> pd.DataFrame:
    """Colunas: Data, reuniao ('R8/2026'), ano, n, Mediana (Selic esperada após a reunião)."""
    df = _focus("ExpectativasMercadoSelic", f"baseCalculo eq 0 and Data ge '{desde}'", "Data,Reuniao,Mediana")
    rn = df["Reuniao"].str.extract(r"R(\d)/(\d{4})")
    df["n"], df["ano"] = rn[0].astype(int), rn[1].astype(int)
    return df.rename(columns={"Reuniao": "reuniao"}).sort_values(["Data", "ano", "n"]).reset_index(drop=True)


def ultima_antes(painel: pd.DataFrame, ref, quando, coluna_ref: str = "ref") -> float | None:
    """Mediana da última pesquisa ANTES de `quando` para o período `ref` (o consenso vigente)."""
    linhas = painel[(painel[coluna_ref] == ref) & (painel["Data"] < pd.Timestamp(quando))]
    return None if linhas.empty else float(linhas.iloc[-1]["Mediana"])


# ---------------------------------------------------------------- Tesouro Direto
@lru_cache(maxsize=1)
def tesouro_direto() -> pd.DataFrame:
    """Todas as taxas do Tesouro Direto. Colunas: tipo, vencimento, data, taxa_compra, taxa_venda, pu_compra."""
    texto = http().texto(TESOURO, codificacao="latin-1", ttl=6 * 3600, timeout=300)
    leitor = csv.reader(io.StringIO(texto), delimiter=";")
    cab = next(leitor)
    i_tc, i_tv, i_pu = cab.index("Taxa Compra Manha"), cab.index("Taxa Venda Manha"), cab.index("PU Compra Manha")
    linhas = []
    for l in leitor:
        if len(l) <= i_pu:
            continue
        try:
            linhas.append((l[0], de_br(l[1]), de_br(l[2]),
                           numero_br(l[i_tc]) if l[i_tc].strip() else None,
                           numero_br(l[i_tv]) if l[i_tv].strip() else None,
                           numero_br(l[i_pu]) if l[i_pu].strip() else None))
        except (ValueError, IndexError):
            continue
    df = pd.DataFrame(linhas, columns=["tipo", "vencimento", "data", "taxa_compra", "taxa_venda", "pu_compra"])
    df["vencimento"] = pd.to_datetime(df["vencimento"])
    df["data"] = pd.to_datetime(df["data"])
    return df


# ---------------------------------------------------------------- Copom
@lru_cache(maxsize=1)
def copom_reunioes() -> pd.DataFrame:
    """Reuniões já realizadas: numero, data (dia da decisão), titulo."""
    dados = http().json(COPOM, timeout=120, ttl=12 * 3600)
    df = pd.DataFrame(dados["conteudo"]).rename(columns={"nro_reuniao": "numero", "dataReferencia": "data"})
    df["data"] = pd.to_datetime(df["data"])
    return df.sort_values("data").reset_index(drop=True)


def curva_di_em(dia: date) -> list[tuple[str, str, float]] | None:
    """Curva de DI (taxas de ajuste) de um pregão passado, direto do arquivo oficial da B3."""
    try:
        data_ref, curva = b3.curva_di(http(), dia)
        return curva
    except (NaoPublicado, ErroFonte) as e:
        log.info("curva DI %s indisponivel: %s", dia, e)
        return None


def dia_util_anterior(d: date) -> date:
    from .base import dia_util
    d -= timedelta(days=1)
    while not dia_util(d):
        d -= timedelta(days=1)
    return d
