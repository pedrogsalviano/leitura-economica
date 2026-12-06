"""Copom implícito na curva de DI futuro (B3) e comparação com o Focus.

Nota metodológica: docs/metodologia/05-copom-implicito.md

Hipótese de trabalho (padrão de mercado): o CDI de cada dia é a meta Selic vigente mais um spread
constante (CDI - meta, medido no dia), e a meta só muda no dia útil seguinte a cada reunião. Cada
contrato DI1 vence no 1º dia útil do mês e embute o CDI acumulado até lá:
    (1 + taxa_DI1)^(du/252) = produto dos (1 + CDI_t)^(1/252), t em [hoje, vencimento)
Resolvemos por mínimos quadrados (no log) o nível do CDI depois de cada reunião, com uma penalidade
mínima (ridge nas diferenças) para os trechos sem vencimento próprio.
"""
from __future__ import annotations

import logging
from datetime import date

import numpy as np
import pandas as pd

from . import base, insumos

log = logging.getLogger("riobrembo.analise.copom")
SGS_META_ULTIMO = "https://api.bcb.gov.br/dados/serie/bcdata.sgs.432/dados/ultimos/1?formato=json"
CONFIG = base.Path(__file__).parent / "config" / "copom_calendario.json"
HORIZONTE_MESES = 24   # contratos usados no ajuste
PUBLICAR_MESES = 12    # reuniões publicadas (além disso o prêmio de prazo domina)
RIDGE = 1e-4
PASSO = 0.25


def proxima_reuniao_oficial() -> date | None:
    """O BCB preenche a SGS 432 até o dia da próxima decisão: a última data é a próxima reunião."""
    try:
        d = insumos.http().json(SGS_META_ULTIMO, timeout=60, ttl=3600)
        return pd.to_datetime(d[-1]["data"], dayfirst=True).date()
    except Exception as e:
        log.warning("proxima reuniao (SGS 432) indisponivel: %r", e)
        return None


def calendario(hoje: date) -> list[dict]:
    """Reuniões futuras: oficiais (config ou SGS 432) e estimadas (mesma reunião do ano anterior + 364 dias)."""
    passadas = insumos.copom_reunioes()
    oficiais = {}
    cfg = base.arm.ler_json(CONFIG, {}) or {}
    for d in cfg.get("reunioes", []):
        oficiais[pd.Timestamp(d).date()] = "calendario oficial (config)"
    prox = proxima_reuniao_oficial()
    if prox and prox >= hoje:
        oficiais.setdefault(prox, "SGS 432 (BCB)")
    datas_passadas = [d.date() for d in passadas["data"]]
    futuras = dict(oficiais)
    limite = pd.Timestamp(hoje) + pd.DateOffset(months=HORIZONTE_MESES)
    for d in datas_passadas:  # projeta o calendário do(s) ano(s) anterior(es)
        for k in (1, 2):
            cand = (pd.Timestamp(d) + pd.Timedelta(days=364 * k)).date()
            if hoje <= cand <= limite.date() and not any(abs((cand - o).days) < 21 for o in futuras):
                futuras[cand] = "estimada (mesma reunião do ano anterior + 52 semanas)"
    out = []
    for d in sorted(futuras):
        if d < hoje:
            continue
        no_ano = sum(1 for x in datas_passadas if x.year == d.year and x < d) + \
                 sum(1 for x in futuras if x.year == d.year and hoje <= x < d)
        out.append({"data": d, "origem": futuras[d], "reuniao": f"R{no_ano + 1}/{d.year}"})
    return out


def _vigencia(d: date) -> date:
    """A nova meta vale a partir do dia útil seguinte à decisão."""
    x = pd.Timestamp(d) + pd.Timedelta(days=1)
    while not base.dia_util(x.date()):
        x += pd.Timedelta(days=1)
    return x.date()


