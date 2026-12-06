"""Compostos de Atividade e de Inflação (nível vs. história) e de Surpresa (vs. Focus).

Nota metodológica: docs/metodologia/02-compostos.md

Cada componente vira um "sinal" orientado (maior = atividade mais forte / inflação mais alta),
padronizado contra a própria história desde 2013 (média e desvio sem a janela da pandemia). A cada
sexta-feira o composto é a média ponderada do último escore de cada componente já DIVULGADO até
aquele dia, com peso que cai pela metade a cada `MEIA_VIDA` semanas desde a divulgação.

Pseudo-tempo real: a data de divulgação de cada período é estimada por defasagem típica (tabela
DEFASAGEM, de docs/03-horarios.md) e os valores são os da safra atual (sem histórico de revisões).
"""
from __future__ import annotations

import numpy as np
import pandas as pd

from . import base, dessaz, insumos

PANDEMIA = ("2020-03-01", "2021-06-30")
MEIA_VIDA = 6        # semanas (nível)
MEIA_VIDA_SURPRESA = 4
IDADE_MAX = 26       # semanas sem divulgação nova -> componente sai do composto
LIMITE_Z = 4.0


def _tres_contra_tres(indice: pd.Series) -> pd.Series:
    m3 = indice.rolling(3).mean()
    return ((m3 / m3.shift(3)) ** 4 - 1) * 100


def _idx_de_mm(sid: str) -> pd.Series:
    return base.indice_de_variacoes(base.mensal(sid).asfreq("MS"))


def _sa_3m(sid: str) -> pd.Series:
    sa, _ = dessaz.ajustar_taxa(base.mensal(sid))
    return dessaz.anualizadas(sa)["m3_aa"]


def _media_nucleos_3m() -> pd.Series:
    sa = pd.concat([dessaz.ajustar_taxa(base.mensal(n))[0] for n in dessaz.NUCLEOS], axis=1).dropna().mean(axis=1)
    return dessaz.anualizadas(sa)["m3_aa"]


def _difusao_sa() -> pd.Series:
    d = base.mensal("br.ipca.difusao").asfreq("MS")
    sa, _ = dessaz.ajustar_taxa(d)
    return sa.rolling(3).mean()


def _focus_12m_semanal() -> pd.Series:
    s = base.serie("br.focus.ipca.12m_suavizada")
    return s.resample("W-FRI").last().dropna()


# (id, nome, lado, função do sinal, defasagem em dias após o fim do período, frequência, observação)
def componentes() -> list[dict]:
    C = [
        ("ibcbr", "IBC-Br (3m/3m anualizado)", "atividade", lambda: _tres_contra_tres(base.mensal("br.ibcbr.dessaz")), 45, "M"),
        ("pim", "Produção industrial (3m/3m aa)", "atividade", lambda: _tres_contra_tres(_idx_de_mm("br.pim.mm_dessaz")), 35, "M"),
        ("pmc", "Varejo ampliado (3m/3m aa)", "atividade", lambda: _tres_contra_tres(_idx_de_mm("br.pmc_ampliado.mm_dessaz")), 42, "M"),
        ("pms", "Serviços (3m/3m aa)", "atividade", lambda: _tres_contra_tres(_idx_de_mm("br.pms.mm_dessaz")), 44, "M"),
        ("caged", "Empregos formais, saldo médio de 3 meses (mil)", "atividade",
         lambda: base.mensal("br.caged.saldo").rolling(3).mean() / 1000, 30, "M"),
        ("desocupacao", "Desocupação: queda em 3 meses (p.p.)", "atividade",
         lambda: -(base.mensal("br.desocupacao").diff(3)), 30, "M"),
        ("massa_real", "Massa de rendimento real (12m, %)", "atividade",
         lambda: base.mensal("br.massa.real").pct_change(12) * 100, 30, "M"),
        ("confianca", "Confiança do consumidor (Fecomércio-SP)", "atividade",
         lambda: base.mensal("br.confianca.consumidor"), 5, "M"),
        ("pib", "PIB (t/t anualizado, com ajuste)", "atividade",
         lambda: ((1 + base.serie("br.pib.tt_dessaz") / 100) ** 4 - 1) * 100, 62, "Q"),
        ("ipca", "IPCA (3m aa, dessaz.)", "inflacao", lambda: _sa_3m("br.ipca.mensal"), 10, "M"),
        ("nucleos", "Média dos núcleos (3m aa, dessaz.)", "inflacao", _media_nucleos_3m, 10, "M"),
        ("servicos", "Serviços (3m aa, dessaz.)", "inflacao", lambda: _sa_3m("br.ipca.servicos.mensal"), 10, "M"),
        ("ipca15", "IPCA-15 (3m aa, dessaz.)", "inflacao", lambda: _sa_3m("br.ipca15.mensal"), -5, "M"),
        ("difusao", "Difusão do IPCA (dessaz., média 3m)", "inflacao", _difusao_sa, 10, "M"),
        ("salario", "Rendimento nominal habitual (12m, %)", "inflacao",
         lambda: base.mensal("br.rendimento.nominal").pct_change(12) * 100, 30, "M"),
        ("expectativa", "Focus: IPCA 12 meses à frente", "inflacao", _focus_12m_semanal, 3, "W"),
    ]
    return [dict(zip(("id", "nome", "lado", "funcao", "defasagem", "freq"), c)) for c in C]


