"""Verificação externa (critério de aceite da Fase 2).

Sorteia N valores dos JSON publicados e confere cada um DIRETO na fonte oficial, com código
próprio: este arquivo não importa nada de /connectors nem de /pipeline, de propósito. Se o
conector tiver um erro de leitura, este script não herda o mesmo erro.

    python tests/verify_sources.py                 # 30 valores, semente aleatória
    python tests/verify_sources.py --n 30 --semente 42 --dados data --relatorio docs/verificacao.json

Metade dos sorteios cai no valor mais recente de cada série (o que aparece no site) e metade em
qualquer ponto do histórico. Séries derivadas (cálculo nosso) não entram: não há fonte para
conferir. Quando a fonte não guarda mais a data sorteada (a Anbima só guarda ~5 dias úteis), o
sorteio é refeito e isso é contado no relatório.

Sai com código 0 só se 100% dos valores conferirem.
"""
from __future__ import annotations

import argparse
import csv
import io
import json
import os
import random
import re
import sys
import time
import zipfile
from datetime import date, datetime, timezone
from pathlib import Path
from urllib.parse import quote

import requests

TOLERANCIA = 1e-6
SESSAO = requests.Session()
SESSAO.headers["User-Agent"] = "RioBrembo-verificador/0.1"
_memo: dict = {}


class NaoVerificavel(Exception):
    """A fonte não tem (mais) como responder por esta data."""


def baixar(url, *, metodo="GET", **kw) -> bytes:
    chave = (metodo, url, json.dumps(kw, sort_keys=True, default=str))
    if chave in _memo:
        return _memo[chave]
    erro = None
    for tentativa in range(4):
        try:
            r = SESSAO.request(metodo, url, timeout=kw.pop("timeout", 180), **kw)
            if r.status_code == 200 and (r.content or kw.get("data")):
                _memo[chave] = r.content
                return r.content
            erro = f"HTTP {r.status_code}"
            if r.status_code in (400, 403, 404):
                break
        except requests.RequestException as e:
            erro = repr(e)
        time.sleep(2 * (tentativa + 1))
    raise RuntimeError(f"{url}: {erro}")


def br(n: str) -> float:
    return float(n.strip().replace(".", "").replace(",", "."))


# ---- uma função por fonte: recebe os metadados da série e a data, devolve o valor oficial ------
def f_bcb_sgs(meta, d):
    codigo = meta["codigo"].split()[1]
    dia = datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m/%Y")
    linhas = json.loads(baixar(f"https://api.bcb.gov.br/dados/serie/bcdata.sgs.{codigo}/dados?formato=json"
                               f"&dataInicial={dia}&dataFinal={dia}"))
    achados = [l for l in linhas if l["data"] == dia]
    if not achados:
        raise RuntimeError(f"SGS {codigo} nao devolveu {dia}: {linhas[:2]}")
    return float(achados[0]["valor"])


def f_bcb_ptax(meta, d):
    campo = meta["codigo"].split("/")[-1].strip()
    dia = datetime.strptime(d, "%Y-%m-%d").strftime("%m-%d-%Y")
    j = json.loads(baixar("https://olinda.bcb.gov.br/olinda/servico/PTAX/versao/v1/odata/"
                          f"CotacaoDolarDia(dataCotacao=@d)?@d='{dia}'&$format=json"))
    return float(j["value"][0][campo])


def f_bcb_focus(meta, d):
    recurso, indicador, extra = [p.strip() for p in meta["codigo"].split("/")][:3]
    filtro = f"Indicador eq '{indicador}' and Data eq '{d}' and baseCalculo eq 0"
    if recurso == "ExpectativasMercadoAnuais":
        filtro += f" and DataReferencia eq '{int(d[:4]) + int(extra.replace('ano+', ''))}'"
    else:
        filtro += " and Suavizada eq 'S'"
    j = json.loads(baixar("https://olinda.bcb.gov.br/olinda/servico/Expectativas/versao/v1/odata/"
                          f"{recurso}?$filter={quote(filtro)}&$format=json"))
    if len(j["value"]) != 1:
        raise RuntimeError(f"Focus devolveu {len(j['value'])} linhas para {filtro}")
    return float(j["value"][0]["Mediana"])


