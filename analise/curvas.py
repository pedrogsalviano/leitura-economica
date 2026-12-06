"""Curvas de juros prefixada e real (IPCA+) desde 2013 e decomposição dos juros longos.

Nota metodológica: docs/metodologia/04-curvas-e-decomposicao.md

Fonte: taxas de todos os títulos do Tesouro Direto (Tesouro Transparente, CSV oficial desde 2004).
A Anbima publica a ETTJ oficial, mas o site aberto guarda só ~5 dias; por isso reconstruímos a curva
com o mesmo método (Nelson-Siegel-Svensson ajustado aos preços dos títulos, base 252) e validamos
contra a ETTJ da Anbima nos dias em que temos as duas.

Decomposição (Fisher, capitalização composta): (1 + prefixado) = (1 + implícita) x (1 + real).
"""
from __future__ import annotations

import logging
import warnings

import numpy as np
import pandas as pd
from scipy.optimize import least_squares

from . import base, insumos

log = logging.getLogger("riobrembo.analise.curvas")
CUPOM = {"Tesouro Prefixado com Juros Semestrais": 1.10 ** 0.5 - 1,      # NTN-F: 10% a.a.
         "Tesouro IPCA+ com Juros Semestrais": 1.06 ** 0.5 - 1}           # NTN-B: 6% a.a.
PRE = ["Tesouro Prefixado", "Tesouro Prefixado com Juros Semestrais"]
REAL = ["Tesouro IPCA+", "Tesouro IPCA+ com Juros Semestrais"]
VERTICES = [1, 2, 3, 5, 10]


def _hol() -> np.ndarray:
    return np.array(sorted({h for a in range(2000, 2070) for h in base.feriados(a)}), dtype="datetime64[D]")


HOL = _hol()


def _du(inicio, fins) -> np.ndarray:
    return np.busday_count(np.datetime64(inicio, "D"), np.asarray(fins, dtype="datetime64[D]"), holidays=HOL)


def _fluxos(tipo: str, venc: pd.Timestamp, data: pd.Timestamp) -> tuple[np.ndarray, np.ndarray]:
    """Datas e valores (por 1 de face) dos fluxos futuros de um título."""
    c = CUPOM.get(tipo)
    if c is None:
        return np.array([venc.to_datetime64()]), np.array([1.0])
    datas = []
    d = venc
    while d > data:
        datas.append(d)
        d = d - pd.DateOffset(months=6)
    datas = sorted(datas)
    valores = np.full(len(datas), c)
    valores[-1] += 1
    return np.array([x.to_datetime64() for x in datas]), valores


def nss(tau, b0, b1, b2, b3, l1, l2):
    tau = np.maximum(tau, 1e-6)
    x1, x2 = tau / l1, tau / l2
    f1 = (1 - np.exp(-x1)) / x1
    return b0 + b1 * f1 + b2 * (f1 - np.exp(-x1)) + b3 * ((1 - np.exp(-x2)) / x2 - np.exp(-x2))


def ajustar_dia(titulos: pd.DataFrame, data: pd.Timestamp) -> dict | None:
    """Ajusta NSS (ou NS com poucos títulos) aos preços de um dia. `titulos`: tipo, vencimento, taxa."""
    blocos = []
    for _, t in titulos.iterrows():
        datas, valores = _fluxos(t["tipo"], t["vencimento"], data)
        tau = _du(data, datas) / 252
        if tau[-1] < 0.25:      # títulos com menos de 3 meses distorcem a ponta curta
            continue
        y = t["taxa"] / 100
        preco = float(np.sum(valores * (1 + y) ** (-tau)))
        dur = float(np.sum(tau * valores * (1 + y) ** (-tau)) / preco)
        blocos.append((tau, valores, preco, dur, t["taxa"]))
    if len(blocos) < 4:
        return None
    usar_nss = len(blocos) >= 8
    longo = float(np.mean([b[4] for b in blocos[-3:]]))
    curto = blocos[0][4]

    def residuos(p):
        b0, b1, b2, b3, l1, l2 = p if usar_nss else (*p[:3], 0.0, p[3], 1.0)
        r = []
        for tau, valores, preco, dur, _ in blocos:
            s = nss(tau, b0, b1, b2, b3, l1, l2) / 100
            r.append((np.sum(valores * (1 + s) ** (-tau)) - preco) / (preco * dur))  # ~ erro em taxa
        return np.array(r) * 1e4

    if usar_nss:
        x0, lo, hi = [longo, curto - longo, 0.0, 0.0, 1.5, 6.0], [0, -30, -30, -30, 0.1, 2.0], [40, 30, 30, 30, 5.0, 20.0]
    else:
        x0, lo, hi = [longo, curto - longo, 0.0, 1.5], [0, -30, -30, 0.1], [40, 30, 30, 8.0]
    with warnings.catch_warnings():
        warnings.simplefilter("ignore")
        r = least_squares(residuos, x0, bounds=(lo, hi), method="trf", max_nfev=4000)
    p = r.x if usar_nss else np.array([*r.x[:3], 0.0, r.x[3], 1.0])
    erro_bp = float(np.sqrt(np.mean(r.fun ** 2)))  # resíduo em p.b. (aprox. via duration)
    return {"params": p, "n_titulos": len(blocos), "modelo": "NSS" if usar_nss else "NS", "erro_bp": erro_bp,
            "tau_max": float(max(b[0][-1] for b in blocos)), "tau_min": float(min(b[0][-1] for b in blocos))}


