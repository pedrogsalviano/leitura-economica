"""Séries derivadas: cálculos do Rio Brembo sobre séries oficiais já coletadas e validadas.

Toda série derivada é marcada no JSON com `"derivada": true` e cita as séries de origem.
Cada função recebe listas [(data_iso, valor)] e devolve uma lista do mesmo tipo.
"""
from __future__ import annotations


def diferenca(a):
    """Variação absoluta contra a observação anterior (ex.: estoque de empregos -> saldo)."""
    return [(a[i][0], round(a[i][1] - a[i - 1][1], 6)) for i in range(1, len(a))]


def subtracao(a, b):
    """a - b nas datas comuns (ex.: 10 anos - 2 anos; nominal - real)."""
    mb = dict(b)
    return [(d, round(v - mb[d], 6)) for d, v in a if d in mb]


def _meses_consecutivos(datas: list[str]) -> bool:
    def indice(d):
        return int(d[:4]) * 12 + int(d[5:7])
    return all(indice(datas[i]) - indice(datas[i - 1]) == 1 for i in range(1, len(datas)))


def acumulado_12m(a):
    """Taxa acumulada em 12 meses a partir de variações mensais em % (janela de 12 meses seguidos)."""
    saida = []
    for i in range(11, len(a)):
        janela = a[i - 11:i + 1]
        if not _meses_consecutivos([d for d, _ in janela]):
            continue
        fator = 1.0
        for _, v in janela:
            fator *= 1 + v / 100
        saida.append((a[i][0], round((fator - 1) * 100, 4)))
    return saida


def variacao_12m(a):
    """Variação % em 12 meses de um índice em nível (mesmo mês do ano anterior)."""
    mapa = dict(a)
    saida = []
    for d, v in a:
        antes = f"{int(d[:4]) - 1}{d[4:]}"
        if antes in mapa and mapa[antes]:
            saida.append((d, round((v / mapa[antes] - 1) * 100, 4)))
    return saida


FUNCOES = {"diferenca": diferenca, "subtracao": subtracao, "acumulado_12m": acumulado_12m,
           "variacao_12m": variacao_12m}


def calcular(spec: dict, obter) -> list[tuple[str, float]]:
    """`obter(id)` devolve as observações gravadas de uma série de entrada."""
    entradas = [obter(e) for e in spec["params"]["entradas"]]
    if any(not e for e in entradas):
        return []
    return FUNCOES[spec["params"]["funcao"]](*entradas)