def _fim_do_periodo(idx: pd.DatetimeIndex, freq: str) -> pd.DatetimeIndex:
    if freq == "M":
        return idx + pd.offsets.MonthEnd(0)
    if freq == "Q":
        return idx + pd.offsets.QuarterEnd(0)
    return idx  # semanal: a data já é o dia da pesquisa


def padronizar(sinal: pd.Series) -> tuple[pd.Series, float, float]:
    s = sinal.dropna()
    s = s[s.index >= "2013-01-01"]
    fora = s[(s.index < PANDEMIA[0]) | (s.index > PANDEMIA[1])]
    mu, dp = float(fora.mean()), float(fora.std())
    return ((s - mu) / dp).clip(-LIMITE_Z, LIMITE_Z), mu, dp


def _semanal(eventos: dict[str, pd.DataFrame], sextas: pd.DatetimeIndex, meia_vida: float, idade_max: float,
             ) -> tuple[pd.Series, pd.DataFrame]:
    """eventos[id] = DataFrame(divulgacao, z) ordenado. Devolve composto semanal e pesos/z por componente."""
    linhas, z_por = [], {}
    for sexta in sextas:
        num = den = 0.0
        for cid, ev in eventos.items():
            disp = ev[ev["divulgacao"] <= sexta]
            if disp.empty:
                continue
            ult = disp.iloc[-1]
            idade = (sexta - ult["divulgacao"]).days / 7
            if idade > idade_max:
                continue
            w = 0.5 ** (idade / meia_vida)
            num += w * ult["z"]
            den += w
            z_por.setdefault(cid, {})[sexta] = ult["z"]
        linhas.append(num / den if den else np.nan)
    return pd.Series(linhas, index=sextas), pd.DataFrame(z_por)


def compostos_nivel(hoje: pd.Timestamp) -> dict:
    sextas = pd.date_range("2014-01-03", hoje, freq="W-FRI")
    saida, detalhes = {}, []
    for lado in ("atividade", "inflacao"):
        eventos = {}
        for c in componentes():
            if c["lado"] != lado:
                continue
            try:
                z, mu, dp = padronizar(c["funcao"]())
            except Exception as e:  # componente sem dados não derruba o composto
                detalhes.append({"id": c["id"], "nome": c["nome"], "lado": lado, "erro": repr(e)[:200]})
                continue
            div = _fim_do_periodo(z.index, c["freq"]) + pd.to_timedelta(c["defasagem"], unit="D")
            eventos[c["id"]] = pd.DataFrame({"divulgacao": div, "z": z.values, "ref": z.index}).sort_values("divulgacao")
            ult = eventos[c["id"]].iloc[-1]
            detalhes.append({"id": c["id"], "nome": c["nome"], "lado": lado, "media_hist": mu, "desvio_hist": dp,
                             "ultimo_periodo": ult["ref"], "ultimo_z": ult["z"],
                             "divulgacao_estimada": ult["divulgacao"]})
        comp, _ = _semanal(eventos, sextas, MEIA_VIDA, IDADE_MAX)
        saida[lado] = comp
    return {"atividade": saida["atividade"], "inflacao": saida["inflacao"], "componentes": detalhes}


