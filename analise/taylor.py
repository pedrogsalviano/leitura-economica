"""Regra de Taylor: Brasil (prospectiva, com expectativas do Focus) e EUA (Taylor 1993 e "balanced").

Nota metodológica: docs/metodologia/06-regra-de-taylor.md

Brasil:  i = r* + pi_e + 0,5 (pi_e - meta) + 0,5 hiato        (forma de Taylor, 1993, com expectativa 12m)
         variantes de juro neutro r* e de hiato, todas calculadas com dados oficiais (nenhuma constante
         escolhida a dedo); versão com suavização: i_t = 0,85 i_{t-1} + 0,15 regra_t.
EUA:     i = r* + pi + 0,5 (pi - 2) + b * hiato, b = 0,5 (Taylor 1993) ou 1,0 ("balanced approach");
         pi = PCE núcleo 12m; hiato pela lei de Okun: 2 x (u* - u).
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS
from statsmodels.tsa.filters.hp_filter import hpfilter

from . import base, insumos

SIDRA_PIB_LONGO = "https://apisidra.ibge.gov.br/values/t/1621/n1/all/v/584/p/all/c11255/90707?formato=json"


def hp_unilateral(s: pd.Series, lamb: float, minimo: int = 40) -> pd.Series:
    """HP de um lado: para cada data, o ponto final do HP estimado só com dados até ela (sem olhar o futuro)."""
    s = s.dropna()
    out = {}
    for i in range(minimo, len(s) + 1):
        _, tendencia = hpfilter(s.iloc[:i].values, lamb=lamb)
        out[s.index[i - 1]] = tendencia[-1]
    return pd.Series(out)


def pib_longo() -> pd.Series:
    """Índice de volume do PIB dessaz. desde 1996 (SIDRA 1621), para o filtro HP ter história suficiente."""
    dados = insumos.http().json(SIDRA_PIB_LONGO, timeout=120, ttl=12 * 3600)
    linhas = [(l["D3C"], float(l["V"])) for l in dados[1:] if l.get("V") not in (None, "", "...", "-")]
    idx = pd.PeriodIndex([f"{p[:4]}Q{int(p[4:])}" for p, _ in linhas], freq="Q").to_timestamp()
    return pd.Series([v for _, v in linhas], index=idx).sort_index()


def hiatos_brasil() -> pd.DataFrame:
    """Hiato do produto (HP unilateral no log do PIB, lambda 1600) e hiato pelo desemprego (Okun estimado)."""
    pib = np.log(pib_longo()) * 100
    tend = hp_unilateral(pib, 1600)
    hiato_pib = (pib - tend).dropna()
    u = base.trimestre_calendario(base.mensal("br.desocupacao"))
    u_tend = hp_unilateral(u, 1600, minimo=16)
    gap_u = (u - u_tend).dropna()
    comum = hiato_pib.index.intersection(gap_u.index)
    sem = [d for d in comum if not ("2020-01-01" <= d.strftime("%Y-%m-%d") <= "2021-03-31")]
    okun = float(OLS(hiato_pib.loc[sem].values, gap_u.loc[sem].values).fit().params[0])
    return pd.DataFrame({"hiato_pib": hiato_pib, "hiato_desemprego": okun * gap_u}), okun


def taylor_brasil() -> dict:
    meta = base.serie("br.inflacao.meta")
    meta_ano = {d.year: v for d, v in meta.items()}
    exp12 = base.serie("br.focus.ipca.12m_suavizada").resample("MS").mean()
    # meta relevante para o horizonte de 12 meses: média ponderada da meta deste ano e do próximo
    def meta_12m(d):
        m = d.month
        a, b = meta_ano.get(d.year), meta_ano.get(d.year + 1, meta_ano.get(d.year))
        return None if a is None else ((12 - m) * a + m * b) / 12
    meta12 = pd.Series({d: meta_12m(d) for d in exp12.index}).astype(float)

    hiatos, okun = hiatos_brasil()
    hiatos_m = hiatos.resample("MS").ffill().reindex(exp12.index, method="ffill")

    # juros neutros
    fa_selic, fa_ipca = insumos.focus_anual("Selic"), insumos.focus_anual("IPCA")
    def neutro_focus(d):
        alvo = d.year + 3
        s = insumos.ultima_antes(fa_selic, alvo, d + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1), "ano")
        p = insumos.ultima_antes(fa_ipca, alvo, d + pd.offsets.MonthEnd(0) + pd.Timedelta(days=1), "ano")
        return None if s is None or p is None else ((1 + s / 100) / (1 + p / 100) - 1) * 100
    r_focus = pd.Series({d: neutro_focus(d) for d in exp12.index}).astype(float)
    selic = base.serie("br.selic.meta").resample("MS").mean().reindex(exp12.index)
    real_ex_ante = ((1 + selic / 100) / (1 + exp12 / 100) - 1) * 100
    r_hist = real_ex_ante.expanding(min_periods=24).mean()   # média do juro real ex-ante até a data
    curvas = base.ler("curvas") or {}
    r_mercado = pd.Series(dict(curvas.get("serie", {}).get("real_10a", [])), dtype=float)
    if len(r_mercado):
        r_mercado.index = pd.to_datetime(r_mercado.index)
        r_mercado = r_mercado.resample("MS").mean().reindex(exp12.index).ffill()

    neutros = {"focus_longo_prazo": r_focus, "media_historica_ex_ante": r_hist, "juro_real_10a_mercado": r_mercado}
    hiatos_v = {"hp_pib": hiatos_m["hiato_pib"], "desemprego_okun": hiatos_m["hiato_desemprego"]}
    variantes = {}
    for nr, r in neutros.items():
        if not len(r):
            continue
        for nh, h in hiatos_v.items():
            regra = r + exp12 + 0.5 * (exp12 - meta12) + 0.5 * h
            # forma nominal (Fisher composto): (1+i) = (1+r)(1+pi) aproximada pela soma; erro < 1 p.p. em 15%
            variantes[f"{nr}|{nh}"] = regra
    quadro = pd.DataFrame(variantes)
    central = quadro.median(axis=1)
    suave = 0.85 * selic.shift(1) + 0.15 * central   # ajuste parcial a partir da Selic efetivamente vigente
    ult = quadro.dropna(how="all").index[-1]
    return {
        "data_referencia": ult,
        "selic_meta": float(selic.dropna().iloc[-1]),
        "regra_mediana": float(central.loc[ult]), "regra_minima": float(quadro.loc[ult].min()),
        "regra_maxima": float(quadro.loc[ult].max()), "regra_suavizada": float(suave.loc[ult]),
        "variantes_ultimo": {k: float(v) for k, v in quadro.loc[ult].dropna().items()},
        "insumos_ultimo": {"expectativa_12m": float(exp12.dropna().iloc[-1]), "meta_12m": float(meta12.dropna().iloc[-1]),
                           "hiato_hp_pib": float(hiatos["hiato_pib"].dropna().iloc[-1]),
                           "hiato_desemprego": float(hiatos["hiato_desemprego"].dropna().iloc[-1]),
                           "coef_okun_estimado": okun,
                           "neutro_focus": float(r_focus.dropna().iloc[-1]) if r_focus.notna().any() else None,
                           "neutro_media_hist": float(r_hist.dropna().iloc[-1]),
                           "neutro_mercado_10a": float(r_mercado.dropna().iloc[-1]) if len(r_mercado.dropna()) else None,
                           "juro_real_ex_ante": float(real_ex_ante.dropna().iloc[-1])},
        "serie": {"selic_meta": base.pares(selic, 2), "regra_mediana": base.pares(central, 2),
                  "regra_minima": base.pares(quadro.min(axis=1), 2), "regra_maxima": base.pares(quadro.max(axis=1), 2),
                  "regra_suavizada": base.pares(suave, 2), "juro_real_ex_ante": base.pares(real_ex_ante, 2)},
    }


def taylor_eua() -> dict:
    pce = base.mensal("us.pce_nucleo.indice")
    pi = (pce.pct_change(12) * 100).dropna()
    u = base.mensal("us.desemprego")
    nrou = base.serie("us.desemprego_natural")
    if len(nrou):
        nrou.index = nrou.index.to_period("Q").to_timestamp()
        u_star = nrou.resample("MS").ffill().reindex(u.index, method="ffill")
        origem_u = "CBO (NROU, via FRED)"
    else:
        u_star = hp_unilateral(u, 129600, minimo=60).reindex(u.index)
        origem_u = "tendência HP unilateral do desemprego (NROU do CBO indisponível nesta execução)"
    gap = 2 * (u_star - u)
    eff = base.serie("us.fed.effr").resample("MS").mean()
    df = pd.concat({"pi": pi, "gap": gap, "effr": eff}, axis=1).dropna(subset=["pi", "gap"])
    out = {}
    for rstar in (0.5, 2.0):
        out[f"taylor1993_r{rstar}"] = rstar + df["pi"] + 0.5 * (df["pi"] - 2) + 0.5 * df["gap"]
        out[f"balanced_r{rstar}"] = rstar + df["pi"] + 0.5 * (df["pi"] - 2) + 1.0 * df["gap"]
    q = pd.DataFrame(out)
    ult = q.index[-1]
    return {"data_referencia": ult, "pce_nucleo_12m": float(df["pi"].iloc[-1]), "hiato_okun": float(df["gap"].iloc[-1]),
            "u_estrela": float(u_star.dropna().iloc[-1]), "origem_u_estrela": origem_u,
            "effr": float(eff.dropna().iloc[-1]) if eff.notna().any() else None,
            "variantes_ultimo": {k: float(v) for k, v in q.loc[ult].items()},
            "serie": {k: base.pares(v, 2) for k, v in q.items()} | {"effr": base.pares(eff, 2)}}


def calcular() -> dict:
    br = taylor_brasil()
    return {"nome": "Regra de Taylor", "data_referencia": br["data_referencia"], "nota": "docs/metodologia/06-regra-de-taylor.md",
            "metodo": "Brasil: forma prospectiva com Focus 12m; 3 juros neutros x 2 hiatos, mediana e faixa. "
                      "EUA: Taylor (1993) e balanced approach, r* de 0,5 e 2,0 (hipóteses explícitas).",
            "brasil": br, "eua": taylor_eua()}
