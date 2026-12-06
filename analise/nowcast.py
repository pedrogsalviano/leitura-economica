"""Nowcast do PIB do trimestre corrente: equações-ponte + modelo de fatores dinâmicos (frequência mista).

Nota metodológica: docs/metodologia/03-nowcast-pib.md

Alvo: variação do PIB contra o trimestre anterior, com ajuste sazonal (IBGE, SIDRA 1621 / 5932).
Indicadores mensais (todos oficiais, já coletados): IBC-Br dessaz. (BCB), PIM-PF, PMC ampliada e PMS
dessaz. (IBGE) e saldo do Novo CAGED (MTE via BCB).

Pseudo-tempo real: em cada data de nowcast só entram os meses cuja divulgação estimada (fim do mês +
defasagem típica) já ocorreu. Os valores são os da safra atual (não temos o histórico de revisões).
"""
from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS
from statsmodels.tsa.ar_model import AutoReg

from . import base, insumos

log = logging.getLogger("riobrembo.analise.nowcast")
DEFASAGEM = {"ibcbr": 45, "pim": 35, "pmc": 42, "pms": 44, "caged": 30}
DEFASAGEM_PIB = 62
FORA = ("2020-01-01", "2021-03-31")  # trimestres excluídos da estimação (pandemia)
HORIZONTES = {"inicio_do_trimestre": -45, "meio_do_trimestre": -15, "fim_do_trimestre": 15, "vespera_do_pib": 55}
# dias relativos ao FIM do trimestre-alvo em que o backtest simula um nowcast


def _mensais() -> dict[str, pd.Series]:
    """Logs dos níveis mensais (índices) e o saldo do CAGED em milhares."""
    idx = lambda sid: base.indice_de_variacoes(base.mensal(sid).asfreq("MS"))
    return {
        "ibcbr": np.log(base.mensal("br.ibcbr.dessaz").asfreq("MS")),
        "pim": np.log(idx("br.pim.mm_dessaz")),
        "pmc": np.log(idx("br.pmc_ampliado.mm_dessaz")),
        "pms": np.log(idx("br.pms.mm_dessaz")),
        "caged": base.mensal("br.caged.saldo").asfreq("MS") / 1000,
    }


def _pib() -> pd.Series:
    s = base.serie("br.pib.indice_dessaz")
    s.index = s.index.to_period("Q").to_timestamp()
    return (np.log(s).diff() * 100).dropna().rename("pib")


def _disponivel(s: pd.Series, ate: pd.Timestamp, defas: int) -> pd.Series:
    div = s.index + pd.offsets.MonthEnd(0) + pd.Timedelta(days=defas)
    return s[div <= ate].dropna()


def _completar(s: pd.Series, ate_mes: pd.Timestamp, nivel: bool) -> pd.Series:
    """Completa os meses que faltam até `ate_mes` com AR(2) na variação mensal (sem 2020)."""
    if s.index[-1] >= ate_mes:
        return s
    x = s.diff().dropna() if nivel else s.copy()
    x_est = x[(x.index < "2020-03-01") | (x.index > "2020-12-01")]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        m = AutoReg(x_est.values[-120:], lags=2, trend="c").fit()
    passos = len(pd.date_range(s.index[-1], ate_mes, freq="MS")) - 1
    hist = list(x.values[-2:])
    prev = []
    for _ in range(passos):
        p = m.params[0] + m.params[1] * hist[-1] + m.params[2] * hist[-2]
        prev.append(p)
        hist.append(p)
    novos = pd.date_range(s.index[-1] + pd.offsets.MonthBegin(1), ate_mes, freq="MS")
    if nivel:
        return pd.concat([s, pd.Series(s.iloc[-1] + np.cumsum(prev), index=novos)])
    return pd.concat([s, pd.Series(prev, index=novos)])


def _trimestral(s: pd.Series, nivel: bool) -> pd.Series:
    q = s.groupby(s.index.to_period("Q")).agg(["mean", "count"])
    q = q[q["count"] == 3]["mean"]
    q.index = q.index.to_timestamp()
    return (q.diff() * 100).dropna() if nivel else q


