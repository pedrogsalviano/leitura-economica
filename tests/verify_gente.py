"""Verificação externa dos dados da página Gente.

Confere TODOS os números de data/gente/recortes.json e data/gente/cidades.json direto no IBGE, com
código próprio: este arquivo não importa nada de /connectors nem de /pipeline, de propósito.

Caminho independente: o conector lê `apisidra.ibge.gov.br`; este script lê a outra API oficial do
IBGE para as mesmas tabelas, `servicodados.ibge.gov.br/api/v3/agregados`.

    python tests/verify_gente.py
    python tests/verify_gente.py --dados data --relatorio docs/verificacao-gente.json --pontos 25
    python tests/verify_gente.py --tela .cache/tela.json     # confere também o que está NA TELA

O que é conferido:
 1. cada valor oficial (base, partes dos grupos, apoio, faixas de idade, percentis de renda) contra a fonte;
 2. cada grupo somado: a soma das partes é refeita aqui;
 3. a base: os grupos têm de somar a base declarada (o erro do vídeo de referência era de base);
 4. cada percentual e cada número calculado (derivado), refeitos a partir dos valores oficiais;
 5. as pessoas desenhadas: repartição refeita aqui, e a soma tem de dar o total desenhado;
 6. cidades: população de todos os municípios listados, soma das regiões e do país, região de cada
    município e a posição de uma amostra contra o centroide publicado pelo IBGE;
 7. com --tela: cada número marcado na página (data-gente) contra o valor oficial, o texto exibido contra
    o valor (arredondamento) e os números calculados que aparecem nos títulos.

Como gerar o arquivo da tela: com o servidor local no ar (tests/servidor_local.py), abrir
http://localhost:8765/site/gente.html?lang=pt e rodar no console do navegador:
    await fetch("/__tela", {method: "POST", body: JSON.stringify([rbTelaGente()])})

Sai com código 0 só se 100% das conferências passarem.
"""
from __future__ import annotations

import argparse
import json
import math
import random
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import requests

V3 = "https://servicodados.ibge.gov.br/api/v3/agregados"
SESSAO = requests.Session()
SESSAO.headers["User-Agent"] = "RioBrembo-verificador/0.1"
_memo: dict = {}


def baixar(url: str):
    if url in _memo:
        return _memo[url]
    erro = None
    for tentativa in range(4):
        try:
            r = SESSAO.get(url, timeout=240)
            if r.status_code == 200 and r.content:
                _memo[url] = r.json()
                return _memo[url]
            erro = f"HTTP {r.status_code}"
            if r.status_code in (400, 404):
                break
        except (requests.RequestException, ValueError) as e:
            erro = repr(e)
        time.sleep(2 * (tentativa + 1))
    raise RuntimeError(f"{url}: {erro}")


def oficial(consulta: dict, local: str = "N1[all]") -> float:
    """O valor que o IBGE publica para a consulta gravada no JSON."""
    url = f"{V3}/{consulta['tabela']}/periodos/{consulta['periodo']}/variaveis/{consulta['variavel']}?localidades={local}"
    cl = consulta.get("classificacao") or {}
    if cl:
        url += "&classificacao=" + "|".join(f"{k}[{v}]" for k, v in cl.items())
    dados = baixar(url)
    resultados = dados[0]["resultados"]
    if len(resultados) != 1 or len(resultados[0]["series"]) != 1:
        raise RuntimeError(f"esperava 1 resultado, vieram {len(resultados)} em {url}")
    return float(resultados[0]["series"][0]["serie"][consulta["periodo"]])


def maiores_restos(valores: list[float], n: int) -> list[int]:
    total = sum(valores)
    cotas = [v * n / total for v in valores]
    inteiros = [math.floor(c) for c in cotas]
    ordem = sorted(range(len(valores)), key=lambda i: (-(cotas[i] - inteiros[i]), -valores[i], i))
    for i in ordem[: n - sum(inteiros)]:
        inteiros[i] += 1
    return inteiros


