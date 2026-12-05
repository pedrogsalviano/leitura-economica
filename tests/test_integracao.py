"""Teste de integração: roda a coleta completa de verdade (rede), numa pasta temporária.

Fica desligado por padrão para não gastar a cota diária do BLS nem depender de rede nos testes
unitários. Para rodar:

    RIOBREMBO_INTEGRACAO=1 python -m pytest tests/test_integracao.py -v        (Linux/macOS)
    $env:RIOBREMBO_INTEGRACAO=1; python -m pytest tests/test_integracao.py -v  (PowerShell)
"""
import json
import os

import pytest

from pipeline import catalogo, executar

pytestmark = pytest.mark.skipif(not os.environ.get("RIOBREMBO_INTEGRACAO"),
                                reason="defina RIOBREMBO_INTEGRACAO=1 para rodar a coleta completa")
# situações que não indicam defeito do pipeline
ACEITAS = {"atualizada", "sem_novidade", "revisada", "sem_chave", "nao_publicado"}


def test_coleta_completa(tmp_path):
    r = executar.executar(tmp_path, completo=True)
    status = r["status"]
    ruins = {k: (v["situacao"], v.get("detalhe")) for k, v in status.items() if v["situacao"] not in ACEITAS}
    assert not ruins, f"series com problema: {ruins}"

    for spec in catalogo.SERIES:
        if status[spec["id"]]["situacao"] == "sem_chave":
            continue
        doc = json.loads((tmp_path / "series" / f"{spec['id']}.json").read_text(encoding="utf-8"))
        for campo in ("fonte", "codigo", "unidade", "frequencia", "data_referencia", "coletado_em", "observacoes"):
            assert doc.get(campo), f"{spec['id']} sem {campo}"
        datas = [o[0] for o in doc["observacoes"]]
        assert datas == sorted(set(datas)), f"{spec['id']}: datas fora de ordem"
        if not spec.get("historico") and not spec.get("derivada") and spec["conector"] != "fred":
            assert datas[0] < "2014-01-01", f"{spec['id']}: historico comeca em {datas[0]}, esperado 2013"

    latest = json.loads((tmp_path / "latest.json").read_text(encoding="utf-8"))
    assert all(c["disponivel"] for c in latest["indicadores"])
    assert (tmp_path / "curvas" / "br_di_b3.json").exists()
    assert (tmp_path / "status.json").exists() and (tmp_path / "calendario.json").exists()