def nowcast(alvo: pd.Timestamp, data: pd.Timestamp, M: dict | None = None, pib: pd.Series | None = None,
            com_dfm: bool = True) -> dict:
    """Nowcast do trimestre `alvo` (1º dia do trimestre) com a informação disponível em `data`."""
    M = M or _mensais()
    pib = pib if pib is not None else _pib()
    fim_alvo = alvo + pd.offsets.QuarterEnd(0)
    ultimo_mes = alvo + pd.DateOffset(months=2)
    pib_disp = pib[(pib.index + pd.offsets.QuarterEnd(0) + pd.Timedelta(days=DEFASAGEM_PIB)) <= data]
    pib_disp = pib_disp[pib_disp.index < alvo]
    est = pib_disp[(pib_disp.index < FORA[0]) | (pib_disp.index > FORA[1])]
    est = est[est.index >= "2013-01-01"]
    prev, meses_obs = {}, {}
    for nome, s in M.items():
        disp = _disponivel(s, data, DEFASAGEM[nome])
        if len(disp) < 60:
            continue
        meses_obs[nome] = int(((disp.index >= alvo) & (disp.index <= ultimo_mes)).sum())
        nivel = nome != "caged"
        q = _trimestral(_completar(disp, ultimo_mes, nivel), nivel)
        comum = est.index.intersection(q.index)
        if alvo not in q.index or len(comum) < 16:
            continue
        X = np.column_stack([np.ones(len(comum)), q.loc[comum].values])
        r = OLS(est.loc[comum].values, X).fit()
        prev[nome] = float(r.params[0] + r.params[1] * q.loc[alvo])
    ponte = float(np.mean(list(prev.values()))) if prev else np.nan
    dfm = _dfm(alvo, data, M, pib_disp) if com_dfm else np.nan
    combinado = np.nanmean([ponte, dfm]) if np.isfinite(ponte) or np.isfinite(dfm) else np.nan
    return {"alvo": alvo, "data": data, "pontes": prev, "ponte_media": ponte, "dfm": dfm,
            "combinado": float(combinado), "meses_observados": meses_obs}


def _dfm(alvo, data, M, pib_disp) -> float:
    """Fator dinâmico de frequência mista (Bańbura e Modugno, 2014; statsmodels DynamicFactorMQ)."""
    from statsmodels.tsa.statespace.dynamic_factor_mq import DynamicFactorMQ
    ultimo_mes = alvo + pd.DateOffset(months=2)
    cols = {}
    for nome, s in M.items():
        d = _disponivel(s, data, DEFASAGEM[nome])
        cols[nome] = (d.diff() * 100) if nome != "caged" else d
    mens = pd.DataFrame(cols)
    mens = mens[(mens.index >= "2013-01-01")]
    mens = mens.reindex(pd.date_range(mens.index[0], ultimo_mes, freq="MS"))
    mens.loc["2020-03-01":"2020-12-01"] = np.nan  # pandemia como dado faltante na estimação
    tri = pib_disp[pib_disp.index >= "2013-01-01"].copy()
    tri.loc[FORA[0]:FORA[1]] = np.nan
    tri = tri.reindex(pd.date_range(tri.index[0], alvo, freq="QS"))
    tri.index = tri.index.to_period("Q")
    mens.index = mens.index.to_period("M")
    try:
        with warnings.catch_warnings():
            warnings.simplefilter("ignore")
            mod = DynamicFactorMQ(mens, endog_quarterly=tri.to_frame("pib"), factors=1, factor_orders=1,
                                  idiosyncratic_ar1=True, standardize=True)
            res = mod.fit(disp=False, maxiter=200)
            pred = res.predict(start=mens.index[0], end=pd.Period(ultimo_mes, "M"))
        return float(pred["pib"].loc[pd.Period(ultimo_mes, "M")])
    except Exception as e:
        log.warning("DFM falhou em %s/%s: %r", alvo.date(), data.date(), e)
        return np.nan


# ---------------------------------------------------------------- backtest
def _focus_tt(alvo, data, painel, pib_nivel) -> float | None:
    """Focus trimestral é variação interanual; convertemos para t/t usando o PIB dessaz. já conhecido."""
    f = insumos.ultima_antes(painel, alvo, data)
    if f is None:
        return None
    return f