class Relatorio:
    def __init__(self):
        self.itens: list[dict] = []
        self.avisos: list[str] = []

    def conferir(self, onde: str, o_que: str, publicado, esperado, tolerancia: float = 1e-6) -> bool:
        ok = publicado is not None and esperado is not None and abs(float(publicado) - float(esperado)) <= tolerancia
        self.itens.append({"onde": onde, "o_que": o_que, "publicado": publicado, "esperado": esperado, "ok": ok})
        if not ok:
            print(f"  DIVERGE {onde} | {o_que}: publicado {publicado}, esperado {esperado}")
        return ok

    def erro(self, onde: str, o_que: str, e: Exception) -> None:
        self.itens.append({"onde": onde, "o_que": o_que, "publicado": None, "esperado": None, "ok": False,
                           "erro": str(e)[:300]})
        print(f"  ERRO {onde} | {o_que}: {e}")

    @property
    def falhas(self) -> int:
        return sum(1 for i in self.itens if not i["ok"])


def _valor_oficial(rel: Relatorio, onde: str, o_que: str, item: dict) -> float | None:
    try:
        v = oficial(item["consulta"])
    except Exception as e:
        rel.erro(onde, o_que, e)
        return None
    rel.conferir(onde, o_que, item["valor"], v)
    return v


def _periodo_mais_recente(rel: Relatorio, rec: dict) -> None:
    """Aviso (não falha) se a fonte já tem período mais novo que o gravado."""
    if rec["frequencia"] == "decenal":
        return
    tabela = rec["codigo"].split()[1]
    try:
        periodos = sorted(p["id"] for p in baixar(f"{V3}/{tabela}/periodos"))
        if periodos and periodos[-1] > rec["periodo"]:
            rel.avisos.append(f"{rec['id']}: a tabela {tabela} ja tem o periodo {periodos[-1]}; o JSON esta em {rec['periodo']}")
    except Exception as e:
        rel.avisos.append(f"{rec['id']}: nao foi possivel listar os periodos da tabela {tabela}: {e}")


def verificar_recortes(doc: dict, rel: Relatorio) -> dict:
    oficiais: dict = {}
    censo = oficial({"tabela": 9514, "variavel": 93, "periodo": "2022",
                     "classificacao": {"2": "6794", "287": "100362", "286": "113635"}})
    rel.conferir("recortes", "populacao_desenho", doc["populacao_desenho"], censo)
    n = round(censo / doc["unidade_desenho"])
    rel.conferir("recortes", "n_pessoas", doc["n_pessoas"], n)

    for rec in doc["recortes"]:
        onde = rec["id"]
        print(f"== {onde} ({rec['codigo']}, {rec['periodo']})")
        _periodo_mais_recente(rel, rec)
        if rec.get("tipo") == "percentis":
            pontos = [_valor_oficial(rel, onde, f"P{p['p']}", p) for p in rec["pontos"]]
            for p, v in zip(rec["pontos"], pontos):
                oficiais[f"renda.P{p['p']}"] = v
            limpos = [v for v in pontos if v is not None]
            rel.conferir(onde, "limites em ordem crescente", int(limpos == sorted(limpos)), 1)
            continue

        base = _valor_oficial(rel, onde, "base", rec["base"])
        if base is None:
            continue
        oficiais[f"{onde}.base"] = base
        valores = {}
        for g in rec["grupos"] + rec["fora_da_base"]:
            if g["partes"]:
                partes = [_valor_oficial(rel, onde, f"{g['id']} / parte {i + 1}", p) for i, p in enumerate(g["partes"])]
                if None in partes:
                    continue
                valores[g["id"]] = sum(partes)
                rel.conferir(onde, f"{g['id']} / soma das partes", g["valor"], valores[g["id"]])
        # grupos calculados por diferença
        soma_oficiais = sum(valores.get(g["id"], 0) for g in rec["grupos"])
        for g in rec["grupos"]:
            if not g["partes"]:
                valores[g["id"]] = base - soma_oficiais
                rel.conferir(onde, f"{g['id']} / base menos a soma dos grupos", g["valor"], valores[g["id"]])
        for g in rec["fora_da_base"]:
            if not g["partes"]:
                valores[g["id"]] = censo - base
                rel.conferir(onde, f"{g['id']} / populacao menos a base", g["valor"], valores[g["id"]])

        # a base: os grupos somam a base declarada (folga só do arredondamento da fonte, 1 por parte)
        soma = sum(valores.get(g["id"], 0) for g in rec["grupos"])
        folga = sum(max(1, len(g["partes"])) for g in rec["grupos"]) if rec["diferenca_arredondamento"] else 0
        rel.conferir(onde, "grupos somam a base", soma, base, folga)
        rel.conferir(onde, "diferenca_arredondamento", rec["diferenca_arredondamento"], base - soma)

        for g in rec["grupos"]:
            if g["id"] in valores:
                rel.conferir(onde, f"{g['id']} / percentual sobre a base", g["pct"],
                             round(100 * valores[g["id"]] / base, 2), 0.005)

        universo = rec["grupos"] + rec["fora_da_base"]
        if all(x["id"] in valores for x in universo):
            esperadas = maiores_restos([valores[x["id"]] for x in universo], n)
            for x, k in zip(universo, esperadas):
                rel.conferir(onde, f"{x['id']} / pessoas desenhadas", x["pessoas"], k)
            rel.conferir(onde, "pessoas desenhadas somam o total", sum(x["pessoas"] for x in universo), n)

        for g_id, v in valores.items():
            oficiais[f"{onde}.{g_id}"] = v
        for a in rec["apoio"]:
            if "consulta" in a:
                oficiais[f"{onde}.{a['id']}"] = _valor_oficial(rel, onde, f"apoio {a['id']}", a)
        derivados = {a["id"]: a for a in rec["apoio"] if a.get("derivado")}
        if "razao_dependencia" in derivados and all(k in valores for k in ("0_14", "15_64", "65_mais")):
            rel.conferir(onde, "apoio razao_dependencia", derivados["razao_dependencia"]["valor"],
                         round(100 * (valores["0_14"] + valores["65_mais"]) / valores["15_64"], 1), 0.05)
        if "participacao" in derivados:
            try:
                pop14 = oficial(next(a for a in rec["apoio"] if a["id"] == "pop_14_mais")["consulta"])
                rel.conferir(onde, "apoio participacao", derivados["participacao"]["valor"],
                             round(100 * (valores["ocupados"] + valores["desocupados"]) / pop14, 1), 0.05)
            except Exception as e:
                rel.erro(onde, "apoio participacao", e)
        for i, fx in enumerate(rec.get("faixas", [])):
            _valor_oficial(rel, onde, f"faixa de idade {fx['de']}+", fx)
    return oficiais


