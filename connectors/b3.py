"""B3 — Boletim diário ("Pesquisa por pregão").

Dois produtos:
1. Séries de índices (arquivo IR{aammdd}.zip, mensagem BVBG.087): fechamento do Ibovespa.
   Parâmetros no catálogo: {"indice": "IBOV"}
2. Curva de DI futuro (arquivo PR{aammdd}.zip, mensagem BVBG.086): taxa de ajuste de cada
   vencimento de DI1. Não é série temporal; fica em data/curvas/br_di_b3.json (ver `curva_di`).

Limites verificados: os arquivos existem para ao menos um ano para trás, não desde 2013. O arquivo
de preços tem ~10 MB zipado (~115 MB aberto) e sai em até 4 versões no dia; a última é a final.

Proteção contra a B3 fora do ar (08/12/2026 o servidor não respondeu, cada arquivo esperou 4 × 300 s e a
coleta inteira estourou o limite do GitHub, perdendo também as outras fontes):
- cada arquivo espera no máximo TIMEOUT_S, com TENTATIVAS tentativas;
- a primeira falha de rede marca a B3 como fora do ar nesta coleta: os pedidos seguintes (outros dias,
  curva de DI) falham na hora, sem esperar;
- todos os pedidos à B3 de uma coleta somados têm um teto de ORCAMENTO_S.
A falha vira "erro_fonte": o pipeline mantém o último JSON válido e abre o alerta, e o resto da coleta segue.
"""
from __future__ import annotations

import io
import logging
import re
import time
import zipfile
from datetime import date, timedelta

from .base import ErroFonte, Http, NaoPublicado, dias_uteis, ordenar

log = logging.getLogger("riobrembo.b3")
URL = "https://www.b3.com.br/pesquisapregao/download"
MESES_DI = {"F": 1, "G": 2, "H": 3, "J": 4, "K": 5, "M": 6, "N": 7, "Q": 8, "U": 9, "V": 10, "X": 11, "Z": 12}
RETROCESSO_PADRAO = 45  # dias corridos buscados numa primeira carga de índices
TIMEOUT_S = 30          # espera máxima sem receber nada; quando responde, até o arquivo de preços (~6 MB) chega em segundos
TENTATIVAS = 3          # a B3 trava pedidos soltos (08/12: um arquivo travou e o mesmo veio em 1 s minutos depois)
ORCAMENTO_S = 8 * 60    # teto de tempo de todos os pedidos à B3 numa mesma coleta


def _estado(http: Http) -> dict:
    """Estado da B3 nesta coleta, preso ao cliente HTTP (um por execução do pipeline)."""
    estado = getattr(http, "_b3_estado", None)
    if estado is None:
        estado = {"inicio": time.monotonic(), "falha": None}
        http._b3_estado = estado
    return estado


def _ultimo_xml(http: Http, prefixo: str, dia: date, ttl: float) -> bytes:
    nome = f"{prefixo}{dia.strftime('%y%m%d')}.zip"
    estado = _estado(http)
    if estado["falha"]:
        raise ErroFonte(f"B3 sem resposta nesta coleta; {nome} nao pedido ({estado['falha']})")
    if time.monotonic() - estado["inicio"] > ORCAMENTO_S:
        estado["falha"] = f"tempo maximo de {ORCAMENTO_S // 60} min esgotado"
        raise ErroFonte(f"B3: {estado['falha']}; {nome} nao pedido")
    try:
        corpo = http.bytes(URL, params={"filelist": nome}, ttl=ttl, timeout=TIMEOUT_S,
                           tentativas=TENTATIVAS, aceitar_vazio=True)
    except ErroFonte as e:
        estado["falha"] = str(e)[:200]
        raise
    if len(corpo) < 200:  # a B3 devolve um ZIP minúsculo/vazio quando o arquivo não existe
        raise NaoPublicado(f"B3 {nome}: arquivo inexistente ou ainda nao publicado")
    try:
        externo = zipfile.ZipFile(io.BytesIO(corpo))
        interno = zipfile.ZipFile(io.BytesIO(externo.read(externo.namelist()[0])))
        return interno.read(sorted(interno.namelist())[-1])  # a última versão do dia
    except (zipfile.BadZipFile, IndexError) as e:
        raise NaoPublicado(f"B3 {nome}: conteudo nao e ZIP valido ({e})")