def _taxa_media(df: pd.DataFrame) -> pd.Series:
    """Média de compra e venda (mais perto do mercado secundário que a taxa de compra sozinha)."""
    return df[["taxa_compra", "taxa_venda"]].mean(axis=1, skipna=True)


def datas_a_ajustar(td: pd.DataFrame, hoje: pd.Timestamp) -> list[pd.Timestamp]:
    datas = pd.DatetimeIndex(sorted(td["data"].unique()))
    datas = datas[datas >= "2013-01-01"]
    fins_de_mes = datas.to_series().groupby(datas.to_period("M")).max()
    inicio_diario = pd.Timestamp(year=hoje.year - 1, month=1, day=1)
    return sorted(set(fins_de_mes) | set(datas[datas >= inicio_diario]))


CACHE = base.DADOS / "analise" / "_curvas_ajustes.json"
REAJUSTE_DIAS = 15  # dias recentes sempre reajustados (o Tesouro pode corrigir a base)


def curvas(hoje: pd.Timestamp | None = None, datas: list | None = None, cache: bool = True) -> pd.DataFrame:
    """Ajusta as curvas nas datas pedidas; reaproveita ajustes anteriores gravados em CACHE."""
    hoje = hoje or pd.Timestamp.today().normalize()
    td = insumos.tesouro_direto()
    td = td.assign(taxa=_taxa_media(td)).dropna(subset=["taxa"])
    td = td[td["tipo"].isin(PRE + REAL)]
    datas = datas or datas_a_ajustar(td, hoje)
    antigos = pd.DataFrame()
    if cache:
        bruto = base.arm.ler_json(CACHE, {}) or {}
        if bruto.get("linhas"):
            antigos = pd.DataFrame(bruto["linhas"])
            antigos["data"] = pd.to_datetime(antigos["data"])
            antigos = antigos.set_index("data")
            corte = hoje - pd.Timedelta(days=REAJUSTE_DIAS)
            antigos = antigos[antigos.index < corte]
            datas = [d for d in datas if d not in antigos.index]
    por_data = dict(tuple(td[td["data"].isin(datas)].groupby("data")))
    linhas = []
    for d in datas:
        dia = por_data.get(d)
        if dia is None:
            continue
        reg = {"data": d}
        for nome, tipos in (("pre", PRE), ("real", REAL)):
            fit = ajustar_dia(dia[dia["tipo"].isin(tipos)], d)
            if not fit:
                continue
            for v in VERTICES:
                # sem extrapolar: no máximo 1 ano além do título mais longo e 3 meses aquém do mais curto
                if fit["tau_min"] - 0.25 <= v <= fit["tau_max"] + 1.0:
                    reg[f"{nome}_{v}a"] = float(nss(np.array([v]), *fit["params"])[0])
            reg[f"{nome}_erro_bp"], reg[f"{nome}_n"] = fit["erro_bp"], fit["n_titulos"]
            reg[f"{nome}_params"] = [float(x) for x in fit["params"]]
        linhas.append(reg)
    novos = pd.DataFrame(linhas).set_index("data") if linhas else pd.DataFrame()
    df = pd.concat([antigos, novos]).sort_index()
    df = df[~df.index.duplicated(keep="last")]
    if cache:
        base_cols = [c for c in df.columns if c.split("_")[0] in ("pre", "real") and not c.startswith("implicita")]
        reg = df[base_cols].reset_index()
        reg["data"] = reg["data"].dt.strftime("%Y-%m-%d")
        base.arm.gravar_json(CACHE, {"aviso": "cache interno do ajuste de curvas; nao vai para o site",
                                     "linhas": base._limpo(reg.to_dict("records"))})
    for c in [c for c in df.columns if c.startswith("implicita")]:
        del df[c]
    for v in VERTICES:
        if f"pre_{v}a" in df and f"real_{v}a" in df:
            df[f"implicita_{v}a"] = ((1 + df[f"pre_{v}a"] / 100) / (1 + df[f"real_{v}a"] / 100) - 1) * 100
    # 5 anos daqui a 5 anos (forward) da inflação implícita
    if {"implicita_5a", "implicita_10a"} <= set(df.columns):
        df["implicita_5a5a"] = (((1 + df["implicita_10a"] / 100) ** 10 / (1 + df["implicita_5a"] / 100) ** 5) ** 0.2 - 1) * 100
    return df


