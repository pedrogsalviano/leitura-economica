"""Monitor de prazos: lê os JSON já publicados (sem acessar nenhuma fonte) e acusa o que passou do prazo.

    python -m pipeline.monitor                 # imprime o relatório; sai com código 1 se houver problema
    python -m pipeline.monitor --saida corpo.md

Verifica:
1. a coleta diária: `status.json` com mais de 30 horas significa que ela não rodou;
2. cada série: a divulgação seguinte já passou há mais de 30 horas e a série não mudou depois dela,
   ou o último dado é mais velho que o limite da frequência (`max_atraso_dias`) — a mesma regra do
   selo "dado defasado" do site;
3. séries cuja última coleta terminou em erro da fonte ou em rejeição pela validação;
4. a verificação externa: menos de 100% dos valores sorteados conferindo, ou verificação parada.

Roda num workflow próprio (.github/workflows/monitor.yml), em horário diferente da coleta: se a
coleta nem chegar a rodar, é este monitor que avisa.
"""
from __future__ import annotations

import argparse
import json
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

HORAS_COLETA = 30       # coleta diária às 09:25 UTC; mais que isso = uma coleta perdida
HORAS_TOLERANCIA = 30   # entre a divulgação oficial e a coleta seguinte
HORAS_VERIFICACAO = 54  # a verificação roda junto com a coleta; dois dias sem ela é problema
SITUACOES_RUINS = {"erro_fonte": "a fonte falhou na última coleta", "rejeitada": "dado novo rejeitado pela validação",
                   "sem_dados": "série sem dados"}


def _ler(caminho: Path):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return None


def _quando(iso: str) -> datetime:
    d = datetime.fromisoformat(iso)
    return d if d.tzinfo else d.replace(tzinfo=timezone.utc)


def em_pausa_anual(pausa: dict | None, data_referencia: str, hoje: date, ref: dict | None) -> bool:
    """A fonte pausa a série todo fim de ano (ex.: Focus da Selic do ano corrente, após o último Copom)?

    Só vale se o último dado é de `inicio` (MM-DD) em diante, se hoje não passou de `fim` (MM-DD do ano
    seguinte) e se a série de `referencia`, da mesma pesquisa, está em dia: se ela também parar, é falha."""
    if not pausa or not ref or not ref.get("data_referencia") or data_referencia[5:] < pausa["inicio"]:
        return False
    if hoje.isoformat() > f"{int(data_referencia[:4]) + 1}-{pausa['fim']}":
        return False
    return (hoje - date.fromisoformat(ref["data_referencia"])).days <= (ref.get("max_atraso_dias") or 100)


def defasagem(meta: dict, agora: datetime, por_id: dict | None = None) -> str | None:
    """Mesma regra de site/assets/nucleo.js (função defasagem). Devolve o motivo ou None.

    Série com `substituta` em dia não conta como defasada: a fonte parou de publicar aquele vértice.
    Série em `pausa_anual` também não."""
    if not meta.get("data_referencia"):
        return None
    pausa = meta.get("pausa_anual")
    if pausa and em_pausa_anual(pausa, meta["data_referencia"], agora.date(), (por_id or {}).get(pausa["referencia"])):
        return None
    if meta.get("proxima_divulgacao"):
        prox = _quando(meta["proxima_divulgacao"])
        atualizado = _quando(meta["atualizado_em"]) if meta.get("atualizado_em") else datetime.min.replace(tzinfo=timezone.utc)
        if agora - prox > timedelta(hours=HORAS_TOLERANCIA) and atualizado < prox:
            return f"a divulgação de {prox.astimezone(timezone(timedelta(hours=-3))):%d/%m/%Y} ainda não entrou"
    idade = (agora - _quando(meta["data_referencia"] + "T12:00:00+00:00")).days
    limite = meta.get("max_atraso_dias") or 100
    if idade > limite:
        sub = (por_id or {}).get(meta.get("substituta"))
        if sub and sub.get("data_referencia") and defasagem(sub, agora) is None:
            return None
        return f"último dado é de {meta['data_referencia']} ({idade} dias; limite {limite})"
    return None