def f_ibge_sidra(meta, d):
    m = re.search(r"/t/(\d+)/n1/all/v/(\d+)/p/all(/[^?]*)?", meta["url"])
    tabela, variavel, classif = m.group(1), m.group(2), m.group(3) or ""
    ano, mes = int(d[:4]), int(d[5:7])
    trimestral = meta["frequencia"] == "trimestral"
    periodo = f"{ano}{(mes - 1) // 3 + 1:02d}" if trimestral else f"{ano}{mes:02d}"
    linhas = json.loads(baixar(f"https://apisidra.ibge.gov.br/values/t/{tabela}/n1/all/v/{variavel}/p/{periodo}{classif}?formato=json"))
    if len(linhas) != 2:
        raise RuntimeError(f"SIDRA {tabela} devolveu {len(linhas) - 1} linhas para {periodo}")
    return float(linhas[1]["V"])


def f_tesouro(meta, d):
    _, tipo, venc = meta["codigo"].split(" / ")
    texto = baixar("https://www.tesourotransparente.gov.br/ckan/dataset/df56aa42-484a-4a59-8184-7676580c81e3/"
                   "resource/796d2059-14e9-44e3-80c9-2d9e30b405c1/download/PrecoTaxaTesouroDireto.csv", timeout=400).decode("latin-1")
    dia = datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m/%Y")
    for linha in csv.reader(io.StringIO(texto), delimiter=";"):
        if linha[:3] == [tipo, venc, dia]:
            return br(linha[3])
    raise RuntimeError(f"Tesouro Direto: {tipo} {venc} {dia} nao esta no arquivo")


def f_anbima(meta, d):
    m = re.match(r"ETTJ (\w+) / vertice (\d+)", meta["codigo"])
    coluna = {"IPCA": 1, "PRE": 2, "IMPLICITA": 3}[m.group(1)]
    dia = datetime.strptime(d, "%Y-%m-%d").strftime("%d/%m/%Y")
    corpo = baixar("https://www.anbima.com.br/informacoes/est-termo/CZ-down.asp", metodo="POST",
                   data={"Idioma": "PT", "Dt_Ref": dia, "saida": "csv"})
    if not corpo.strip():
        raise NaoVerificavel(f"a Anbima nao guarda mais a ETTJ de {dia}")
    linhas = corpo.decode("latin-1").splitlines()
    if not linhas[0].startswith(dia):
        raise RuntimeError(f"Anbima devolveu outra data: {linhas[0][:10]}")
    inicio = next(i for i, l in enumerate(linhas) if l.startswith("Vertices;ETTJ IPCA"))
    for l in linhas[inicio + 1:]:
        p = l.split(";")
        if p[0].replace(".", "") == m.group(2):
            return br(p[coluna])
    raise RuntimeError(f"Anbima: vertice {m.group(2)} ausente")


def f_b3(meta, d):
    dia = datetime.strptime(d, "%Y-%m-%d")
    corpo = baixar(f"https://www.b3.com.br/pesquisapregao/download?filelist=IR{dia.strftime('%y%m%d')}.zip")
    if len(corpo) < 200:
        raise NaoVerificavel(f"a B3 nao tem o arquivo de indices de {d}")
    interno = zipfile.ZipFile(io.BytesIO(zipfile.ZipFile(io.BytesIO(corpo)).read(f"IR{dia.strftime('%y%m%d')}.zip")))
    xml = interno.read(sorted(interno.namelist())[-1]).decode("utf-8", "replace")
    if f"<Dt>{d}</Dt>" not in xml:
        raise RuntimeError("B3: data do arquivo nao confere")
    bloco = xml[xml.index("<TckrSymb>IBOV</TckrSymb>"):]
    return float(re.search(r"<ClsgPric[^>]*>([\d.]+)<", bloco[:bloco.index("</IndxInf>")]).group(1))


