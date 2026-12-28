"""Orquestração da coleta diária.

    python -m pipeline.executar                 # coleta incremental (padrão do cron)
    python -m pipeline.executar --completo      # carga histórica desde 2013 (e conferência de revisões)
    python -m pipeline.executar --apenas bcb_sgs ibge_sidra
    python -m pipeline.executar --serie br.ipca.mensal
    python -m pipeline.executar --dados outra/pasta

Saídas em /data: series/<id>.json, secoes/<secao>.json, latest.json, curvas/br_di_b3.json,
calendario.json, status.json e _alertas.json (lido pelo workflow para abrir issues).
Código de saída: 0 = coleta concluída (mesmo com alertas); 1 = mais da metade das séries falhou.
"""
from __future__ import annotations

import argparse
import logging
import sys
from collections import defaultdict
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from connectors import CONECTORES, b3
from connectors.base import INICIO_HISTORICO, ErroFonte, Http, NaoPublicado, SemChave, dias_uteis

from . import armazenamento as arm
from . import calendario, catalogo, transformacoes, validacao
from .monitor import em_pausa_anual

log = logging.getLogger("riobrembo.pipeline")
MARGEM_REVISAO = {"diaria": 15, "semanal": 35, "mensal": 400, "trimestral": 800, "anual": 1500}  # dias recarregados
DIAS_CURVA_DI = 260


def _agora() -> str:
    return datetime.now(timezone.utc).replace(microsecond=0).isoformat()


def _inicio_do_grupo(specs: list[dict], dados: Path, completo: bool) -> date:
    if completo:
        return INICIO_HISTORICO
    inicios = []
    for s in specs:
        obs = arm.observacoes(arm.ler_serie(dados, s["id"]))
        if not obs:
            return INICIO_HISTORICO
        inicios.append(date.fromisoformat(obs[-1][0]) - timedelta(days=MARGEM_REVISAO[s["frequencia"]]))
    return max(min(inicios), INICIO_HISTORICO)


def _processar(spec: dict, resultado, dados: Path, cal: dict, hoje: date, agora: str,
               status: dict, alertas: list) -> None:
    """Mescla, valida e grava uma série; registra o que aconteceu em `status` e `alertas`."""
    sid = spec["id"]
    doc_antigo = arm.ler_serie(dados, sid)
    antigas = arm.observacoes(doc_antigo)
    registro = {"conector": spec["conector"], "situacao": None, "detalhe": None, "avisos": [],
                "data_referencia": antigas[-1][0] if antigas else None}
    status[sid] = registro

    if isinstance(resultado, SemChave):
        registro.update(situacao="sem_chave", detalhe=str(resultado))
        return
    if isinstance(resultado, NaoPublicado):
        registro.update(situacao="nao_publicado", detalhe=str(resultado))
        return
    if isinstance(resultado, Exception):
        registro.update(situacao="erro_fonte", detalhe=str(resultado)[:300])
        alertas.append({"serie": sid, "tipo": "erro_fonte", "mensagem": str(resultado)[:300]})
        return
    if not resultado and not antigas:
        registro.update(situacao="sem_dados", detalhe="a fonte nao devolveu observacoes")
        if not spec.get("historico"):  # séries que só crescem para frente podem começar vazias
            alertas.append({"serie": sid, "tipo": "sem_dados", "mensagem": "primeira carga veio vazia"})
        return

    novas = arm.mesclar(antigas, resultado)
    erros, avisos = validacao.validar(spec, novas, antigas, hoje)
    registro["avisos"] = avisos
    if erros:
        registro.update(situacao="rejeitada", detalhe="; ".join(erros)[:500])
        alertas.append({"serie": sid, "tipo": "validacao", "mensagem": "; ".join(erros)[:500]})
        log.error("%s REJEITADA (mantido o ultimo JSON valido): %s", sid, "; ".join(erros))
        return

    if novas == antigas:
        situacao = "sem_novidade"
    elif antigas and novas[-1][0] == antigas[-1][0]:
        situacao = "revisada"
    else:
        situacao = "atualizada"
    atualizado_em = agora if situacao != "sem_novidade" or not doc_antigo else doc_antigo.get("atualizado_em", agora)
    doc = arm.montar_serie(spec, novas, coletado_em=agora, atualizado_em=atualizado_em,
                           proxima_divulgacao=calendario.proxima(cal, spec.get("calendario")))
    arm.gravar_serie(dados, doc)
    registro.update(situacao=situacao, data_referencia=novas[-1][0], ultimo_valor=novas[-1][1],
                    n_observacoes=len(novas))


