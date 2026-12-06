"""Dessazonalização própria e transformações padrão (1, 3, 6 e 12 meses anualizados).

Nota metodológica: docs/metodologia/01-dessazonalizacao.md

Decisão do Pedro (Fase 3): sem o programa X-13ARIMA-SEATS; usamos STL robusto (Cleveland et al.,
1990) do statsmodels. Para validar o método, aplicamos o MESMO procedimento a uma série que o órgão
oficial publica com e sem ajuste (IBC-Br, BCB) e medimos a distância do nosso ajuste para o oficial.
"""
from __future__ import annotations

import numpy as np
import pandas as pd
from statsmodels.regression.linear_model import OLS
from statsmodels.tsa.seasonal import STL

from . import base

# STL: período 12; janela sazonal 13 meses (sazonalidade que evolui devagar); robusto a outliers
# (2020, choques de energia). As janelas de tendência seguem a regra padrão de Cleveland et al.
PARAM_STL = {"period": 12, "seasonal": 13, "robust": True}

# Séries de inflação mensal (%) que o IBGE/BCB NÃO publicam dessazonalizadas.
INFLACAO = {
    "br.ipca.mensal": "IPCA",
    "br.ipca15.mensal": "IPCA-15",
    "br.ipca.nucleo_ex0.mensal": "Núcleo EX0",
    "br.ipca.nucleo_ex2.mensal": "Núcleo EX2",
    "br.ipca.nucleo_ms.mensal": "Núcleo MS",
    "br.ipca.nucleo_ma.mensal": "Núcleo MA",
    "br.ipca.nucleo_dp.mensal": "Núcleo DP",
    "br.ipca.servicos.mensal": "Serviços",
    "br.ipca.livres.mensal": "Livres",
    "br.ipca.monitorados.mensal": "Monitorados",
    "br.ipca.comercializaveis.mensal": "Comercializáveis",
    "br.ipca.nao_comercializaveis.mensal": "Não comercializáveis",
    "br.ipca.duraveis.mensal": "Duráveis",
    "br.ipca.semiduraveis.mensal": "Semiduráveis",
    "br.ipca.nao_duraveis.mensal": "Não duráveis",
}
NUCLEOS = ["br.ipca.nucleo_ex0.mensal", "br.ipca.nucleo_ex2.mensal", "br.ipca.nucleo_ms.mensal",
           "br.ipca.nucleo_ma.mensal", "br.ipca.nucleo_dp.mensal"]


def ajustar_taxa(var_pct: pd.Series) -> tuple[pd.Series, pd.Series]:
    """Dessazonaliza uma taxa mensal (%) com STL aditivo sobre a própria taxa.

    Para inflação a sazonalidade está na variação mensal (matrículas em fevereiro, alimentos no
    início do ano), por isso o ajuste é feito na taxa e não no nível do índice. Devolve
    (taxa dessazonalizada, fator sazonal em p.p.).
    """
    x = var_pct.dropna().asfreq("MS")
    if x.isna().any() or len(x) < 36:
        raise ValueError(f"{var_pct.name}: precisa de 36 meses seguidos sem lacuna")
    r = STL(x, **PARAM_STL).fit()
    return (x - r.seasonal).rename(var_pct.name), r.seasonal


def regressores_calendario(idx: pd.DatetimeIndex) -> pd.DataFrame:
    """Efeitos de calendário por mês: desvio de dias úteis da média daquele mês e dias de Carnaval.

    Dias úteis seguem o calendário nacional (base.feriados). O desvio é em relação à média do
    mesmo mês-calendário, para não competir com o fator sazonal.
    """
    du, carnaval = [], []
    for d in idx:
        ini = d.date()
        fim = (d + pd.offsets.MonthBegin(1)).date()
        du.append(base.dias_uteis_entre(ini, fim))
        p = base._pascoa(d.year)
        carn = {p - pd.Timedelta(days=48), p - pd.Timedelta(days=47)}
        carnaval.append(sum(1 for c in carn if c.month == d.month))
    X = pd.DataFrame({"dias_uteis": du, "carnaval": carnaval}, index=idx, dtype=float)
    X["dias_uteis"] -= X.groupby(X.index.month)["dias_uteis"].transform("mean")
    X["carnaval"] -= X.groupby(X.index.month)["carnaval"].transform("mean")
    return X