def interpretar_indices(xml: bytes) -> tuple[str, dict[str, float]]:
    texto = xml.decode("utf-8", errors="replace")
    m = re.search(r"<TradDt>\s*<Dt>(\d{4}-\d{2}-\d{2})</Dt>", texto)
    if not m:
        raise ErroFonte("B3 indices: data do pregao nao encontrada")
    fechamentos = {}
    for bloco in texto.split("<IndxInf>")[1:]:
        t = re.search(r"<TckrSymb>([^<]+)</TckrSymb>", bloco)
        c = re.search(r"<ClsgPric[^>]*>([-\d.]+)</ClsgPric>", bloco)
        if t and c:
            fechamentos[t.group(1)] = float(c.group(1))
    return m.group(1), fechamentos


def interpretar_di(xml: bytes) -> tuple[str, list[tuple[str, str, float]]]:
    """Devolve (data_iso, [(contrato, 'AAAA-MM' do vencimento, taxa de ajuste % a.a.)])."""
    m = re.search(rb"<TradDt>\s*<Dt>(\d{4}-\d{2}-\d{2})</Dt>", xml)
    if not m:
        raise ErroFonte("B3 precos: data do pregao nao encontrada")
    curva = []
    for bloco in xml.split(b"<PricRpt>")[1:]:
        t = re.search(rb"<TckrSymb>DI1([FGHJKMNQUVXZ])(\d{2})</TckrSymb>", bloco)
        if not t:
            continue
        taxa = re.search(rb"<AdjstdQtTax[^>]*>([-\d.]+)</AdjstdQtTax>", bloco)
        if not taxa:
            continue
        letra, ano = t.group(1).decode(), 2000 + int(t.group(2))
        curva.append((f"DI1{letra}{t.group(2).decode()}", f"{ano}-{MESES_DI[letra]:02d}", float(taxa.group(1))))
    if not curva:
        raise ErroFonte("B3 precos: nenhum contrato DI1 com taxa de ajuste")
    return m.group(1).decode(), sorted(curva, key=lambda c: c[1])


def curva_di(http: Http, dia: date) -> tuple[str, list[tuple[str, str, float]]]:
    """Curva de DI futuro do pregão `dia`. Levanta NaoPublicado se o arquivo não existir."""
    data_ref, curva = interpretar_di(_ultimo_xml(http, "PR", dia, ttl=6 * 3600))
    if data_ref != dia.isoformat():
        raise NaoPublicado(f"B3 precos: pedi {dia} e veio {data_ref}")
    return data_ref, curva


def coletar(http: Http, series: list[dict], inicio: date, fim: date) -> dict:
    obs: dict[str, dict[str, float]] = {s["id"]: {} for s in series}
    primeiro = max(inicio, fim - timedelta(days=RETROCESSO_PADRAO))
    lidos, erro = 0, None
    for dia in dias_uteis(primeiro, fim):
        try:
            data_ref, fechamentos = interpretar_indices(_ultimo_xml(http, "IR", dia, ttl=24 * 3600))
        except NaoPublicado as e:
            log.info("%s", e)
            continue
        except ErroFonte as e:
            erro = e
            log.error("B3 indices %s falhou: %s; os demais dias ficam para a proxima coleta", dia, e)
            break
        if data_ref != dia.isoformat():
            continue
        lidos += 1
        for s in series:
            if s["params"]["indice"] in fechamentos:
                obs[s["id"]][data_ref] = fechamentos[s["params"]["indice"]]
    if lidos == 0 and erro is not None:
        return {s["id"]: erro for s in series}
    log.info("B3 indices: %d pregao(oes) lido(s)", lidos)
    return {sid: ordenar(o) for sid, o in obs.items()}
