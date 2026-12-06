"""Roda as análises do Rio Brembo depois da coleta.

    python -m analise.executar                 # diário: tudo, usando os backtests já gravados
    python -m analise.executar --backtest      # também refaz os backtests (domingo, no workflow)
    python -m analise.executar --apenas copom curvas

Saídas em data/analise/*.json e data/analise/_status.json. Falhas entram em data/_alertas.json (o
workflow abre issue). Uma análise que falha mantém o JSON anterior (gravação atômica).
"""
from __future__ import annotations

import argparse
import logging
import sys
import time
import traceback

import pandas as pd

from pipeline import armazenamento as arm

from . import base, compostos, copom, curvas, dessaz, eua, nowcast, taylor, trabalho_fiscal

log = logging.getLogger("riobrembo.analise")


def _nowcast(backtest: bool) -> dict:
    caminho = base.DADOS / "analise" / "_nowcast_backtest.json"
    if backtest or not caminho.exists():
        bt = nowcast.backtest()
        arm.gravar_json(caminho, base._limpo({"gerado_em": base.agora(), "linhas": bt.assign(
            alvo=bt["alvo"].dt.strftime("%Y-%m-%d"), data=bt["data"].dt.strftime("%Y-%m-%d")).to_dict("records")}))
    linhas = (arm.ler_json(caminho, {}) or {}).get("linhas", [])
    bt = pd.DataFrame(linhas)
    if len(bt):
        bt["alvo"], bt["data"] = pd.to_datetime(bt["alvo"]), pd.to_datetime(bt["data"])
    return nowcast.calcular(bt=bt)


def _copom(backtest: bool) -> dict:
    antigo = base.ler("copom") or {}
    r = copom.calcular(com_backtest=backtest or not antigo.get("backtest"))
    if r.get("backtest") is None:
        r["backtest"] = antigo.get("backtest")
    return r


ANALISES = [  # ordem importa: taylor lê curvas
    ("dessaz", lambda bt: dessaz.calcular()),
    ("compostos", lambda bt: compostos.calcular()),
    ("nowcast", _nowcast),
    ("curvas", lambda bt: curvas.calcular()),
    ("copom", _copom),
    ("taylor", lambda bt: taylor.calcular()),
    ("trabalho_fiscal", lambda bt: trabalho_fiscal.calcular()),
    ("eua", lambda bt: eua.calcular()),
]


def executar(apenas: list[str] | None = None, backtest: bool = False) -> dict:
    status, alertas = {}, []
    for nome, f in ANALISES:
        if apenas and nome not in apenas:
            continue
        t = time.time()
        try:
            doc = f(backtest)
            base.gravar(nome, doc)
            status[nome] = {"situacao": "ok", "segundos": round(time.time() - t, 1),
                            "data_referencia": str(doc.get("data_referencia", ""))[:10] or None}
            log.info("analise %s ok (%.1f s)", nome, time.time() - t)
        except Exception as e:
            log.error("analise %s FALHOU: %s", nome, traceback.format_exc())
            status[nome] = {"situacao": "erro", "detalhe": repr(e)[:300]}
            alertas.append({"serie": f"analise.{nome}", "tipo": "erro_analise", "mensagem": repr(e)[:300]})
    arm.gravar_json(base.DADOS / "analise" / "_status.json", {"gerado_em": base.agora(), "analises": status})
    if alertas:  # junta aos alertas da coleta para o workflow abrir/comentar a issue
        caminho = base.DADOS / "_alertas.json"
        doc = arm.ler_json(caminho, {"alertas": []}) or {"alertas": []}
        doc["alertas"] = [a for a in doc.get("alertas", []) if a.get("tipo") != "erro_analise"] + alertas
        arm.gravar_json(caminho, doc)
    return status


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Analises do Rio Brembo")
    p.add_argument("--backtest", action="store_true")
    p.add_argument("--apenas", nargs="*")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s", datefmt="%H:%M:%S")
    st = executar(a.apenas, a.backtest)
    return 1 if any(v["situacao"] == "erro" for v in st.values()) and \
        sum(v["situacao"] == "erro" for v in st.values()) > len(st) / 2 else 0


if __name__ == "__main__":
    sys.exit(main())
