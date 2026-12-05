import json
import sys
from pathlib import Path

import pytest

RAIZ = Path(__file__).resolve().parent.parent
if str(RAIZ) not in sys.path:
    sys.path.insert(0, str(RAIZ))


class HttpFalso:
    """Substitui connectors.base.Http: devolve respostas gravadas, por trecho da URL."""

    def __init__(self, respostas: dict):
        self.respostas = respostas
        self.pedidos = []
        self.chamadas = 0

    def bytes(self, url, **kw):
        self.chamadas += 1
        self.pedidos.append((url, kw))
        chave_extra = str(kw.get("params") or "") + str(kw.get("dados") or "") + str(kw.get("json") or "")
        for trecho, corpo in self.respostas.items():
            if trecho in url or trecho in chave_extra:
                if isinstance(corpo, Exception):
                    raise corpo
                if callable(corpo):
                    corpo = corpo(url, kw)
                if isinstance(corpo, (dict, list)):
                    corpo = json.dumps(corpo).encode()
                return corpo.encode("utf-8") if isinstance(corpo, str) else corpo
        raise AssertionError(f"pedido inesperado no teste: {url} {kw}")

    def texto(self, url, *, codificacao="utf-8", **kw):
        return self.bytes(url, **kw).decode(codificacao)

    def json(self, url, **kw):
        return json.loads(self.bytes(url, **kw).decode("utf-8-sig"))


@pytest.fixture
def http_falso():
    return HttpFalso
