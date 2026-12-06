"""Base comum das análises do Rio Brembo (Fase 3).

Regras:
- As análises só leem séries já validadas pelo pipeline (data/series/*.json) ou insumos oficiais
  buscados aqui com o mesmo cliente HTTP dos conectores (com cache). Nunca inventam número.
- Toda saída vai para data/analise/<nome>.json com: método, nota metodológica, séries de origem,
  data de referência, gerado_em e os resultados. O site lê esses arquivos como lê as séries.
- Tudo o que é cálculo próprio é marcado "rio_brembo_original": true.
"""
from __future__ import annotations

import json
import math
from datetime import date, datetime, timedelta, timezone
from functools import lru_cache
from pathlib import Path

import numpy as np
import pandas as pd

from pipeline import armazenamento as arm

DADOS = Path("data")
VERSAO = "1.0"


# ---------------------------------------------------------------- leitura de séries
def serie(sid: str, dados: Path = DADOS) -> pd.Series:
    """Série gravada pelo pipeline como pd.Series com índice de datas (vazia se não existir)."""
    obs = arm.observacoes(arm.ler_serie(dados, sid))
    if not obs:
        return pd.Series(dtype=float, name=sid)
    s = pd.Series([v for _, v in obs], index=pd.to_datetime([d for d, _ in obs]), name=sid, dtype=float)
    return s[~s.index.duplicated(keep="last")].sort_index()


def mensal(sid: str, dados: Path = DADOS) -> pd.Series:
    """Série mensal com índice no primeiro dia do mês (PeriodIndex convertido)."""
    s = serie(sid, dados)
    if s.empty:
        return s
    s.index = s.index.to_period("M").to_timestamp()
    s = s[~s.index.duplicated(keep="last")]
    return s.asfreq("MS")  # lacunas viram NaN: contas por defasagem (shift, pct_change) ficam por data


def preencher_lacunas_isoladas(s: pd.Series, nivel: bool = True) -> tuple[pd.Series, list[str]]:
    """Preenche meses isolados sem coleta (ex.: out/2025 nos EUA, paralisação do governo) pela média dos
    vizinhos (geométrica para índices em nível), a mesma convenção do BLS para a variação de 12 meses.
    Devolve a série e a lista de meses preenchidos (para registrar no JSON)."""
    s = s.copy()
    feitos = []
    for i in range(1, len(s) - 1):
        if pd.isna(s.iloc[i]) and pd.notna(s.iloc[i - 1]) and pd.notna(s.iloc[i + 1]):
            a, b = s.iloc[i - 1], s.iloc[i + 1]
            s.iloc[i] = (a * b) ** 0.5 if nivel and a > 0 and b > 0 else (a + b) / 2
            feitos.append(s.index[i].strftime("%Y-%m"))
    return s, feitos


def indice_de_variacoes(var_pct: pd.Series, base: float = 100.0) -> pd.Series:
    """Constrói um índice em nível a partir de variações % (encadeamento)."""
    return base * (1 + var_pct / 100).cumprod()


def anualizar(fator: float, meses: int) -> float:
    return (fator ** (12 / meses) - 1) * 100


def trimestre_calendario(s: pd.Series) -> pd.Series:
    """Trimestre móvel da PNAD (data = mês final): fica só com os meses 3, 6, 9 e 12."""
    t = s[s.index.month.isin([3, 6, 9, 12])].copy()
    t.index = t.index.to_period("Q").to_timestamp()
    return t


# ---------------------------------------------------------------- calendário brasileiro
def _pascoa(ano: int) -> date:
    a, b, c = ano % 19, ano // 100, ano % 100
    d, e = b // 4, b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i, k = c // 4, c % 4
    l_ = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l_) // 451
    mes = (h + l_ - 7 * m + 114) // 31
    dia = ((h + l_ - 7 * m + 114) % 31) + 1
    return date(ano, mes, dia)


@lru_cache(maxsize=None)
def feriados(ano: int) -> frozenset[date]:
    """Feriados nacionais que fecham o mercado (calendário da Anbima/B3 para d.u.).

    Fixos: 1/1, 21/4, 1/5, 7/9, 12/10, 2/11, 15/11, 20/11 (desde 2024, Lei 14.759/2023), 25/12.
    Móveis: segunda e terça de Carnaval, Sexta-feira Santa, Corpus Christi.
    """
    p = _pascoa(ano)
    fixos = [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (12, 25)]
    if ano >= 2024:
        fixos.append((11, 20))
    moveis = [p - timedelta(days=48), p - timedelta(days=47), p - timedelta(days=2), p + timedelta(days=60)]
    return frozenset([date(ano, m, d) for m, d in fixos] + moveis)


def dia_util(d: date) -> bool:
    return d.weekday() < 5 and d not in feriados(d.year)


def dias_uteis_entre(inicio: date, fim: date) -> int:
    """Dias úteis em [inicio, fim) — convenção da B3/Anbima para DI e títulos (base 252)."""
    if fim <= inicio:
        return 0
    dias = np.arange(np.datetime64(inicio), np.datetime64(fim), dtype="datetime64[D]")
    hol = sorted({h for a in range(inicio.year, fim.year + 1) for h in feriados(a)})
    return int(np.busday_count(np.datetime64(inicio), np.datetime64(fim),
                               holidays=np.array(hol, dtype="datetime64[D]"))) if len(dias) else 0


def primeiro_dia_util(ano: int, mes: int) -> date:
    d = date(ano, mes, 1)
    while not dia_util(d):
        d += timedelta(days=1)
    return d


# ---------------------------------------------------------------- saída
def _limpo(x):
    """Converte numpy/pandas para JSON (NaN -> None, datas -> ISO, floats arredondados)."""
    if isinstance(x, dict):
        return {str(k): _limpo(v) for k, v in x.items()}
    if isinstance(x, (list, tuple)):
        return [_limpo(v) for v in x]
    if isinstance(x, (pd.Timestamp, datetime, date)):
        return x.strftime("%Y-%m-%d")
    if isinstance(x, (np.integer,)):
        return int(x)
    if isinstance(x, (float, np.floating)):
        return None if not math.isfinite(float(x)) else round(float(x), 4)
    if isinstance(x, np.bool_):
        return bool(x)
    return x


def pares(s: pd.Series, casas: int = 4) -> list:
    s = s.dropna()
    return [[d.strftime("%Y-%m-%d"), round(float(v), casas)] for d, v in s.items()]


def agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def gravar(nome: str, doc: dict, dados: Path = DADOS) -> Path:
    doc = {"esquema": VERSAO, "id": f"analise.{nome}", "rio_brembo_original": True, "gerado_em": agora(), **doc}
    caminho = dados / "analise" / f"{nome}.json"
    arm.gravar_json(caminho, _limpo(doc))
    return caminho


def ler(nome: str, dados: Path = DADOS) -> dict | None:
    return arm.ler_json(dados / "analise" / f"{nome}.json")


def carregar_json(caminho: Path):
    return json.loads(Path(caminho).read_text(encoding="utf-8"))
