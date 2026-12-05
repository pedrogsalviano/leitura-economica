"""Leitura e gravação dos JSON publicados em /data. Esquema documentado em docs/04-esquema.md."""
from __future__ import annotations

import json
import os
from pathlib import Path

VERSAO_ESQUEMA = "1.0"
CAMPOS_META = ("id", "nome", "pais", "secao", "unidade", "frequencia", "fonte", "codigo", "url", "licenca",
               "verificacao_nome")


def _gravar_atomico(caminho: Path, texto: str) -> None:
    """Grava em arquivo temporário e troca: um JSON nunca fica pela metade."""
    caminho.parent.mkdir(parents=True, exist_ok=True)
    tmp = caminho.with_name(caminho.name + ".tmp")
    tmp.write_text(texto, encoding="utf-8", newline="\n")
    os.replace(tmp, caminho)


def gravar_json(caminho: Path, objeto) -> None:
    _gravar_atomico(caminho, json.dumps(objeto, ensure_ascii=False, indent=1) + "\n")


def ler_json(caminho: Path, padrao=None):
    try:
        return json.loads(caminho.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return padrao


def caminho_serie(dados: Path, id_serie: str) -> Path:
    return dados / "series" / f"{id_serie}.json"


def ler_serie(dados: Path, id_serie: str) -> dict | None:
    return ler_json(caminho_serie(dados, id_serie))


def observacoes(doc: dict | None) -> list[tuple[str, float]]:
    return [(d, v) for d, v in (doc or {}).get("observacoes", [])]


def montar_serie(spec: dict, obs: list[tuple[str, float]], *, coletado_em: str, atualizado_em: str,
                 proxima_divulgacao: str | None) -> dict:
    doc = {"esquema": VERSAO_ESQUEMA}
    doc.update({c: spec.get(c) for c in CAMPOS_META})
    doc["derivada"] = bool(spec.get("derivada"))
    if spec.get("historico"):
        doc["historico"] = spec["historico"]
    doc.update({
        "data_referencia": obs[-1][0], "ultimo_valor": obs[-1][1],
        "valor_anterior": obs[-2][1] if len(obs) > 1 else None,
        "coletado_em": coletado_em, "atualizado_em": atualizado_em,
        "proxima_divulgacao": proxima_divulgacao, "n_observacoes": len(obs),
        "observacoes": [[d, v] for d, v in obs],
    })
    return doc


def gravar_serie(dados: Path, doc: dict) -> None:
    """Metadados indentados e uma observação por linha (diffs legíveis no git)."""
    meta = {k: v for k, v in doc.items() if k != "observacoes"}
    cabeca = json.dumps(meta, ensure_ascii=False, indent=1)[:-2]  # tira "\n}"
    linhas = ",\n".join("  " + json.dumps(o) for o in doc["observacoes"])
    _gravar_atomico(caminho_serie(dados, doc["id"]), f'{cabeca},\n "observacoes": [\n{linhas}\n ]\n}}\n')


def mesclar(antigas: list[tuple[str, float]], novas: list[tuple[str, float]]) -> list[tuple[str, float]]:
    """O que veio da fonte substitui o gravado na mesma data; o resto do histórico é preservado."""
    mapa = dict(antigas)
    mapa.update(dict(novas))
    return sorted(mapa.items())