def _conferir_atraso(dados: Path, hoje: date, status: dict, alertas: list) -> None:
    catalogo_por_id = {s["id"]: s for s in catalogo.SERIES}
    for spec in catalogo.SERIES:
        reg = status.get(spec["id"])
        if not reg or not reg.get("data_referencia") or reg["situacao"] in ("sem_chave",):
            continue
        idade = (hoje - date.fromisoformat(reg["data_referencia"])).days
        reg["idade_dias"] = idade
        sub = status.get(spec.get("substituta") or "", {}).get("data_referencia")
        if sub and (hoje - date.fromisoformat(sub)).days <= spec["max_atraso_dias"]:
            continue  # a fonte parou de publicar este vértice e a substituta está em dia
        pausa = spec.get("pausa_anual")
        if pausa and em_pausa_anual(pausa, reg["data_referencia"], hoje,
                                    {**catalogo_por_id.get(pausa["referencia"], {}), **status.get(pausa["referencia"], {})}):
            continue  # pausa conhecida de fim de ano, com a série de referência em dia
        if idade > spec["max_atraso_dias"]:
            reg["desatualizada"] = True
            alertas.append({"serie": spec["id"], "tipo": "desatualizada",
                            "mensagem": f"ultimo dado e de {reg['data_referencia']} ({idade} dias; limite {spec['max_atraso_dias']})"})


def _curva_di(http: Http, dados: Path, hoje: date, agora: str, status: dict, alertas: list) -> None:
    caminho = dados / "curvas" / "br_di_b3.json"
    doc = arm.ler_json(caminho, {}) or {}
    curvas = doc.get("curvas", {})
    novo = None
    for dia in reversed(dias_uteis(hoje - timedelta(days=6), hoje)):
        if dia.isoformat() in curvas:
            break
        try:
            data_ref, curva = b3.curva_di(http, dia)
            curvas[data_ref] = [list(c) for c in curva]
            novo = data_ref
            break
        except NaoPublicado as e:
            log.info("%s", e)
        except ErroFonte as e:
            alertas.append({"serie": "curva.br_di_b3", "tipo": "erro_fonte", "mensagem": str(e)[:300]})
            status["curva.br_di_b3"] = {"conector": "b3", "situacao": "erro_fonte", "detalhe": str(e)[:300]}
            return
    datas = sorted(curvas)[-DIAS_CURVA_DI:]
    if novo:
        arm.gravar_json(caminho, {
            "esquema": arm.VERSAO_ESQUEMA, "id": "curva.br_di_b3", "nome": "DI futuro - taxa de ajuste por vencimento",
            "fonte": "B3 (boletim diario, BVBG.086)", "codigo": "PR{aammdd}.zip / DI1* / AdjstdQtTax",
            "url": "https://www.b3.com.br/pesquisapregao/download?filelist=PR{aammdd}.zip", "unidade": "% a.a.",
            "licenca": "B3: politica de market data a confirmar antes de publicar (decisao D1)",
            "colunas": ["contrato", "vencimento (AAAA-MM)", "taxa_ajuste"], "data_referencia": datas[-1],
            "coletado_em": agora, "curvas": {d: curvas[d] for d in datas}})
    status["curva.br_di_b3"] = {"conector": "b3", "situacao": "atualizada" if novo else "sem_novidade",
                                "data_referencia": datas[-1] if datas else None,
                                "n_contratos": len(curvas[datas[-1]]) if datas else 0}


def _publicar_agregados(dados: Path, cal: dict, agora: str, status: dict, alertas: list) -> None:
    por_secao = defaultdict(list)
    for spec in catalogo.SERIES:
        doc = arm.ler_serie(dados, spec["id"])
        if doc:
            por_secao[spec["secao"]].append(doc)
    for secao, docs in por_secao.items():
        arm.gravar_json(dados / "secoes" / f"{secao}.json", {"esquema": arm.VERSAO_ESQUEMA, "secao": secao,
                                                             "gerado_em": agora, "series": docs})
    cartoes = []
    catalogo_por_id = {s["id"]: s for s in catalogo.SERIES}
    for rotulo, sid in catalogo.FAIXA:
        doc = arm.ler_serie(dados, sid)
        sub = catalogo_por_id.get(sid, {}).get("substituta")
        doc_sub = arm.ler_serie(dados, sub) if sub else None
        if doc_sub and (not doc or doc_sub["data_referencia"] > doc["data_referencia"]):
            rotulo, sid, doc = catalogo.ROTULO_SUBSTITUTA.get(sub, doc_sub["nome"]), sub, doc_sub
        if not doc:
            cartoes.append({"rotulo": rotulo, "serie": sid, "disponivel": False})
            continue
        cartoes.append({"rotulo": rotulo, "serie": sid, "disponivel": True,
                        **{c: doc.get(c) for c in ("ultimo_valor", "valor_anterior", "unidade", "data_referencia",
                                                   "frequencia", "fonte", "codigo", "coletado_em",
                                                   "proxima_divulgacao", "verificacao_nome")}})
    arm.gravar_json(dados / "latest.json", {"esquema": arm.VERSAO_ESQUEMA, "gerado_em": agora, "indicadores": cartoes})
    # catálogo leve: metadados de todas as séries, sem observações (para "atualizado em" e a tabela de fontes)
    leves = []
    for spec in catalogo.SERIES:
        doc = arm.ler_serie(dados, spec["id"])
        if doc:
            leve = {k: v for k, v in doc.items() if k != "observacoes"}
            leve["max_atraso_dias"] = spec["max_atraso_dias"]
            if spec.get("substituta"):
                leve["substituta"] = spec["substituta"]
            if spec.get("pausa_anual"):
                leve["pausa_anual"] = spec["pausa_anual"]
            leves.append(leve)
    arm.gravar_json(dados / "catalogo.json", {"esquema": arm.VERSAO_ESQUEMA, "gerado_em": agora, "series": leves})
    arm.gravar_json(dados / "calendario.json", {"esquema": arm.VERSAO_ESQUEMA, "gerado_em": agora,
                                                "eventos": calendario.agenda(cal, catalogo.SERIES)})
    contagem = defaultdict(int)
    for reg in status.values():
        contagem[reg["situacao"]] += 1
    arm.gravar_json(dados / "status.json", {"esquema": arm.VERSAO_ESQUEMA, "gerado_em": agora,
                                            "resumo": dict(sorted(contagem.items())), "n_alertas": len(alertas),
                                            "series": dict(sorted(status.items()))})
    arm.gravar_json(dados / "_alertas.json", {"gerado_em": agora, "alertas": alertas})


