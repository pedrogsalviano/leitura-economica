"""BCB — Expectativas de mercado (Focus), serviço Olinda.

Parâmetros no catálogo:
  {"recurso": "ExpectativasMercadoAnuais", "indicador": "IPCA", "ano_offset": 0}
      -> mediana para o ano corrente (0) ou seguinte (1) na data de cada pesquisa
  {"recurso": "ExpectativasMercadoInflacao12Meses", "indicador": "IPCA", "suavizada": "S"}

Usa sempre baseCalculo = 0 (respostas dos últimos 30 dias), que é a mediana divulgada no relatório.
A data da observação é a data da pesquisa (campo Data).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from datetime import date
from urllib.parse import quote

from .base import ErroFonte, Http, ordenar

log = logging.getLogger("riobrembo.bcb_focus")
BASE = "https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"


def _consultar(http: Http, recurso: str, indicador: str, inicio: date, campos: str) -> list[dict]:
    filtro = f"Indicador eq '{indicador}' and baseCalculo eq 0 and Data ge '{inicio.isoformat()}'"
    # o Olinda não aceita "+" no lugar de espaço: a URL é montada à mão, com %20
    url = f"{BASE}{recurso}?$filter={quote(filtro)}&$select={campos}&$format=json"
    dados = http.json(url, timeout=180)
    if "value" not in dados:
        raise ErroFonte(f"Focus {recurso}/{indicador}: resposta sem 'value'")
    return dados["value"]


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    saida: dict = {}
    grupos = defaultdict(list)
    for s in series:
        grupos[(s["params"]["recurso"], s["params"]["indicador"])].append(s)
    for (recurso, indicador), membros in grupos.items():
        try:
            anual = recurso == "ExpectativasMercadoAnuais"
            campos = "Data,DataReferencia,Mediana" if anual else "Data,Suavizada,Mediana"
            linhas = _consultar(http, recurso, indicador, inicio, campos)
            for s in membros:
                obs = {}
                for l in linhas:
                    if l.get("Mediana") is None:
                        continue
                    if anual:
                        if int(l["DataReferencia"]) != int(l["Data"][:4]) + s["params"]["ano_offset"]:
                            continue
                    elif l.get("Suavizada") != s["params"].get("suavizada", "S"):
                        continue
                    obs[l["Data"][:10]] = float(l["Mediana"])
                saida[s["id"]] = ordenar(obs)
                log.info("Focus %s/%s (%s): %d observacoes", recurso, indicador, s["id"], len(obs))
        except ErroFonte as e:
            log.error("Focus %s/%s falhou: %s", recurso, indicador, e)
            for s in membros:
                saida[s["id"]] = e
    return saida
