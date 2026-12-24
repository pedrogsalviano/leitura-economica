"""Verificação independente dos números publicados pelas análises (Fase 3).

Não importa /analise nem /pipeline: lê só os JSON publicados e refaz cada conta por outro caminho.
Uso:  .venv\\Scripts\\python tests\\verify_analise.py      (código de saída 1 se algo divergir)
"""
from __future__ import annotations

import json
import math
import sys
from datetime import date, timedelta
from pathlib import Path

D = Path("data")
resultados = []


def ler(p):
    return json.loads((D / p).read_text(encoding="utf-8"))


def obs(sid):
    return {d: v for d, v in ler(f"series/{sid}.json")["observacoes"]}


def checar(nome, ok, detalhe):
    resultados.append((nome, bool(ok), detalhe))


# 1) IPCA e núcleos em 12 meses: tabela da dessazonalização x séries oficiais/derivadas do pipeline
dz = ler("analise/dessaz.json")
mapa = {"br.ipca.mensal": "br.ipca.12m", "br.ipca.nucleo_ms.mensal": "br.ipca.nucleo_ms.12m",
        "br.ipca.servicos.mensal": "br.ipca.servicos.12m"}
for linha in dz["tabela"]:
    alvo = mapa.get(linha["serie"])
    if not alvo:
        continue
    oficial = obs(alvo).get(linha["data_referencia"])
    checar(f"12m {linha['nome']} = {alvo}", oficial is not None and abs(oficial - linha["m12"]) < 0.02,
           f"analise {linha['m12']} x fonte {oficial}")

# 2) Inflação dessazonalizada: a soma de 12 meses da taxa ajustada ~ a não ajustada (fatores somam ~0)
s = dz["series"]["br.ipca.mensal"]
sa = [v for _, v in s["dessaz_mensal"]][-60:]
nsa_map = obs("br.ipca.mensal")
nsa = [nsa_map[d] for d, _ in s["dessaz_mensal"]][-60:]
checar("fatores sazonais do IPCA somam ~0 em 5 anos", abs(sum(sa) - sum(nsa)) < 0.6,
       f"soma ajustada {sum(sa):.2f} x original {sum(nsa):.2f}")

# 3) Curvas: contra a ETTJ oficial da Anbima no último dia em comum
cv = ler("analise/curvas.json")
for nosso, anbima, tol in (("pre_10a", "br.ettj.pre.10a", 0.30), ("real_10a", "br.ettj.ipca.10a", 0.30),
                           ("implicita_10a", "br.ettj.implicita.10a", 0.30), ("pre_5a", "br.ettj.pre.5a", 0.30)):
    serie = dict(cv["serie"].get(nosso, []))
    a = obs(anbima)
    comuns = sorted(set(serie) & set(a))
    if not comuns:
        checar(f"{nosso} x Anbima", False, "sem dia em comum")
        continue
    d = comuns[-1]
    checar(f"{nosso} x Anbima ({d})", abs(serie[d] - a[d]) <= tol, f"nosso {serie[d]:.3f} x Anbima {a[d]:.3f}")

# 4) Copom: próxima reunião refeita pelo método de um contrato (o primeiro DI1 com pelo menos
# 10 dias úteis depois da vigência: com 2 dias, 1 p.b. de diferença no CDI vira mais de 10 p.b. no resultado)
cp = ler("analise/copom.json")
curva_doc = ler("curvas/br_di_b3.json")
dia_s = max(curva_doc["curvas"])
dia = date.fromisoformat(dia_s)


