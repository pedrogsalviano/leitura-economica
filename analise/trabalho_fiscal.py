"""Custo unitário do trabalho / pressão salarial e dinâmica da dívida pública.

Notas: docs/metodologia/07-custo-do-trabalho.md e docs/metodologia/08-fiscal.md
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import base, insumos


# ---------------------------------------------------------------- custo do trabalho
def _pib_trimestral() -> pd.Series:
    s = base.serie("br.pib.indice_dessaz")
    s.index = s.index.to_period("Q").to_timestamp()
    return s


def custo_do_trabalho() -> dict:
    """Trimestres-calendário da PNAD (trimestres móveis que terminam em mar, jun, set, dez).

    CUT nominal = massa de rendimento nominal / PIB real; produtividade = PIB real / ocupados.
    Tudo em variação interanual (as séries da PNAD não são dessazonalizadas).
    "Inflação implícita pelos custos do trabalho" = rendimento médio nominal (12m) menos a tendência da
    produtividade (média desde 2013, sem a pandemia): o ritmo de preços que manteria a
    participação do trabalho na renda estável. Comparável à meta de inflação.
    """
    massa = base.trimestre_calendario(base.mensal("br.massa.nominal"))
    ocup = base.trimestre_calendario(base.mensal("br.pnad.ocupados"))
    rend = base.trimestre_calendario(base.mensal("br.rendimento.nominal"))
    rend_real = base.trimestre_calendario(base.mensal("br.rendimento.real"))
    pib = _pib_trimestral()
    df = pd.concat({"massa": massa, "ocupados": ocup, "rendimento": rend, "rendimento_real": rend_real, "pib": pib},
                   axis=1).dropna()
    yoy = lambda s: (s / s.shift(4) - 1) * 100
    out = pd.DataFrame({
        "cut_nominal_12m": yoy(df["massa"] / df["pib"]),
        "produtividade_12m": yoy(df["pib"] / df["ocupados"]),
        "rendimento_nominal_12m": yoy(df["rendimento"]),
        "rendimento_real_12m": yoy(df["rendimento_real"]),
    })
    # tendência = média desde 2013 até a data, sem 2020T2-2021T4 (a pandemia mudou a composição dos ocupados
    # e criou um salto artificial de produtividade seguido de queda)
    limpa = out["produtividade_12m"].where(~((out.index >= "2020-04-01") & (out.index <= "2021-12-31")))
    out["produtividade_tendencia"] = limpa.expanding(min_periods=12).mean().ffill()
    out["inflacao_implicita_trabalho"] = out["rendimento_nominal_12m"] - out["produtividade_tendencia"]
    ult = out.dropna().iloc[-1]
    meta = base.serie("br.inflacao.meta")
    return {"data_referencia": out.dropna().index[-1], "ultimo": ult.to_dict(),
            "meta_do_ano": float(meta[meta.index.year == out.dropna().index[-1].year].iloc[-1]) if len(meta) else None,
            "serie": {c: base.pares(out[c], 2) for c in out.columns}}


# ---------------------------------------------------------------- fiscal
def dinamica_divida() -> dict:
    """Decomposição da variação em 12 meses da DBGG (% PIB) e primário que estabiliza a dívida.

    d = DBGG/PIB. Aproximação contábil: Δd_12m ≈ juros_12m + déficit primário_12m - [g/(1+g)] d_{-12} + resíduo,
    com juros e primário do setor público consolidado (NFSP, BCB) e g = crescimento do PIB nominal em 12 meses
    (SGS 4382). O resíduo junta diferença de conceito (DBGG x setor público consolidado), câmbio,
    reconhecimento de dívidas e operações compromissadas do BCB.
    """
    d = base.serie("br.fiscal.dbgg_pib")
    nominal = base.serie("br.fiscal.nominal_12m_pib")   # NFSP: positivo = déficit
    primario = base.serie("br.fiscal.primario_12m_pib")  # NFSP: positivo = déficit
    pibn = base.serie("br.pib.nominal_12m")
    df = pd.concat({"d": d, "nominal": nominal, "primario_deficit": primario, "pib_nominal": pibn}, axis=1).dropna()
    df["juros"] = df["nominal"] - df["primario_deficit"]
    df["g"] = df["pib_nominal"].pct_change(12)
    df["efeito_crescimento"] = -(df["g"] / (1 + df["g"])) * df["d"].shift(12)
    df["variacao_12m"] = df["d"] - df["d"].shift(12)
    df["residuo"] = df["variacao_12m"] - df["juros"] - df["primario_deficit"] - df["efeito_crescimento"]
    df["taxa_implicita"] = df["juros"] / df["d"].shift(12) * 100       # custo médio aparente da dívida, % a.a.
    df["primario_estabilizador"] = ((df["taxa_implicita"] / 100 - df["g"]) / (1 + df["g"])) * df["d"]  # superávit, % PIB
    ult = df.dropna().iloc[-1]
    return {"data_referencia": df.dropna().index[-1],
            "ultimo": {k: float(ult[k]) for k in ("d", "variacao_12m", "juros", "primario_deficit", "efeito_crescimento",
                                                   "residuo", "taxa_implicita", "primario_estabilizador")}
                      | {"crescimento_pib_nominal_12m": float(ult["g"] * 100), "superavit_primario_12m": float(-ult["primario_deficit"])},
            "serie": {c: base.pares(df[c], 2) for c in ("d", "variacao_12m", "juros", "primario_deficit",
                                                        "efeito_crescimento", "residuo", "primario_estabilizador")}}


def projecao_divida(anos: int = 5) -> dict:
    """Trajetória da DBGG com as medianas do Focus e comparação com a DBGG esperada pelo próprio Focus.

    d_{t+1} = d_t (1+i)/(1+g) - superávit_{t+1}; i = Selic média esperada no ano (proxy do custo da dívida);
    g = (1 + PIB real) x (1 + IPCA) - 1 (o IPCA como proxy do deflator). Primário do Focus: positivo = superávit.
    """
    d = base.serie("br.fiscal.dbgg_pib")
    ult_data = d.index[-1]
    base_ano = ult_data.year if ult_data.month == 12 else ult_data.year - 1
    d0 = float(d[d.index.year == base_ano].iloc[-1])
    quando = pd.Timestamp.today().normalize() + pd.Timedelta(days=1)
    F = {k: insumos.focus_anual(k) for k in ("Selic", "IPCA", "PIB Total", "Resultado primário",
                                              "Dívida bruta do governo geral")}
    get = lambda k, a: insumos.ultima_antes(F[k], a, quando, "ano")
    traj, dt, dt2 = [], d0, d0
    selic_ant = get("Selic", base_ano) or float(base.serie("br.selic.meta").iloc[-1])
    custo_implicito = dinamica_divida()["ultimo"]["taxa_implicita"] / 100
    for a in range(base_ano + 1, base_ano + 1 + anos):
        selic, ipca, pib, prim, focus_d = (get("Selic", a), get("IPCA", a), get("PIB Total", a),
                                           get("Resultado primário", a), get("Dívida bruta do governo geral", a))
        if None in (selic, ipca, pib, prim):
            break
        i = (selic + selic_ant) / 2 / 100
        g = (1 + pib / 100) * (1 + ipca / 100) - 1
        dt = dt * (1 + i) / (1 + g) - prim
        dt2 = dt2 * (1 + custo_implicito) / (1 + g) - prim
        estab = (i - g) / (1 + g) * dt
        traj.append({"ano": a, "dbgg_projetada": dt, "dbgg_projetada_custo_implicito": dt2, "dbgg_focus": focus_d,
                     "selic_media": i * 100, "custo_implicito": custo_implicito * 100,
                     "pib_nominal": g * 100, "superavit_focus": prim, "superavit_estabilizador": estab})
        selic_ant = selic
    return {"ano_base": base_ano, "dbgg_base": d0, "trajetoria": traj,
            "limite": "Cenário (a) usa a Selic média como custo: superestima o custo quando há muita dívida "
                      "prefixada/indexada antiga a taxas menores e subestima quando a curva está acima da Selic."}


def calcular() -> dict:
    div = dinamica_divida()
    return {"data_referencia": div["data_referencia"],
        "nome": "Custo do trabalho e dinâmica da dívida",
        "nota": "docs/metodologia/07-custo-do-trabalho.md; docs/metodologia/08-fiscal.md",
        "metodo": "CUT e produtividade com PNAD Contínua e PIB (IBGE); dívida: decomposição contábil e projeção "
                  "com medianas do Focus.",
        "custo_do_trabalho": custo_do_trabalho(),
        "divida": div,
        "projecao_divida": projecao_divida(),
        "primario_estrutural": {
            "status": "nao_calculado",
            "motivo": "O resultado estrutural oficial é publicado pela SPE/Ministério da Fazenda em planilha anual, sem "
                      "série em API. Um cálculo próprio exige separar receitas extraordinárias e não recorrentes "
                      "(concessões, dividendos, Refis), que não existem em série oficial aberta; sem isso o número "
                      "seria enganoso. Proposta: ler a planilha da SPE numa fase futura."},
    }