def verificar_cidades(doc: dict, rel: Relatorio, n_pontos: int, semente: int) -> dict:
    onde = "cidades"
    print("== cidades (SIDRA 4714, 2022)")
    dados = baixar(f"{V3}/4714/periodos/2022/variaveis/93?localidades=N6[all]")
    pop = {s["localidade"]["id"]: int(s["serie"]["2022"]) for s in dados[0]["resultados"][0]["series"]}
    rel.conferir(onde, "numero de municipios", doc["n_municipios"], len(pop))
    rel.conferir(onde, "populacao_total", doc["populacao_total"], sum(pop.values()))

    regiao_de = {}
    for m in baixar("https://servicodados.ibge.gov.br/api/v1/localidades/municipios"):
        regiao_de[str(m["id"])] = str(m["regiao-imediata"]["regiao-intermediaria"]["id"])

    corte = doc["corte_cidade"]
    listadas = {c[0]: c for c in doc["cidades"]}
    esperadas = {cod for cod, n in pop.items() if n >= corte}
    rel.conferir(onde, f"municipios com {corte} ou mais listados", len(set(listadas) & esperadas), len(esperadas))
    rel.conferir(onde, "nenhum municipio listado a mais", len(set(listadas) - esperadas), 0)
    erradas = [c for c in doc["cidades"] if pop.get(c[0]) != c[6]]
    rel.conferir(onde, "populacao de cada municipio listado", len(erradas), 0)
    fora_regiao = [c[0] for c in doc["cidades"] if regiao_de.get(c[0]) != c[3]]
    rel.conferir(onde, "regiao intermediaria de cada municipio listado", len(fora_regiao), 0)

    por_regiao: dict = {}
    for cod, n in pop.items():
        r = por_regiao.setdefault(regiao_de[cod], {"populacao": 0, "pop_cidades": 0, "pop_menores": 0, "n_menores": 0})
        r["populacao"] += n
        r["pop_cidades" if n >= corte else "pop_menores"] += n
        r["n_menores"] += n < corte
    rel.conferir(onde, "numero de regioes intermediarias", len(doc["regioes"]), len(por_regiao))
    divergem = [r["codigo"] for r in doc["regioes"]
                if any(r[k] != por_regiao.get(r["codigo"], {}).get(k) for k in ("populacao", "pop_cidades", "pop_menores", "n_menores"))]
    rel.conferir(onde, "somas de cada regiao", len(divergem), 0)
    rel.conferir(onde, "cidades listadas + interior = pais",
                 sum(c[6] for c in doc["cidades"]) + sum(r["pop_menores"] for r in doc["regioes"]), sum(pop.values()))

    # posição: as 5 maiores e uma amostra, contra o centroide que o IBGE publica para cada município
    amostra = doc["cidades"][:5] + random.Random(semente).sample(doc["cidades"][5:], max(0, n_pontos - 5))
    maior = 0.0
    for c in amostra:
        try:
            m = baixar(f"https://servicodados.ibge.gov.br/api/v3/malhas/municipios/{c[0]}/metadados")[0]["centroide"]
            d = max(abs(m["longitude"] - c[4]), abs(m["latitude"] - c[5]))
            maior = max(maior, d)
            rel.conferir(onde, f"posicao de {c[1]} ({c[2]}), diferenca em graus", round(d, 3), 0, 0.3)
        except Exception as e:
            rel.erro(onde, f"posicao de {c[1]}", e)
    print(f"  maior diferenca de posicao na amostra: {maior:.3f} grau")
    return {f"cidades.{c[1]}": pop.get(c[0]) for c in doc["cidades"]}


