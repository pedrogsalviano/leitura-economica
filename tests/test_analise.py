"""Testes das análises (Fase 3) sem rede: cada método é testado contra uma resposta conhecida."""
from datetime import date

import numpy as np
import pandas as pd
import pytest

from analise import base, compostos, copom, curvas, dessaz


# ---------------------------------------------------------------- calendário
def test_feriados_moveis_2026():
    f = base.feriados(2026)
    assert date(2026, 2, 16) in f and date(2026, 2, 17) in f      # Carnaval
    assert date(2026, 4, 3) in f                                   # Sexta-feira Santa
    assert date(2026, 6, 4) in f                                   # Corpus Christi
    assert date(2026, 11, 20) in f                                 # Consciência Negra (desde 2024)
    assert date(2023, 11, 20) not in base.feriados(2023)


def test_dias_uteis_e_primeiro_dia_util():
    assert base.dias_uteis_entre(date(2026, 12, 1), date(2027, 1, 1)) == 22  # dez/26 sem o Natal
    assert base.primeiro_dia_util(2027, 1) == date(2027, 1, 4)              # 1/1 feriado, 2-3 fim de semana


# ---------------------------------------------------------------- dessazonalização e anualização
def test_anualizadas_conta_conhecida():
    idx = pd.date_range("2020-01-01", periods=24, freq="MS")
    v = pd.Series(0.5, index=idx)
    an = dessaz.anualizadas(v, v)
    esperado = (1.005 ** 12 - 1) * 100
    for c in ("m1_aa", "m3_aa", "m6_aa", "m12"):
        assert an[c].iloc[-1] == pytest.approx(esperado, abs=1e-9)


def test_stl_remove_sazonalidade_sintetica():
    idx = pd.date_range("2013-01-01", periods=144, freq="MS")
    rng = np.random.default_rng(1)
    saz = np.tile([0.6, 0.3, 0.1, 0, -0.1, -0.2, -0.3, -0.2, 0, 0.1, 0.0, -0.3], 12)
    x = pd.Series(0.4 + saz + rng.normal(0, 0.05, 144), index=idx, name="teste")
    sa, fator = dessaz.ajustar_taxa(x)
    assert dessaz.sazonalidade_residual(sa) > 0.5           # sem sazonalidade sobrando
    assert np.corrcoef(fator.values[-24:], saz[-24:])[0, 1] > 0.95
    assert abs(sa.mean() - 0.4) < 0.02


def test_preencher_lacuna_isolada():
    s = pd.Series([100.0, np.nan, 121.0], index=pd.date_range("2025-09-01", periods=3, freq="MS"))
    cheio, feitos = base.preencher_lacunas_isoladas(s)
    assert cheio.iloc[1] == pytest.approx(110.0) and feitos == ["2025-10"]


# ---------------------------------------------------------------- compostos
def test_padronizar_ignora_pandemia_e_limita():
    idx = pd.date_range("2013-01-01", "2024-12-01", freq="MS")
    s = pd.Series(1.0, index=idx)
    s[:] = np.where(np.arange(len(s)) % 2, 1.1, 0.9)
    s["2020-04-01"] = -50                                    # choque fora da amostra de padronização
    z, mu, dp = compostos.padronizar(s)
    assert mu == pytest.approx(1.0, abs=0.01)
    assert z["2020-04-01"] == -compostos.LIMITE_Z


def test_composto_pondera_divulgacoes_recentes():
    sextas = pd.date_range("2024-01-05", periods=3, freq="W-FRI")
    ev = {"a": pd.DataFrame({"divulgacao": [sextas[0]], "z": [1.0]}),
          "b": pd.DataFrame({"divulgacao": [sextas[2]], "z": [-1.0]})}
    comp, _ = compostos._semanal(ev, sextas, meia_vida=1, idade_max=26)
    assert comp.iloc[0] == 1.0
    assert comp.iloc[2] < 0                                   # o dado novo pesa mais (a tem 2 semanas: peso 1/4)


# ---------------------------------------------------------------- Copom implícito
def _curva_sintetica(dia, cdi0, caminho):
    """Gera taxas DI1 a partir de um caminho conhecido de CDI após cada reunião."""
    curva = []
    for k in range(1, 19):
        ano, mes = dia.year + (dia.month + k - 1) // 12, (dia.month + k - 1) % 12 + 1
        v = base.primeiro_dia_util(ano, mes)
        fator, d0 = 1.0, dia
        bordas = [(copom._vigencia(r), c) for r, c in caminho]
        nivel = cdi0
        cortes = [b for b in bordas if b[0] < v]
        for (ini, c) in cortes:
            fator *= (1 + nivel / 100) ** (base.dias_uteis_entre(d0, ini) / 252)
            d0, nivel = ini, c
        fator *= (1 + nivel / 100) ** (base.dias_uteis_entre(d0, v) / 252)
        du = base.dias_uteis_entre(dia, v)
        curva.append((f"DI1X{k}", f"{ano}-{mes:02d}", (fator ** (252 / du) - 1) * 100))
    return curva


def test_copom_recupera_caminho_conhecido():
    dia = date(2026, 12, 4)
    reunioes = [date(2026, 12, 9), date(2027, 1, 27), date(2027, 3, 17), date(2027, 5, 5)]
    cdi = [13.40, 13.15, 13.15, 12.90]                       # corta 25, corta 25, mantém, corta 25
    curva = _curva_sintetica(dia, 13.65, list(zip(reunioes, cdi)))
    imp = copom.implicito(dia, curva, 13.65, 13.75, reunioes)
    variacoes = [round(x["variacao_pb"]) for x in imp[:4]]
    assert variacoes == pytest.approx([-25, -25, 0, -25], abs=2)


def test_probabilidades_binarias():
    p = copom.probabilidades(-15.0)
    assert p["corte de 25 p.b."] == pytest.approx(0.6) and p["manutenção"] == pytest.approx(0.4)


# ---------------------------------------------------------------- curvas
def test_nss_recupera_curva_de_titulos_sinteticos():
    dia = pd.Timestamp("2026-12-04")
    verdade = (13.0, 1.0, -1.0, 0.5, 1.5, 6.0)
    linhas = []
    for anos in (1, 2, 3, 4, 6, 8, 10):
        venc = pd.Timestamp(f"{2026 + anos}-01-01")
        tau = curvas._du(dia, [venc.to_datetime64()]) / 252
        linhas.append({"tipo": "Tesouro Prefixado", "vencimento": venc,
                       "taxa": float(curvas.nss(tau, *verdade)[0])})
    fit = curvas.ajustar_dia(pd.DataFrame(linhas), dia)
    for t in (2.0, 5.0, 9.0):
        assert curvas.nss(np.array([t]), *fit["params"])[0] == pytest.approx(curvas.nss(np.array([t]), *verdade)[0], abs=0.03)


def test_fisher():
    pre, real = 14.76, 7.46
    implicita = ((1 + pre / 100) / (1 + real / 100) - 1) * 100
    assert (1 + implicita / 100) * (1 + real / 100) == pytest.approx(1 + pre / 100)