def avaliar(dados: Path, agora: datetime | None = None) -> dict:
    agora = agora or datetime.now(timezone.utc)
    problemas: list[dict] = []
    status, catalogo, verif = _ler(dados / "status.json"), _ler(dados / "catalogo.json"), _ler(dados / "verificacao.json")

    if not status or not status.get("gerado_em"):
        problemas.append({"tipo": "coleta", "item": "status.json", "motivo": "arquivo ausente ou ilegível"})
        horas_coleta = None
    else:
        horas_coleta = (agora - _quando(status["gerado_em"])).total_seconds() / 3600
        if horas_coleta > HORAS_COLETA:
            problemas.append({"tipo": "coleta", "item": "coleta diária",
                              "motivo": f"última coleta há {horas_coleta:.0f} horas ({status['gerado_em']})"})
        for sid, reg in sorted(status.get("series", {}).items()):
            if reg.get("situacao") in SITUACOES_RUINS:
                problemas.append({"tipo": "serie", "item": sid, "motivo": f"{SITUACOES_RUINS[reg['situacao']]}: "
                                                                          f"{(reg.get('detalhe') or '')[:160]}"})

    series = (catalogo or {}).get("series", [])
    if not series:
        problemas.append({"tipo": "coleta", "item": "catalogo.json", "motivo": "arquivo ausente ou vazio"})
    por_id = {s["id"]: s for s in series}
    for meta in series:
        motivo = defasagem(meta, agora, por_id)
        if motivo:
            problemas.append({"tipo": "prazo", "item": meta["id"], "motivo": f"{motivo} — {meta.get('fonte')}"})

    if not verif:
        problemas.append({"tipo": "verificacao", "item": "verificacao.json", "motivo": "arquivo ausente"})
    else:
        if verif.get("conferem") != verif.get("total") or not verif.get("total"):
            problemas.append({"tipo": "verificacao", "item": "verificação externa",
                              "motivo": f"{verif.get('conferem')} de {verif.get('total')} valores conferem"})
        horas = (agora - _quando(verif["executado_em"])).total_seconds() / 3600
        if horas > HORAS_VERIFICACAO:
            problemas.append({"tipo": "verificacao", "item": "verificação externa", "motivo": f"não roda há {horas:.0f} horas"})

    return {"avaliado_em": agora.replace(microsecond=0).isoformat(), "n_series": len(series),
            "horas_desde_a_coleta": None if horas_coleta is None else round(horas_coleta, 1),
            "ok": not problemas, "problemas": problemas}


def em_markdown(r: dict) -> str:
    if r["ok"]:
        return f"Monitor de {r['avaliado_em']}: tudo dentro do prazo ({r['n_series']} séries)."
    linhas = [f"Monitor de {r['avaliado_em']}: **{len(r['problemas'])} problema(s)** em {r['n_series']} séries.", ""]
    rotulos = {"coleta": "Coleta", "prazo": "Dados fora do prazo", "serie": "Séries com falha", "verificacao": "Verificação externa"}
    for tipo, titulo in rotulos.items():
        grupo = [p for p in r["problemas"] if p["tipo"] == tipo]
        if grupo:
            linhas.append(f"**{titulo}**")
            linhas += [f"- `{p['item']}` — {p['motivo']}" for p in grupo]
            linhas.append("")
    return "\n".join(linhas)


def main(argv=None) -> int:
    p = argparse.ArgumentParser(description="Monitor de prazos do Rio Brembo")
    p.add_argument("--dados", default="data")
    p.add_argument("--saida", help="grava o relatório em Markdown neste arquivo")
    a = p.parse_args(argv)
    r = avaliar(Path(a.dados))
    texto = em_markdown(r)
    print(texto)
    if a.saida:
        Path(a.saida).write_text(texto + "\n", encoding="utf-8")
    return 0 if r["ok"] else 1


if __name__ == "__main__":
    sys.exit(main())