def _numero_da_tela(texto: str) -> float | None:
    """'104,5' -> 104.5 ; '11.451.999' -> 11451999 ; 'R$ 1.490' -> 1490 (tela em português)."""
    limpo = "".join(ch for ch in texto if ch.isdigit() or ch in ".,-−")
    try:
        return float(limpo.replace(".", "").replace(",", ".").replace("−", "-"))
    except ValueError:
        return None


def br(v: float, casas: int) -> str:
    return f"{v:,.{casas}f}".replace(",", "@").replace(".", ",").replace("@", ".")


def verificar_tela(tela: dict, oficiais: dict, doc: dict, rel: Relatorio) -> None:
    """O que está na página contra a fonte: o valor marcado, o texto exibido e os números dos títulos."""
    print(f"== tela ({len(tela['itens'])} numeros marcados, {len(tela['titulos'])} titulos)")
    fator = {r["id"]: (1000 if r.get("unidade") == "mil pessoas" else 1) for r in doc["recortes"]}
    for it in tela["itens"]:
        onde = f"tela / {it['id']}"
        esperado = oficiais.get(it["id"])
        if esperado is None:
            rel.erro("tela", it["id"], RuntimeError("numero marcado na tela sem valor oficial correspondente"))
            continue
        rel.conferir(onde, "valor marcado", float(it["valor"]), esperado)
        # o texto exibido tem de ser o valor arredondado numa das formas usadas na página
        visto = _numero_da_tela(it["texto"])
        pessoas = esperado * fator.get(it["id"].split(".")[0], 1)
        formas = {round(pessoas / 1e6, 1), round(pessoas / 1e3), round(esperado), round(esperado, 1)}
        ok = visto is not None and any(abs(visto - f) < 1e-9 for f in formas)
        rel.itens.append({"onde": onde, "o_que": "texto exibido", "publicado": it["texto"], "esperado": sorted(formas), "ok": ok})
        if not ok:
            print(f"  DIVERGE {onde} | texto exibido {it['texto']!r} nao corresponde a {esperado}")

    # números calculados que aparecem nos títulos (não têm marca: são refeitos aqui a partir dos oficiais)
    o = oficiais
    cid = doc.get("_cidades") or {}
    esperados = {
        "sexo": br((o["sexo.mulheres"] - o["sexo.homens"]) / 1e6, 1),
        "idade": br(100 * (o["idade.0_14"] + o["idade.65_mais"]) / o["idade.15_64"], 0),
        "cor": br(round(100 * o["cor.parda"] / o["cor.base"], 2) + round(100 * o["cor.preta"] / o["cor.base"], 2), 1),
        "situacao": br(100 * o["situacao.urbana"] / o["situacao.base"], 1),
        "trabalho": br(100 * o["trabalho.ocupados"] / o["trabalho.base"], 1),
        "setor": br(100 * o["setor.servicos"] / o["setor.base"], 1),
        "renda": br(o["renda.P50"], 0),
        "escolaridade": br(100 * o["escolaridade.sem_fundamental"] / o["escolaridade.base"], 1),
        "internet": br(100 * o["internet.usaram"] / o["internet.base"], 1),
        "religiao": br(round(100 * o["religiao.catolica"] / o["religiao.base"], 2) + round(100 * o["religiao.evangelicas"] / o["religiao.base"], 2), 1),
        "populacao": br(o["populacao.base"] / 1e6, 1),
    }
    if cid:
        grandes = sum(c[6] for c in cid["cidades"] if c[6] >= doc["unidade_desenho"])
        esperados["cidades"] = br(100 * (1 - grandes / cid["populacao_total"]), 1)
    # números calculados que aparecem no texto corrido de cada seção
    pct = lambda rec, g: br(100 * o[f"{rec}.{g}"] / o[f"{rec}.base"], 1)
    no_texto = {
        "populacao": [br(round(o["populacao.base"] / doc["unidade_desenho"]), 0), br(o["populacao.estimativa"] / 1e6, 1)],
        "idade": [pct("idade", "0_14"), pct("idade", "65_mais")],
        "situacao": [br(o["situacao.rural"] / 1e6, 1)],
        "renda": [br(o["renda.P90"], 0), br(o["renda.P99"], 0)],
        "escolaridade": [pct("escolaridade", "superior")],
        "internet": [br(o["internet.nao_usaram"] * 1000 / 1e6, 1)],
        "religiao": [pct("religiao", "sem_religiao")],
    }
    if cid:
        no_texto["cidades"] = [f"{sum(1 for c in cid['cidades'] if c[6] >= doc['unidade_desenho'])} municípios",
                               f"{sum(1 for c in cid['cidades'] if c[6] >= 800000)} municípios"]
    textos = {t["passo"]: t.get("texto", "") for t in tela["titulos"]}
    for passo, numeros in no_texto.items():
        for numero in numeros:
            ok = numero in textos.get(passo, "")
            rel.itens.append({"onde": f"tela / texto de {passo}", "o_que": "numero calculado no texto", "publicado": textos.get(passo, "")[:160],
                              "esperado": numero, "ok": ok})
            if not ok:
                print(f"  DIVERGE texto de {passo}: esperava {numero!r}")
    titulos = {t["passo"]: t["h2"] for t in tela["titulos"]}
    for passo, numero in esperados.items():
        titulo = titulos.get(passo, "")
        ok = numero in titulo
        rel.itens.append({"onde": f"tela / titulo de {passo}", "o_que": "numero calculado no titulo", "publicado": titulo,
                          "esperado": numero, "ok": ok})
        if not ok:
            print(f"  DIVERGE titulo de {passo}: esperava {numero!r} em {titulo!r}")


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Verificacao externa dos dados da pagina Gente")
    p.add_argument("--dados", default="data")
    p.add_argument("--relatorio", default="docs/verificacao-gente.json")
    p.add_argument("--pontos", type=int, default=25, help="municipios na amostra de posicao")
    p.add_argument("--semente", type=int, default=2022)
    p.add_argument("--tela", help="arquivo gravado pelo servidor local com rbTelaGente() (ver o cabecalho)")
    a = p.parse_args(argv)
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    pasta = Path(a.dados) / "gente"
    rel = Relatorio()
    recortes = json.loads((pasta / "recortes.json").read_text(encoding="utf-8"))
    cidades = json.loads((pasta / "cidades.json").read_text(encoding="utf-8"))
    oficiais = verificar_recortes(recortes, rel)
    oficiais.update(verificar_cidades(cidades, rel, a.pontos, a.semente))
    if a.tela:
        recortes["_cidades"] = cidades
        tela = json.loads(Path(a.tela).read_text(encoding="utf-8"))
        verificar_tela(tela[0] if isinstance(tela, list) else tela, oficiais, recortes, rel)  # o servidor local grava uma lista

    total = len(rel.itens)
    print(f"\n{total - rel.falhas} de {total} conferencias passaram; {rel.falhas} falha(s); {len(rel.avisos)} aviso(s)")
    for aviso in rel.avisos:
        print("  AVISO", aviso)
    Path(a.relatorio).parent.mkdir(parents=True, exist_ok=True)
    Path(a.relatorio).write_text(json.dumps({
        "verificado_em": datetime.now(timezone.utc).replace(microsecond=0).isoformat(),
        "fonte_da_conferencia": V3, "conferencias": total, "falhas": rel.falhas, "avisos": rel.avisos,
        "itens": rel.itens}, ensure_ascii=False, indent=1) + "\n", encoding="utf-8")
    return 0 if rel.falhas == 0 and total > 0 else 1


if __name__ == "__main__":
    sys.exit(main())