# ---------------------------------------------------------------- surpresas vs. Focus
def _surpresas() -> dict[str, dict]:
    """Para cada divulgação: realizado - mediana Focus da última pesquisa antes da divulgação."""
    defs = [
        # id, nome, lado, sinal(+1/-1), série realizada, painel Focus, defasagem (dias após o fim do período)
        ("ipca", "IPCA do mês", "inflacao", 1, base.mensal("br.ipca.mensal"), lambda: insumos.focus_mensal("IPCA"), 10),
        ("ipca_livres", "IPCA livres", "inflacao", 1, base.mensal("br.ipca.livres.mensal"),
         lambda: insumos.focus_mensal("IPCA Livres"), 10),
        ("ipca_servicos", "IPCA serviços", "inflacao", 1, base.mensal("br.ipca.servicos.mensal"),
         lambda: insumos.focus_mensal("IPCA Serviços"), 10),
        ("ipca_adm", "IPCA administrados", "inflacao", 1, base.mensal("br.ipca.monitorados.mensal"),
         lambda: insumos.focus_mensal("IPCA Administrados"), 10),
        ("igpm", "IGP-M do mês", "inflacao", 1, base.mensal("br.igpm.mensal"), lambda: insumos.focus_mensal("IGP-M"), 0),
        ("pib", "PIB (contra o mesmo trimestre do ano anterior)", "atividade", 1, base.serie("br.pib.aa"),
         lambda: insumos.focus_trimestral("PIB Total"), 62),
        ("desocupacao", "Desocupação (trimestre móvel)", "atividade", -1, base.mensal("br.desocupacao"),
         lambda: insumos.focus_mensal("Taxa de desocupação"), 30),
    ]
    out = {}
    for cid, nome, lado, sinal, real, painel_f, defas in defs:
        painel = painel_f()
        freq = "Q" if cid == "pib" else "M"
        linhas = []
        for ref, v in real.items():
            if ref < pd.Timestamp("2013-01-01"):
                continue
            div = _fim_do_periodo(pd.DatetimeIndex([ref]), freq)[0] + pd.Timedelta(days=defas)
            f = insumos.ultima_antes(painel, ref, div)
            if f is not None:
                linhas.append((ref, div, v, f, sinal * (v - f)))
        df = pd.DataFrame(linhas, columns=["ref", "divulgacao", "realizado", "focus", "surpresa"])
        if len(df) < 12:
            continue
        fora = df[(df.ref < PANDEMIA[0]) | (df.ref > PANDEMIA[1])]
        dp = float(fora["surpresa"].std())
        df["z"] = (df["surpresa"] / dp).clip(-LIMITE_Z, LIMITE_Z)
        out[cid] = {"nome": nome, "lado": lado, "desvio_surpresas": dp, "df": df,
                    "vies_medio": float(fora["surpresa"].mean()), "n": int(len(df))}
    return out


def compostos_surpresa(hoje: pd.Timestamp) -> dict:
    sup = _surpresas()
    sextas = pd.date_range("2014-01-03", hoje, freq="W-FRI")
    res, detalhes = {}, []
    for lado in ("atividade", "inflacao"):
        eventos = {k: v["df"][["divulgacao", "z"]].sort_values("divulgacao") for k, v in sup.items() if v["lado"] == lado}
        res[lado], _ = _semanal(eventos, sextas, MEIA_VIDA_SURPRESA, 13)
    for k, v in sup.items():
        u = v["df"].iloc[-1]
        detalhes.append({"id": k, "nome": v["nome"], "lado": v["lado"], "n_divulgacoes": v["n"],
                         "desvio_das_surpresas": v["desvio_surpresas"], "vies_medio": v["vies_medio"],
                         "ultimo_periodo": u["ref"], "realizado": u["realizado"], "focus": u["focus"],
                         "surpresa": u["surpresa"], "z": u["z"]})
    return {"atividade": res["atividade"], "inflacao": res["inflacao"], "componentes": detalhes}


def rotulo(z: float | None) -> str:
    if z is None or not np.isfinite(z):
        return "sem dados"
    a = abs(z)
    if a < 0.5:
        return "perto do usual"
    if a < 1.0:
        return "um pouco acima do usual" if z > 0 else "um pouco abaixo do usual"
    return "bem acima do usual" if z > 0 else "bem abaixo do usual"


def calcular(hoje: pd.Timestamp | None = None) -> dict:
    hoje = hoje or pd.Timestamp.today().normalize()
    n = compostos_nivel(hoje)
    s = compostos_surpresa(hoje)
    ultimo = lambda x: float(x.dropna().iloc[-1]) if x.dropna().size else None
    return {
        "nome": "Como está a economia e quão surpreendente tem sido",
        "metodo": f"Escores-z vs. história desde 2013 (sem {PANDEMIA[0][:7]} a {PANDEMIA[1][:7]}); média ponderada "
                  f"semanal (sexta-feira) com meia-vida de {MEIA_VIDA} semanas desde a divulgação; surpresas = "
                  f"realizado - mediana Focus da última pesquisa antes da divulgação, divididas pelo desvio "
                  f"histórico das surpresas, meia-vida de {MEIA_VIDA_SURPRESA} semanas.",
        "nota": "docs/metodologia/02-compostos.md",
        "data_referencia": hoje,
        "nivel": {"atividade": {"ultimo": ultimo(n["atividade"]), "rotulo": rotulo(ultimo(n["atividade"])),
                                "serie": base.pares(n["atividade"], 3)},
                  "inflacao": {"ultimo": ultimo(n["inflacao"]), "rotulo": rotulo(ultimo(n["inflacao"])),
                               "serie": base.pares(n["inflacao"], 3)},
                  "componentes": n["componentes"]},
        "surpresa": {"atividade": {"ultimo": ultimo(s["atividade"]), "serie": base.pares(s["atividade"], 3)},
                     "inflacao": {"ultimo": ultimo(s["inflacao"]), "serie": base.pares(s["inflacao"], 3)},
                     "componentes": s["componentes"],
                     "limite": "O Focus não pesquisa IBC-Br, PIM, PMC, PMS nem CAGED; a surpresa de atividade usa só "
                               "PIB e desocupação."},
    }