def ajustar_nivel(indice: pd.Series, calendario: bool = True) -> pd.Series:
    """Dessazonaliza um índice em nível: log, efeitos de calendário por regressão, STL robusto.

    Os efeitos de dias úteis e Carnaval são estimados como no X-11: regressão do componente
    irregular do STL sobre os regressores de calendário, repetida até convergir (3 passadas).
    Sem esse passo, séries de atividade ficam com o ruído de dias úteis (validado no IBC-Br).
    """
    x = np.log(indice.dropna().asfreq("MS"))
    efeito = pd.Series(0.0, index=x.index)
    if calendario:
        X = regressores_calendario(x.index)
        for _ in range(3):
            r = STL(x - efeito, **PARAM_STL).fit()
            irregular = (x - r.trend - r.seasonal)
            mask = ~((x.index >= "2020-03-01") & (x.index <= "2020-12-01"))
            coef = OLS(irregular[mask].values, X[mask].values).fit().params
            efeito = pd.Series(X.values @ coef, index=x.index)
    r = STL(x - efeito, **PARAM_STL).fit()
    return np.exp(x - efeito - r.seasonal)


def anualizadas(var_sa: pd.Series, var_nsa: pd.Series | None = None) -> pd.DataFrame:
    """1, 3 e 6 meses anualizados (sobre a taxa dessazonalizada) e 12 meses (sobre a original)."""
    f = 1 + var_sa / 100
    out = pd.DataFrame({
        "m1_aa": (f ** 12 - 1) * 100,
        "m3_aa": (f.rolling(3).apply(np.prod, raw=True) ** 4 - 1) * 100,
        "m6_aa": (f.rolling(6).apply(np.prod, raw=True) ** 2 - 1) * 100,
    })
    base12 = var_nsa if var_nsa is not None else var_sa
    out["m12"] = ((1 + base12 / 100).rolling(12).apply(np.prod, raw=True) - 1) * 100
    return out


def sazonalidade_residual(var_sa: pd.Series) -> float:
    """p-valor do teste F de dummies mensais sobre a série ajustada (H0: sem sazonalidade)."""
    y = var_sa.dropna()
    dummies = pd.get_dummies(y.index.month, prefix="m", drop_first=True).astype(float)
    dummies.index = y.index
    X = dummies.assign(const=1.0)
    res = OLS(y.values, X.values).fit()
    R = np.eye(X.shape[1])[:-1]  # todas as dummies = 0
    return float(res.f_test(R).pvalue)


def revisao_em_tempo_real(var_pct: pd.Series, meses: int = 36) -> dict:
    """Quanto o 3m anualizado do último mês muda quando chegam dados novos (ajuste concorrente).

    Para cada um dos últimos `meses`, reestima o STL só com os dados até aquele mês (o que o site
    mostraria naquele dia) e compara com a estimativa usando a amostra completa.
    """
    x = var_pct.dropna().asfreq("MS")
    final = anualizadas(ajustar_taxa(x)[0])["m3_aa"]
    difs = []
    for fim in x.index[-meses:]:
        parcial = anualizadas(ajustar_taxa(x[:fim])[0])["m3_aa"].iloc[-1]
        difs.append(parcial - final.loc[fim])
    difs = np.array(difs)
    return {"meses_avaliados": len(difs), "revisao_media_absoluta_pp": float(np.mean(np.abs(difs))),
            "revisao_maxima_absoluta_pp": float(np.max(np.abs(difs))), "vies_medio_pp": float(np.mean(difs))}


def validar_contra_oficial() -> dict:
    """Aplica o método ao IBC-Br sem ajuste e compara com o IBC-Br dessazonalizado do BCB (X-13)."""
    nsa, sa_oficial = base.mensal("br.ibcbr"), base.mensal("br.ibcbr.dessaz")
    if nsa.empty or sa_oficial.empty:
        return {"disponivel": False}
    sa_nosso = ajustar_nivel(nsa)
    comum = sa_nosso.index.intersection(sa_oficial.index)
    nosso_mm = sa_nosso.loc[comum].pct_change() * 100
    oficial_mm = sa_oficial.loc[comum].pct_change() * 100
    nosso_3m = (sa_nosso.loc[comum].pct_change(3) * 100)
    oficial_3m = (sa_oficial.loc[comum].pct_change(3) * 100)
    sem_2020 = ~((comum >= "2020-03-01") & (comum <= "2020-12-01"))
    d = (nosso_mm - oficial_mm)[sem_2020].dropna()
    d3 = (nosso_3m - oficial_3m)[sem_2020].dropna()
    return {
        "disponivel": True, "serie_teste": "IBC-Br (SGS 24363 sem ajuste vs. SGS 24364 com ajuste do BCB)",
        "n_meses": int(len(d)),
        "correlacao_mm": float(np.corrcoef(nosso_mm[sem_2020].dropna(), oficial_mm[sem_2020].dropna())[0, 1]),
        "erro_medio_absoluto_mm_pp": float(d.abs().mean()),
        "erro_medio_absoluto_3m_pp": float(d3.abs().mean()),
        "concordancia_de_sinal_mm": float((np.sign(nosso_mm[sem_2020].dropna()) ==
                                           np.sign(oficial_mm[sem_2020].dropna())).mean()),
        "obs": "Exclui mar-dez/2020 do erro (choque da pandemia, tratado como outlier por ambos os métodos).",
    }