def f_treasury(meta, d):
    tipo, coluna = [p.strip() for p in meta["codigo"].split("/")]
    texto = baixar("https://home.treasury.gov/resource-center/data-chart-center/interest-rates/"
                   f"daily-treasury-rates.csv/{d[:4]}/all?type={tipo}&field_tdr_date_value={d[:4]}&page&_format=csv").decode()
    dia = datetime.strptime(d, "%Y-%m-%d").strftime("%m/%d/%Y")
    for linha in csv.DictReader(io.StringIO(texto)):
        if linha["Date"] == dia:
            return float(linha[coluna])
    raise RuntimeError(f"Treasury: {dia} ausente em {tipo}")


def f_nyfed(meta, d):
    campo = meta["codigo"].split("/")[-1].strip()
    j = json.loads(baixar(f"https://markets.newyorkfed.org/api/rates/unsecured/effr/search.json?startDate={d}&endDate={d}"))
    return float(j["refRates"][0][campo])


def f_bls(meta, d):
    corpo = {"seriesid": [meta["codigo"]], "startyear": d[:4], "endyear": d[:4]}
    if os.environ.get("BLS_API_KEY"):
        corpo["registrationkey"] = os.environ["BLS_API_KEY"]
    j = json.loads(baixar("https://api.bls.gov/publicAPI/v2/timeseries/data/", metodo="POST", json=corpo))
    if j.get("status") != "REQUEST_SUCCEEDED":
        raise NaoVerificavel(f"BLS recusou a consulta (cota diaria?): {j.get('message')}")
    for o in j["Results"]["series"][0]["data"]:
        if o["year"] == d[:4] and o["period"] == "M" + d[5:7]:
            return float(o["value"])
    raise RuntimeError(f"BLS {meta['codigo']}: {d} ausente")


def f_bea(meta, d):
    codigo = meta["codigo"].split()[0]
    pacote = zipfile.ZipFile(io.BytesIO(baixar("https://apps.bea.gov/national/Release/TXT/FlatFiles.zip", timeout=400)))
    ano, mes = d[:4], int(d[5:7])
    if meta["frequencia"] == "trimestral":
        arquivo, periodo = "nipadataQ.txt", f"{ano}Q{(mes - 1) // 3 + 1}"
    else:
        arquivo, periodo = "nipadataM.txt", f"{ano}M{mes:02d}"
    prefixo = f"{codigo},{periodo},"
    for linha in pacote.read(arquivo).decode().splitlines():
        if linha.startswith(prefixo):
            return float(linha[len(prefixo):].strip('"').replace(",", ""))
    raise RuntimeError(f"BEA: {prefixo} ausente")


FONTES = {"bcb_sgs": f_bcb_sgs, "bcb_ptax": f_bcb_ptax, "bcb_focus": f_bcb_focus, "ibge_sidra": f_ibge_sidra,
          "tesouro": f_tesouro, "anbima": f_anbima, "b3": f_b3, "treasury": f_treasury, "nyfed": f_nyfed,
          "bls": f_bls, "bea": f_bea}


def conector_de(meta: dict) -> str | None:
    """Deduz a fonte pelos metadados publicados (o JSON não guarda o nome do conector)."""
    cod, fonte = meta["codigo"], meta["fonte"]
    if meta.get("derivada"):
        return None
    if cod.startswith("SGS "):
        return "bcb_sgs"
    if cod.startswith("PTAX"):
        return "bcb_ptax"
    if cod.startswith("Expectativas"):
        return "bcb_focus"
    if cod.startswith("SIDRA"):
        return "ibge_sidra"
    if cod.startswith("PrecoTaxa"):
        return "tesouro"
    if cod.startswith("ETTJ"):
        return "anbima"
    if cod.startswith("IR{"):
        return "b3"
    if cod.startswith("daily_treasury"):
        return "treasury"
    if cod.startswith("EFFR"):
        return "nyfed"
    if fonte == "BLS":
        return "bls"
    if fonte.startswith("BEA"):
        return "bea"
    return None  # FRED: precisa de chave; fica fora do sorteio


def numero_da_tela(texto: str, idioma: str) -> float:
    """Converte o texto exibido ("−0,4%", "170.284", "5.6934") de volta em número."""
    t = texto.replace("−", "-").replace(" ", " ")
    t = re.search(r"-?[\d.,]+", t).group(0)
    t = t.replace(".", "").replace(",", ".") if idioma == "pt" else t.replace(",", "")
    return float(t)


