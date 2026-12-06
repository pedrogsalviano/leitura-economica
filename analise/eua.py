"""EUA (versão resumida): tabelas 1/3/6/12 meses, decomposição do Treasury de 10 anos e compostos.

Nota: docs/metodologia/09-eua.md. Os índices de preços do BLS e do BEA já vêm dessazonalizados.
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import base, compostos


PREENCHIDOS: dict[str, list[str]] = {}


def _us(sid: str, nivel: bool = True) -> pd.Series:
    s, feitos = base.preencher_lacunas_isoladas(base.mensal(sid), nivel)
    if feitos:
        PREENCHIDOS[sid] = feitos
    return s


def _ritmos(indice: pd.Series) -> dict:
    i = indice.asfreq("MS") if len(indice) else indice
    r = lambda k: ((i / i.shift(k)) ** (12 / k) - 1) * 100
    return {"m1_aa": r(1), "m3_aa": r(3), "m6_aa": r(6), "m12": (i / i.shift(12) - 1) * 100}


def tabela_inflacao() -> list[dict]:
    out = []
    for sid, nome, fonte in [("us.cpi.indice", "CPI", "BLS"), ("us.cpi_nucleo.indice", "CPI núcleo", "BLS"),
                             ("us.pce.indice", "PCE", "BEA"), ("us.pce_nucleo.indice", "PCE núcleo", "BEA")]:
        s = _us(sid)
        if s.dropna().empty:
            continue
        r = _ritmos(s)
        out.append({"serie": sid, "nome": nome, "fonte": fonte, "data_referencia": s.index[-1],
                    **{k: float(v.iloc[-1]) for k, v in r.items()},
                    "serie_m3_aa": base.pares(r["m3_aa"], 2), "serie_m12": base.pares(r["m12"], 2)})
    return out


def trabalho() -> dict:
    pay = base.mensal("us.payroll.variacao").dropna()
    u = _us("us.desemprego", nivel=False).dropna()
    ahe = _us("us.ganho_hora")
    r = _ritmos(ahe) if len(ahe) else {}
    return {"data_referencia": pay.index[-1] if len(pay) else None,
            "payroll_mes": float(pay.iloc[-1]), "payroll_media_3m": float(pay.tail(3).mean()),
            "payroll_media_12m": float(pay.tail(12).mean()),
            "desemprego": float(u.iloc[-1]), "desemprego_12m_atras": float(u.iloc[-13]) if len(u) > 13 else None,
            "ganho_hora_3m_aa": float(r["m3_aa"].iloc[-1]) if r else None,
            "ganho_hora_12m": float(r["m12"].iloc[-1]) if r else None}


def decomposicao_10a() -> dict:
    nom, real = base.serie("us.treasury.10a"), base.serie("us.treasury.real_10a")
    imp = (nom - real).dropna()
    ult = imp.index[-1]
    fim_ano = imp[imp.index < pd.Timestamp(year=ult.year, month=1, day=1)].index[-1]
    pb = lambda s: float((s.loc[ult] - s.loc[fim_ano]) * 100)
    return {"data_referencia": ult, "base_fim_do_ano": fim_ano, "nominal_10a": float(nom.loc[ult]),
            "real_10a": float(real.loc[ult]), "implicita_10a": float(imp.loc[ult]),
            "variacao_no_ano_pb": {"nominal": pb(nom), "implicita": pb(imp), "real": pb(real)},
            "obs": "Implícita = nominal - real (curvas par do Tesouro dos EUA), aproximação usual; inclui prêmios.",
            "serie": {"nominal": base.pares(nom[nom.index >= f"{ult.year - 1}-01-01"], 3),
                      "real": base.pares(real[real.index >= f"{ult.year - 1}-01-01"], 3),
                      "implicita": base.pares(imp[imp.index >= f"{ult.year - 1}-01-01"], 3)}}


def compostos_eua(hoje: pd.Timestamp) -> dict:
    """Mesmo método dos compostos do Brasil, com os indicadores dos EUA que o Rio Brembo coleta."""
    comps = [
        ("payroll", "Payroll, média de 3 meses (mil)", "atividade", lambda: base.mensal("us.payroll.variacao").rolling(3).mean(), 7, "M"),
        ("desemprego", "Desemprego: queda em 3 meses (p.p.)", "atividade", lambda: -_us("us.desemprego", nivel=False).diff(3), 7, "M"),
        ("pib", "PIB real (t/t anualizado)", "atividade", lambda: base.serie("us.pib.tt_anualizado"), 30, "Q"),
        ("pce_nucleo", "PCE núcleo (3m aa)", "inflacao", lambda: _ritmos(_us("us.pce_nucleo.indice"))["m3_aa"], 30, "M"),
        ("cpi_nucleo", "CPI núcleo (3m aa)", "inflacao", lambda: _ritmos(_us("us.cpi_nucleo.indice"))["m3_aa"], 13, "M"),
        ("salario", "Ganho por hora (3m aa)", "inflacao", lambda: _ritmos(_us("us.ganho_hora"))["m3_aa"], 7, "M"),
        ("cpi_mediana", "CPI mediana (Cleveland Fed)", "inflacao", lambda: base.mensal("us.cpi_mediana").rolling(3).mean(), 14, "M"),
        ("expectativa", "Expectativa de inflação 10 anos (Cleveland Fed)", "inflacao", lambda: base.mensal("us.expectativa_inflacao_10a"), 14, "M"),
    ]
    sextas = pd.date_range("2014-01-03", hoje, freq="W-FRI")
    res, det = {}, []
    for lado in ("atividade", "inflacao"):
        eventos = {}
        for cid, nome, l, f, defas, freq in comps:
            if l != lado:
                continue
            try:
                sinal = f()
                if sinal.dropna().empty:
                    raise ValueError("sem dados")
                z, mu, dp = compostos.padronizar(sinal)
            except Exception as e:
                det.append({"id": cid, "nome": nome, "lado": l, "erro": repr(e)[:120]})
                continue
            div = compostos._fim_do_periodo(z.index, freq) + pd.to_timedelta(defas, unit="D")
            eventos[cid] = pd.DataFrame({"divulgacao": div, "z": z.values}).sort_values("divulgacao")
            det.append({"id": cid, "nome": nome, "lado": l, "ultimo_periodo": z.index[-1], "ultimo_z": float(z.iloc[-1])})
        res[lado], _ = compostos._semanal(eventos, sextas, compostos.MEIA_VIDA, compostos.IDADE_MAX)
    u = lambda s: float(s.dropna().iloc[-1]) if s.dropna().size else None
    return {"atividade": {"ultimo": u(res["atividade"]), "rotulo": compostos.rotulo(u(res["atividade"])),
                          "serie": base.pares(res["atividade"], 3)},
            "inflacao": {"ultimo": u(res["inflacao"]), "rotulo": compostos.rotulo(u(res["inflacao"])),
                         "serie": base.pares(res["inflacao"], 3)},
            "componentes": det}


def calcular(hoje: pd.Timestamp | None = None) -> dict:
    hoje = hoje or pd.Timestamp.today().normalize()
    gdpnow = base.serie("us.gdpnow")
    return {"nome": "Estados Unidos (resumo)", "data_referencia": hoje, "nota": "docs/metodologia/09-eua.md",
            "metodo": "Ritmos anualizados sobre índices dessazonalizados do BLS/BEA; decomposição nominal = implícita + "
                      "real (curvas par do Tesouro); compostos pelo mesmo método do Brasil.",
            "inflacao": tabela_inflacao(), "trabalho": trabalho(), "juros_10a": decomposicao_10a(),
            "gdpnow": {"ultimo": float(gdpnow.iloc[-1]), "data": gdpnow.index[-1]} if len(gdpnow) else None,
            "compostos": compostos_eua(hoje),
            "meses_preenchidos": dict(PREENCHIDOS) or None,
            "obs_preenchimento": "Meses sem coleta oficial (paralisação do governo dos EUA) preenchidos pela média "
                                 "geométrica dos vizinhos, como o BLS faz para a variação de 12 meses."}