def implicito(dia: date, curva: list, cdi_hoje: float, meta_hoje: float, reunioes: list[date]) -> list[dict]:
    """Meta Selic implícita após cada reunião. `curva`: [(contrato, 'AAAA-MM', taxa)]."""
    spread = cdi_hoje - meta_hoje
    vig = [_vigencia(r) for r in reunioes]
    venc = []
    for c, ym, taxa in curva:
        a, m = map(int, ym.split("-"))
        v = base.primeiro_dia_util(a, m)
        if v > dia and (pd.Timestamp(v) - pd.Timestamp(dia)).days <= HORIZONTE_MESES * 31:
            venc.append((c, v, taxa))
    vig = [v for v in vig if v < max(x[1] for x in venc)] if venc else []
    if not venc or not vig:
        return []
    K = len(vig)
    bordas = [dia] + vig
    A, b = [], []
    x0 = np.log1p(cdi_hoje / 100)
    for c, v, taxa in venc:
        du_total = base.dias_uteis_entre(dia, v)
        linha = np.zeros(K)
        du0 = base.dias_uteis_entre(dia, min(v, vig[0]))
        for k in range(K):
            ini, fim = vig[k], (vig[k + 1] if k + 1 < K else date(2100, 1, 1))
            if v > ini:
                linha[k] = base.dias_uteis_entre(ini, min(v, fim))
        A.append(linha / 252)
        b.append(du_total / 252 * np.log1p(taxa / 100) - du0 / 252 * x0)
    A, b = np.array(A), np.array(b)
    # ridge nas diferenças entre trechos consecutivos (e do primeiro para o CDI atual)
    D = np.eye(K) - np.eye(K, k=-1)
    d0 = np.zeros(K)
    d0[0] = x0
    Aa = np.vstack([A, np.sqrt(RIDGE) * D])
    ba = np.concatenate([b, np.sqrt(RIDGE) * d0])
    x, *_ = np.linalg.lstsq(Aa, ba, rcond=None)
    cdi = np.expm1(x) * 100
    meta = cdi - spread
    out, ant = [], meta_hoje
    for k in range(K):
        out.append({"reuniao_data": reunioes[k], "vigencia": vig[k], "selic_implicita": float(meta[k]),
                    "variacao_pb": float((meta[k] - ant) * 100), "acumulado_pb": float((meta[k] - meta_hoje) * 100)})
        ant = meta[k]
    return out


def probabilidades(var_pb: float, passo_pb: float = PASSO * 100) -> dict:
    """Divide a variação implícita entre os dois múltiplos de 25 p.b. vizinhos (leitura binária)."""
    baixo = np.floor(var_pb / passo_pb) * passo_pb
    alto = baixo + passo_pb
    p_alto = (var_pb - baixo) / passo_pb
    rot = lambda x: "manutenção" if abs(x) < 1e-9 else (f"alta de {x:.0f} p.b." if x > 0 else f"corte de {-x:.0f} p.b.")
    return {rot(baixo): float(1 - p_alto), rot(alto): float(p_alto)}


def _cdi_meta_em(dia: date) -> tuple[float, float]:
    cdi, meta = base.serie("br.cdi.anualizado"), base.serie("br.selic.meta")
    t = pd.Timestamp(dia)
    return float(cdi[cdi.index <= t].iloc[-1]), float(meta[meta.index <= t].iloc[-1])


def atual(hoje: date | None = None) -> dict:
    doc = base.arm.ler_json(base.DADOS / "curvas" / "br_di_b3.json", {}) or {}
    if not doc.get("curvas"):
        return {"disponivel": False}
    dia_s = max(doc["curvas"])
    dia = pd.Timestamp(dia_s).date()
    curva = doc["curvas"][dia_s]
    cdi, meta = _cdi_meta_em(dia)
    cal = calendario(dia + pd.Timedelta(days=1) if False else dia)
    cal = [c for c in cal if c["data"] > dia]
    imp = implicito(dia, curva, cdi, meta, [c["data"] for c in cal])
    focus = insumos.focus_selic_reunioes()
    ult_f = focus[focus["Data"] == focus["Data"].max()]
    linhas = []
    limite = pd.Timestamp(dia) + pd.DateOffset(months=PUBLICAR_MESES)
    for c, r in zip(cal, imp):
        if pd.Timestamp(c["data"]) > limite:
            break
        f = ult_f[ult_f["reuniao"] == c["reuniao"]]
        linhas.append({**r, "reuniao": c["reuniao"], "origem_data": c["origem"],
                       "focus_mediana": float(f["Mediana"].iloc[0]) if len(f) else None})
    prox = linhas[0] if linhas else None
    fim_ano = [l for l in linhas if l["reuniao_data"].year == dia.year]
    fim_prox = [l for l in linhas if l["reuniao_data"].year == dia.year + 1]
    return {
        "disponivel": True, "data_curva": dia, "meta_vigente": meta, "cdi": cdi, "spread_cdi_meta": cdi - meta,
        "proxima_reuniao": prox and {**prox, "probabilidades": probabilidades(prox["variacao_pb"])},
        "selic_fim_do_ano": fim_ano[-1]["selic_implicita"] if fim_ano else meta,
        "selic_fim_do_ano_seguinte": fim_prox[-1]["selic_implicita"] if fim_prox else None,
        "focus_data": ult_f["Data"].max(), "reunioes": linhas,
    }