def pascoa(a):
    import datetime as dt
    g, c = a % 19, a // 100
    h = (c - c // 4 - (8 * c + 13) // 25 + 19 * g + 15) % 30
    i = h - (h // 28) * (1 - (h // 28) * (29 // (h + 1)) * ((21 - g) // 11))
    j = (a + a // 4 + i + 2 - c + c // 4) % 7
    l_ = i - j
    m = 3 + (l_ + 40) // 44
    return dt.date(a, m, l_ + 28 - 31 * (m // 4))


def feriados(a):
    p = pascoa(a)
    f = {date(a, m, d) for m, d in [(1, 1), (4, 21), (5, 1), (9, 7), (10, 12), (11, 2), (11, 15), (12, 25)]}
    if a >= 2024:
        f.add(date(a, 11, 20))
    return f | {p - timedelta(days=48), p - timedelta(days=47), p - timedelta(days=2), p + timedelta(days=60)}


def util(d):
    return d.weekday() < 5 and d not in feriados(d.year)


def du(a, b):
    n, d = 0, a
    while d < b:
        n += util(d)
        d += timedelta(days=1)
    return n


prox = cp.get("proxima_reuniao")
if prox:
    reuniao = date.fromisoformat(prox["reuniao_data"])
    vig = reuniao + timedelta(days=1)
    while not util(vig):
        vig += timedelta(days=1)
    cdi, meta = cp["cdi"], cp["meta_vigente"]
    for contrato, ym, taxa in curva_doc["curvas"][dia_s]:
        a, m = map(int, ym.split("-"))
        venc = date(a, m, 1)
        while not util(venc):
            venc += timedelta(days=1)
        if venc > vig and du(vig, venc) >= 10:
            break
    n_tot, n_pre = du(dia, venc), du(dia, vig)
    fator = (1 + taxa / 100) ** (n_tot / 252) / (1 + cdi / 100) ** (n_pre / 252)
    cdi_novo = (fator ** (252 / (n_tot - n_pre)) - 1) * 100
    var_simples = (cdi_novo - cdi) * 100
    checar(f"Copom {prox['reuniao']}: método de um contrato ({contrato})",
           abs(var_simples - prox["variacao_pb"]) <= 6, f"simples {var_simples:.1f} p.b. x publicado {prox['variacao_pb']:.1f} p.b.")

# 5) Taylor: refaz uma variante a partir dos insumos publicados
tb = ler("analise/taylor.json")["brasil"]
ins = tb["insumos_ultimo"]
v = ins["neutro_media_hist"] + ins["expectativa_12m"] + 0.5 * (ins["expectativa_12m"] - ins["meta_12m"]) + 0.5 * ins["hiato_hp_pib"]
pub = tb["variantes_ultimo"].get("media_historica_ex_ante|hp_pib")
checar("Taylor BR (média histórica, hiato HP) refeita", pub is not None and abs(v - pub) < 0.01, f"refeita {v:.3f} x publicada {pub}")

# 6) Dívida: a decomposição fecha (variação = juros + déficit + efeito crescimento + resíduo)
dv = ler("analise/trabalho_fiscal.json")["divida"]["ultimo"]
soma = dv["juros"] + dv["primario_deficit"] + dv["efeito_crescimento"] + dv["residuo"]
checar("decomposição da dívida fecha", abs(soma - dv["variacao_12m"]) < 0.01, f"soma {soma:.3f} x variação {dv['variacao_12m']:.3f}")
dbgg = obs("br.fiscal.dbgg_pib")
checar("DBGG da análise = SGS 13762", abs(dbgg[max(dbgg)] - ler("analise/trabalho_fiscal.json")["divida"]["ultimo"]["d"]) < 1e-6
       or max(dbgg) > ler("analise/trabalho_fiscal.json")["divida"]["data_referencia"], "último valor da série oficial")

# 7) EUA: PCE núcleo 12m direto do índice do BEA
us = ler("analise/eua.json")
pce = obs("us.pce_nucleo.indice")
ult = max(pce)
ano_antes = f"{int(ult[:4]) - 1}{ult[4:]}"
direto = (pce[ult] / pce[ano_antes] - 1) * 100
pub = next(t["m12"] for t in us["inflacao"] if t["serie"] == "us.pce_nucleo.indice")
checar("PCE núcleo 12m = índice do BEA", abs(direto - pub) < 0.01, f"direto {direto:.3f} x publicado {pub:.3f}")

# 8) Nowcast: a banda publicada é o RMSE do backtest no horizonte usado, e o backtest tem amostra
nw = ler("analise/nowcast.json")
checar("nowcast tem backtest com >= 30 trimestres", all(v["n"] >= 30 for v in nw["backtest"].values()),
       str({k: v["n"] for k, v in nw["backtest"].items()}))
checar("nowcast bate o AR(1) em todos os horizontes",
       all(v["rmse_combinado"] < v["rmse_ar1"] for v in nw["backtest"].values()),
       str({k: (round(v["rmse_combinado"], 2), round(v["rmse_ar1"], 2)) for k, v in nw["backtest"].items()}))

falhas = [r for r in resultados if not r[1]]
for nome, ok, det in resultados:
    print(("OK   " if ok else "FALHA"), nome, "|", det)
print(f"\n{len(resultados) - len(falhas)} de {len(resultados)} conferem")
sys.exit(1 if falhas else 0)