def backtest(inicio: str = "2016-01-01") -> pd.DataFrame:
    M, pib = _mensais(), _pib()
    painel = insumos.focus_trimestral("PIB Total")
    aa = base.serie("br.pib.aa")
    nivel = base.serie("br.pib.indice_dessaz")
    nivel.index = nivel.index.to_period("Q").to_timestamp()
    linhas = []
    for alvo in pib.index[pib.index >= inicio]:
        if FORA[0] <= alvo.strftime("%Y-%m-%d") <= FORA[1]:
            continue
        fim = alvo + pd.offsets.QuarterEnd(0)
        for h, dias in HORIZONTES.items():
            data = fim + pd.Timedelta(days=dias)
            r = nowcast(alvo, data, M, pib)
            # AR(1) do PIB como referência ingênua
            disp = pib[(pib.index + pd.offsets.QuarterEnd(0) + pd.Timedelta(days=DEFASAGEM_PIB)) <= data]
            disp = disp[(disp.index < alvo)]
            e = disp[(disp.index < FORA[0]) | (disp.index > FORA[1])]
            ar = AutoReg(e.values, lags=1, trend="c").fit()
            passos = len(pd.date_range(disp.index[-1], alvo, freq="QS")) - 1
            y = disp.values[-1]
            for _ in range(passos):
                y = ar.params[0] + ar.params[1] * y
            # converte o nowcast t/t em interanual para comparar com o Focus (mesma base dessaz.)
            q4 = alvo - pd.DateOffset(months=12)
            conhecido = nivel[nivel.index < alvo]
            ref_ant = alvo - pd.DateOffset(months=3)
            yoy = np.nan
            if ref_ant in conhecido.index and q4 in conhecido.index:
                yoy = (conhecido[ref_ant] * np.exp(r["combinado"] / 100) / conhecido[q4] - 1) * 100
            linhas.append({"alvo": alvo, "horizonte": h, "data": data, "realizado": float(pib[alvo]),
                           "ponte": r["ponte_media"], "dfm": r["dfm"], "combinado": r["combinado"],
                           "ar1": float(y), "realizado_aa": float(aa.get(alvo, np.nan)), "nosso_aa": yoy,
                           "focus_aa": insumos.ultima_antes(painel, alvo, data)})
            log.info("backtest %s %s: comb %.2f real %.2f", alvo.date(), h, r["combinado"], pib[alvo])
    return pd.DataFrame(linhas)


def resumo_backtest(bt: pd.DataFrame) -> dict:
    out = {}
    for h, g in bt.groupby("horizonte", sort=False):
        rmse = lambda c: float(np.sqrt(np.nanmean((g[c] - g["realizado"]) ** 2)))
        aa = g.dropna(subset=["nosso_aa", "focus_aa", "realizado_aa"])
        out[h] = {"n": int(len(g)), "rmse_combinado": rmse("combinado"), "rmse_ponte": rmse("ponte"),
                  "rmse_dfm": rmse("dfm"), "rmse_ar1": rmse("ar1"),
                  "acerto_de_sinal": float((np.sign(g["combinado"]) == np.sign(g["realizado"])).mean()),
                  "interanual_n": int(len(aa)),
                  "rmse_interanual_nosso": float(np.sqrt(((aa["nosso_aa"] - aa["realizado_aa"]) ** 2).mean())) if len(aa) else None,
                  "rmse_interanual_focus": float(np.sqrt(((aa["focus_aa"] - aa["realizado_aa"]) ** 2).mean())) if len(aa) else None}
    return out


def calcular(hoje: pd.Timestamp | None = None, bt: pd.DataFrame | None = None) -> dict:
    hoje = hoje or pd.Timestamp.today().normalize()
    M, pib = _mensais(), _pib()
    alvo = hoje.to_period("Q").to_timestamp()
    # se o trimestre anterior ainda não saiu, o nowcast relevante é ele
    ant = alvo - pd.DateOffset(months=3)
    if ant not in pib.index:
        alvo = ant
    r = nowcast(alvo, hoje, M, pib)
    resumo = resumo_backtest(bt) if bt is not None and len(bt) else {}
    fim = alvo + pd.offsets.QuarterEnd(0)
    dias = (hoje - fim).days
    h = min(HORIZONTES, key=lambda k: abs(HORIZONTES[k] - dias))
    rmse = resumo.get(h, {}).get("rmse_combinado")
    painel = insumos.focus_trimestral("PIB Total")
    return {
        "nome": "Nowcast do PIB do trimestre",
        "metodo": "Média de (a) equações-ponte por indicador e (b) fator dinâmico de frequência mista; "
                  "meses faltantes completados por AR(2). Banda = ± RMSE do backtest no horizonte equivalente.",
        "nota": "docs/metodologia/03-nowcast-pib.md",
        "trimestre": f"{alvo.year}T{(alvo.month - 1) // 3 + 1}",
        "data_referencia": hoje,
        "nowcast_tt": r["combinado"],
        "nowcast_tt_anualizado": ((1 + r["combinado"] / 100) ** 4 - 1) * 100,
        "banda_pp": rmse,
        "componentes": {"pontes": r["pontes"], "ponte_media": r["ponte_media"], "dfm": r["dfm"]},
        "meses_observados_no_trimestre": r["meses_observados"],
        "focus_interanual_mesmo_trimestre": insumos.ultima_antes(painel, alvo, hoje + pd.Timedelta(days=1)),
        "backtest": resumo,
        "backtest_detalhe": [] if bt is None else bt.assign(alvo=bt["alvo"].dt.strftime("%Y-%m-%d"),
                                                            data=bt["data"].dt.strftime("%Y-%m-%d")).to_dict("records"),
    }