def backtest(n: int = 10) -> dict:
    """Para as últimas `n` reuniões com arquivo da B3: implícito na véspera vs. decisão vs. Focus."""
    passadas = insumos.copom_reunioes()
    meta = base.serie("br.selic.meta")
    focus = insumos.focus_selic_reunioes()
    linhas = []
    for _, r in passadas.tail(n).iterrows():
        d = r["data"].date()
        vesp = insumos.dia_util_anterior(d)
        curva = insumos.curva_di_em(vesp)
        if not curva:
            continue
        cdi, m0 = _cdi_meta_em(vesp)
        seguintes = [x.date() for x in passadas["data"] if x.date() >= d]
        # completa com as reuniões ainda não realizadas, projetadas do calendário anterior (+52 semanas)
        for x in passadas["data"]:
            for k in (1, 2):
                cand = (x + pd.Timedelta(days=364 * k)).date()
                if cand > max(seguintes) + pd.Timedelta(days=21) and cand <= d + pd.Timedelta(days=HORIZONTE_MESES * 31):
                    seguintes.append(cand)
        seguintes = sorted(set(seguintes))
        imp = implicito(vesp, curva, cdi, m0, seguintes)
        if not imp:
            continue
        m1 = float(meta[meta.index > pd.Timestamp(_vigencia(d))].iloc[0]) if (meta.index > pd.Timestamp(_vigencia(d))).any() else None
        if m1 is None:
            continue
        ano = d.year
        rn = f"R{sum(1 for x in passadas['data'] if x.year == ano and x.date() <= d)}/{ano}"
        f = focus[(focus["reuniao"] == rn) & (focus["Data"] < pd.Timestamp(vesp) + pd.Timedelta(days=1))]
        focus_var = (float(f.iloc[-1]["Mediana"]) - m0) * 100 if len(f) else None
        real = (m1 - m0) * 100
        pr = probabilidades(imp[0]["variacao_pb"])
        mais_provavel = max(pr, key=pr.get)
        rot_real = "manutenção" if abs(real) < 1e-9 else (f"alta de {real:.0f} p.b." if real > 0 else f"corte de {-real:.0f} p.b.")
        linhas.append({"reuniao": rn, "data": d, "vespera": vesp, "implicito_pb": imp[0]["variacao_pb"],
                       "focus_pb": focus_var, "decisao_pb": real, "mais_provavel": mais_provavel,
                       "acertou_mais_provavel": mais_provavel == rot_real})
    df = pd.DataFrame(linhas)
    if df.empty:
        return {"n": 0}
    return {"n": int(len(df)),
            "erro_medio_abs_implicito_pb": float((df["implicito_pb"] - df["decisao_pb"]).abs().mean()),
            "erro_medio_abs_focus_pb": float((df["focus_pb"] - df["decisao_pb"]).abs().mean()) if df["focus_pb"].notna().any() else None,
            "acerto_cenario_mais_provavel": float(df["acertou_mais_provavel"].mean()),
            "reunioes": df.to_dict("records")}


def calcular(hoje: date | None = None, com_backtest: bool = True) -> dict:
    a = atual(hoje)
    return {
        "nome": "Copom implícito na curva de DI",
        "metodo": "Meta Selic após cada reunião extraída das taxas de ajuste dos DI1 (B3) por mínimos quadrados no "
                  "log do fator acumulado; CDI = meta + spread do dia; probabilidades entre os dois múltiplos de 25 p.b. "
                  "vizinhos. Reuniões além da próxima podem ter data estimada (ver 'origem_data').",
        "nota": "docs/metodologia/05-copom-implicito.md",
        "fonte": "B3 (BVBG.086, taxa de ajuste DI1), BCB (SGS 432, 4389, comunicados do Copom, Focus)",
        "data_referencia": a.get("data_curva"),
        **a,
        "backtest": backtest() if com_backtest else None,
    }