def calcular() -> dict:
    series, tabela = {}, []
    sa_por_id = {}
    for sid, nome in INFLACAO.items():
        nsa = base.mensal(sid)
        if len(nsa) < 36:
            continue
        sa, fator = ajustar_taxa(nsa)
        sa_por_id[sid] = sa
        an = anualizadas(sa, nsa)
        ult = an.dropna(how="all").iloc[-1]
        tabela.append({"serie": sid, "nome": nome, "data_referencia": an.index[-1],
                       "m1_aa": ult["m1_aa"], "m3_aa": ult["m3_aa"], "m6_aa": ult["m6_aa"], "m12": ult["m12"],
                       "sazonalidade_residual_p": sazonalidade_residual(sa)})
        series[sid] = {"nome": nome, "dessaz_mensal": base.pares(sa), "fator_sazonal_pp": base.pares(fator),
                       "m3_aa": base.pares(an["m3_aa"]), "m6_aa": base.pares(an["m6_aa"]), "m12": base.pares(an["m12"])}

    # média dos cinco núcleos (o BCB acompanha a média; aqui sobre as taxas já dessazonalizadas)
    if all(n in sa_por_id for n in NUCLEOS):
        media_sa = pd.concat([sa_por_id[n] for n in NUCLEOS], axis=1).dropna().mean(axis=1)
        media_nsa = pd.concat([base.mensal(n) for n in NUCLEOS], axis=1).dropna().mean(axis=1)
        an = anualizadas(media_sa, media_nsa)
        ult = an.iloc[-1]
        tabela.insert(2, {"serie": "media_nucleos", "nome": "Média dos 5 núcleos", "data_referencia": an.index[-1],
                          "m1_aa": ult["m1_aa"], "m3_aa": ult["m3_aa"], "m6_aa": ult["m6_aa"], "m12": ult["m12"],
                          "sazonalidade_residual_p": sazonalidade_residual(media_sa)})
        series["media_nucleos"] = {"nome": "Média dos 5 núcleos", "dessaz_mensal": base.pares(media_sa),
                                   "m3_aa": base.pares(an["m3_aa"]), "m6_aa": base.pares(an["m6_aa"]),
                                   "m12": base.pares(an["m12"])}
        sa_por_id["media_nucleos"] = media_sa

    # "inflação ecumênica": mediana de {5 núcleos + serviços} x {3m aa, 6m aa, 12m}
    ecum = []
    membros = NUCLEOS + ["br.ipca.servicos.mensal"]
    if all(m in sa_por_id for m in membros):
        quadro = []
        for m in membros:
            an = anualizadas(sa_por_id[m], base.mensal(m))
            quadro += [an["m3_aa"].rename(m + ":3"), an["m6_aa"].rename(m + ":6"), an["m12"].rename(m + ":12")]
        q = pd.concat(quadro, axis=1).dropna()
        ecum = q.median(axis=1)

    revisao = {}
    for sid in ("br.ipca.mensal", "br.ipca.servicos.mensal"):
        if sid in sa_por_id:
            revisao[sid] = revisao_em_tempo_real(base.mensal(sid))

    return {
        "nome": "Inflação dessazonalizada e anualizada",
        "metodo": "STL robusto (período 12, janela sazonal 13) sobre a taxa mensal; ajuste concorrente "
                  "(reestimado a cada coleta, então meses recentes podem ser revistos).",
        "nota": "docs/metodologia/01-dessazonalizacao.md",
        "origem": list(INFLACAO),
        "data_referencia": max(t["data_referencia"] for t in tabela) if tabela else None,
        "tabela": tabela,
        "inflacao_ecumenica": {"descricao": "Mediana de 18 medidas: 5 núcleos e serviços, cada um em 3m aa, 6m aa e 12m.",
                               "serie": base.pares(ecum) if len(ecum) else [],
                               "ultimo": float(ecum.iloc[-1]) if len(ecum) else None},
        "series": series,
        "validacao": {"contra_oficial": validar_contra_oficial(), "revisao_tempo_real": revisao},
    }