def executar(dados: Path, *, completo: bool = False, apenas: list[str] | None = None,
             serie: str | None = None, http: Http | None = None, hoje: date | None = None,
             com_curva: bool = True, com_calendario: bool = True) -> dict:
    http = http or Http()
    hoje = hoje or date.today()
    agora = _agora()
    status: dict = {}
    alertas: list = []
    cal = calendario.carregar(http) if com_calendario else {}

    escolhidas = [s for s in catalogo.SERIES if (not serie or s["id"] == serie)
                  and (not apenas or s["conector"] in apenas or s["conector"] == "derivada")]
    grupos = defaultdict(list)
    for s in escolhidas:
        grupos[s["conector"]].append(s)

    for nome, specs in grupos.items():
        if nome == "derivada":
            continue
        inicio = _inicio_do_grupo(specs, dados, completo)
        log.info("== %s: %d serie(s), a partir de %s", nome, len(specs), inicio)
        try:
            resultados = CONECTORES[nome].coletar(http, specs, inicio, hoje)
        except Exception as e:  # um conector quebrado não derruba os outros
            log.exception("conector %s quebrou", nome)
            resultados = {s["id"]: ErroFonte(f"conector quebrou: {e!r}") for s in specs}
        for s in specs:
            _processar(s, resultados.get(s["id"], ErroFonte("conector nao devolveu a serie")),
                       dados, cal, hoje, agora, status, alertas)

    for s in grupos.get("derivada", []):
        try:
            obs = transformacoes.calcular(s, lambda i: arm.observacoes(arm.ler_serie(dados, i)))
            if not obs:
                status[s["id"]] = {"conector": "derivada", "situacao": "sem_dados",
                                   "detalhe": "serie(s) de origem ainda sem dados", "avisos": []}
                continue
            _processar(dict(s, revisao_ampla_ok=True), obs, dados, cal, hoje, agora, status, alertas)
        except Exception as e:
            log.exception("derivada %s quebrou", s["id"])
            status[s["id"]] = {"conector": "derivada", "situacao": "erro_fonte", "detalhe": repr(e)[:300], "avisos": []}
            alertas.append({"serie": s["id"], "tipo": "erro_fonte", "mensagem": repr(e)[:300]})

    if com_curva and not serie and (not apenas or "b3" in apenas):
        _curva_di(http, dados, hoje, agora, status, alertas)
    _conferir_atraso(dados, hoje, status, alertas)
    _publicar_agregados(dados, cal, agora, status, alertas)

    resumo = defaultdict(int)
    for reg in status.values():
        resumo[reg["situacao"]] += 1
    log.info("RESUMO: %s | alertas: %d | chamadas HTTP: %d", dict(sorted(resumo.items())), len(alertas),
             getattr(http, "chamadas", 0))
    return {"status": status, "alertas": alertas, "resumo": dict(resumo)}


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Coleta diaria do Rio Brembo")
    p.add_argument("--completo", action="store_true", help="carga historica desde 2013")
    p.add_argument("--apenas", nargs="*", help="conectores a rodar")
    p.add_argument("--serie", help="uma unica serie (id)")
    p.add_argument("--dados", default="data", help="pasta de saida")
    p.add_argument("-v", "--verboso", action="store_true")
    a = p.parse_args(argv)
    logging.basicConfig(level=logging.DEBUG if a.verboso else logging.INFO, stream=sys.stdout,
                        format="%(asctime)s %(levelname)-7s %(name)s | %(message)s", datefmt="%H:%M:%S")
    r = executar(Path(a.dados), completo=a.completo, apenas=a.apenas, serie=a.serie)
    falhas = sum(v for k, v in r["resumo"].items() if k in ("erro_fonte", "rejeitada"))
    return 1 if falhas > 0.5 * max(1, len(r["status"])) else 0


if __name__ == "__main__":
    sys.exit(main())