def verificar_tela(a, semente: int) -> int:
    """Confere o que está NA TELA do site: cada item é {serie, data, valor, casas, modulo, texto, idioma},
    extraído do DOM por window.rbTela(). Três testes por item:
      1. o texto exibido, lido de volta, é o valor arredondado nas casas mostradas;
      2. o valor é o que está no JSON publicado para aquela série e data;
      3. o valor é o que a fonte oficial devolve agora para aquela série e data.
    """
    itens = json.loads(Path(a.tela).read_text(encoding="utf-8"))
    unicos = {}
    for it in itens:
        unicos.setdefault((it["serie"], it["data"], it["texto"], it["idioma"]), it)
    itens = list(unicos.values())
    if a.n and a.n < len(itens):
        itens = random.Random(semente).sample(itens, a.n)
    print(f"semente {semente} | {len(unicos)} valores distintos na tela | conferindo {len(itens)}\n")
    resultados, cota_bls = [], 0
    for it in itens:
        doc = json.loads((Path(a.dados) / "series" / f"{it['serie']}.json").read_text(encoding="utf-8"))
        fonte = conector_de(doc)
        problemas = []
        esperado = abs(it["valor"]) if it.get("modulo") else it["valor"]
        try:
            # o texto é o valor arredondado nas casas exibidas: tem de estar a no máximo meia unidade da última
            # casa (não se usa round() do Python aqui: ele arredonda 22,15 para 22,1 e o navegador, para 22,2)
            lido = numero_da_tela(it["texto"], it["idioma"])
            if abs(lido - esperado) > 0.5 * 10 ** -it["casas"] + 1e-9:
                problemas.append(f"texto '{it['texto']}' = {lido}, esperado {esperado} com {it['casas']} casa(s)")
        except (AttributeError, ValueError):
            problemas.append(f"texto ilegivel: {it['texto']!r}")
        no_json = dict(map(tuple, doc["observacoes"])).get(it["data"])
        if no_json is None or abs(no_json - it["valor"]) > TOLERANCIA * max(1.0, abs(it["valor"])):
            problemas.append(f"JSON publicado tem {no_json}")
        oficial, pulado = None, None
        if fonte is None:
            pulado = "sem verificador para esta fonte (FRED ou derivada)"
        elif fonte == "bls" and cota_bls >= 6:
            pulado = "cota do BLS preservada"
        else:
            cota_bls += fonte == "bls"
            try:
                oficial = FONTES[fonte](doc, it["data"])
                if abs(oficial - it["valor"]) > TOLERANCIA * max(1.0, abs(oficial)):
                    problemas.append(f"fonte oficial tem {oficial}")
            except NaoVerificavel as e:
                pulado = str(e)
            except Exception as e:
                problemas.append(f"erro ao consultar a fonte: {e!r}"[:200])
        ok = not problemas
        resultados.append({**it, "fonte": doc["fonte"], "codigo": doc["codigo"], "oficial": oficial,
                           "confere": ok, "problemas": problemas, "fonte_nao_consultada": pulado})
        print(f"{len(resultados):>3}. {'OK   ' if ok else 'FALHA'} {it['serie']:<34} {it['data']}  tela={it['texto']!r:<14} "
              f"oficial={oficial!r:<12} [{doc['fonte']}]" + (f"  ({pulado})" if pulado else "") + ("  " + "; ".join(problemas) if problemas else ""))
    certos = sum(r["confere"] for r in resultados)
    na_fonte = sum(r["oficial"] is not None for r in resultados)
    print(f"\nRESULTADO (tela): {certos}/{len(resultados)} conferem | {na_fonte} consultados na fonte oficial, "
          f"{len(resultados) - na_fonte} conferidos so contra o JSON e o texto")
    if a.relatorio:
        Path(a.relatorio).parent.mkdir(parents=True, exist_ok=True)
        Path(a.relatorio).write_text(json.dumps({
            "executado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "semente": semente,
            "valores_na_tela": len(unicos), "conferidos": len(resultados), "conferem": certos,
            "consultados_na_fonte": na_fonte, "resultados": resultados}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if resultados and certos == len(resultados) else 1


def main(argv=None) -> int:
    p = argparse.ArgumentParser()
    p.add_argument("--n", type=int, default=30)
    p.add_argument("--semente", type=int, default=None)
    p.add_argument("--dados", default="data")
    p.add_argument("--relatorio", default=None, help="grava o resultado em JSON")
    p.add_argument("--tela", default=None, help="JSON com os valores extraidos do site por window.rbTela(); --n 0 confere todos")
    a = p.parse_args(argv)
    semente = a.semente if a.semente is not None else int(time.time())
    if a.tela:
        return verificar_tela(a, semente)
    sorteio = random.Random(semente)

    candidatas = []
    for caminho in sorted((Path(a.dados) / "series").glob("*.json")):
        doc = json.loads(caminho.read_text(encoding="utf-8"))
        fonte = conector_de(doc)
        if fonte and doc.get("observacoes"):
            candidatas.append((fonte, doc))
    if not candidatas:
        print("nenhuma serie verificavel em", a.dados)
        return 2
    por_fonte: dict[str, list] = {}
    for fonte, doc in candidatas:
        por_fonte.setdefault(fonte, []).append(doc)
    print(f"semente {semente} | {len(candidatas)} series verificaveis em {len(por_fonte)} fontes | sorteando {a.n} valores\n")

    resultados, refeitos, cota_bls = [], [], 0
    fontes = sorted(por_fonte)
    tentativas = 0
    while len(resultados) < a.n and tentativas < a.n * 6:
        tentativas += 1
        # primeiro uma passada por todas as fontes, depois sorteio livre entre as séries
        fonte = fontes[len(resultados)] if len(resultados) < len(fontes) and not refeitos[-1:] == [fontes[len(resultados)]] \
            else sorteio.choice(candidatas)[0]
        if fonte == "bls" and cota_bls >= 4:  # preserva a cota diária do BLS para a coleta
            continue
        doc = sorteio.choice(por_fonte[fonte])
        recente = sorteio.random() < 0.5
        d, publicado = doc["observacoes"][-1] if recente else sorteio.choice(doc["observacoes"])
        if any(r["serie"] == doc["id"] and r["data"] == d for r in resultados):
            continue
        cota_bls += fonte == "bls"
        try:
            oficial = FONTES[fonte](doc, d)
        except NaoVerificavel as e:
            refeitos.append(fonte)
            print(f"  (sorteio refeito: {doc['id']} {d}: {e})")
            continue
        except Exception as e:  # falha ao consultar conta como reprovação, não como "pulado"
            oficial, erro = None, repr(e)[:200]
        else:
            erro = None
        ok = oficial is not None and abs(oficial - publicado) <= TOLERANCIA * max(1.0, abs(oficial))
        resultados.append({"serie": doc["id"], "fonte": doc["fonte"], "codigo": doc["codigo"], "data": d,
                           "publicado": publicado, "oficial": oficial, "confere": ok, "erro": erro,
                           "tipo": "mais recente" if recente else "historico"})
        print(f"{len(resultados):>2}. {'OK   ' if ok else 'FALHA'} {doc['id']:<34} {d}  publicado={publicado!r:<14} "
              f"oficial={oficial!r:<14} [{doc['fonte']}]" + (f"  ERRO: {erro}" if erro else ""))

    certos = sum(r["confere"] for r in resultados)
    cobertas = sorted({r["fonte"] for r in resultados})
    print(f"\nRESULTADO: {certos}/{len(resultados)} conferem ({100 * certos / max(1, len(resultados)):.0f}%) | "
          f"{len(cobertas)} fontes cobertas | {len(refeitos)} sorteio(s) refeito(s)")
    if a.relatorio:
        Path(a.relatorio).parent.mkdir(parents=True, exist_ok=True)
        Path(a.relatorio).write_text(json.dumps({
            "executado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat(), "semente": semente,
            "pedidos": a.n, "conferem": certos, "total": len(resultados), "sorteios_refeitos": len(refeitos),
            "fontes_cobertas": cobertas, "resultados": resultados}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if resultados and certos == len(resultados) and len(resultados) == a.n else 1


if __name__ == "__main__":
    sys.exit(main())