def validar_anbima(df: pd.DataFrame) -> dict:
    """Compara com a ETTJ oficial da Anbima nos dias em comum (vértices 1, 2, 5, 10 anos)."""
    out = {}
    for curva, pref in (("pre", "pre"), ("ipca", "real"), ("implicita", "implicita")):
        for anos in (1, 2, 5, 10):
            an = base.serie(f"br.ettj.{curva}.{anos}a")
            col = f"{pref}_{anos}a"
            if an.empty or col not in df:
                continue
            comum = an.index.intersection(df.index)
            if not len(comum):
                continue
            dif = ((df.loc[comum, col] - an.loc[comum]) * 100).dropna()
            if dif.empty:
                out[f"{pref}_{anos}a"] = {"dias": 0, "obs": "vertice fora da faixa dos titulos do Tesouro Direto"}
                continue
            out[f"{pref}_{anos}a"] = {"dias": int(len(dif)), "dif_media_pb": float(dif.mean()),
                                      "dif_max_abs_pb": float(dif.abs().max())}
    return out


def calcular(hoje: pd.Timestamp | None = None) -> dict:
    hoje = hoje or pd.Timestamp.today().normalize()
    td = insumos.tesouro_direto()
    datas = set(datas_a_ajustar(td[td["tipo"].isin(PRE + REAL)], hoje))
    datas |= set(base.serie("br.ettj.pre.10a").index) & set(td["data"].unique())  # dias da Anbima (validação)
    df = curvas(hoje, sorted(datas))
    ult = df.dropna(subset=["pre_10a", "real_10a"]).iloc[-1]
    fim_ano = df[df.index < pd.Timestamp(year=ult.name.year, month=1, day=1)].dropna(subset=["pre_10a"]).iloc[-1]
    var = {k: (ult[k] - fim_ano[k]) * 100 for k in ("pre_10a", "real_10a", "implicita_10a", "implicita_5a5a")
           if k in df}
    focus_lp = None
    try:
        fa = insumos.focus_anual("IPCA")
        alvo_ano = ult.name.year + 4
        focus_lp = insumos.ultima_antes(fa, alvo_ano, ult.name + pd.Timedelta(days=1), coluna_ref="ano")
    except Exception as e:
        log.warning("Focus de longo prazo indisponivel: %r", e)
    cols = [c for c in df.columns if not c.endswith("_params")]
    return {
        "nome": "Curvas de juros e decomposição dos juros longos",
        "metodo": "Nelson-Siegel-Svensson ajustado aos preços dos títulos do Tesouro Direto (média das taxas de "
                  "compra e venda), dias úteis base 252; implícita por Fisher; 5y5y forward.",
        "nota": "docs/metodologia/04-curvas-e-decomposicao.md",
        "fonte": "Tesouro Nacional (Tesouro Direto, PrecoTaxaTesouroDireto.csv)",
        "data_referencia": ult.name,
        "ultimo": {c: ult[c] for c in cols if c in ult and pd.notna(ult[c])},
        "fim_do_ano_anterior": {"data": fim_ano.name, **{k: fim_ano[k] for k in var}},
        "variacao_no_ano_pb": var,
        "leitura": {
            "pergunta": "Por que os juros longos se moveram no ano?",
            "prefixado_10a_pb": var.get("pre_10a"), "implicita_10a_pb": var.get("implicita_10a"),
            "real_10a_pb": var.get("real_10a")},
        "premio_inflacao_aprox": {
            "descricao": "Implícita 5y5y menos a mediana Focus do IPCA para o ano t+4 (proxy grosseira do prêmio de "
                         "risco de inflação + convexidade + liquidez; não é expectativa pura).",
            "implicita_5a5a": ult.get("implicita_5a5a"), "focus_ipca_t4": focus_lp,
            "diferenca_pp": (ult.get("implicita_5a5a") - focus_lp) if focus_lp is not None and pd.notna(ult.get("implicita_5a5a")) else None},
        "serie": {c: base.pares(df[c], 3) for c in cols if c.split("_")[0] in ("pre", "real", "implicita")
                  and not c.endswith(("_n", "_bp"))},
        "qualidade_ajuste": {"erro_medio_bp_pre": float(df["pre_erro_bp"].mean()),
                             "erro_medio_bp_real": float(df["real_erro_bp"].mean()),
                             "dias_ajustados": int(len(df))},
        "validacao_anbima": validar_anbima(df),
    }
