"""Servidor local para ver o site e conferir o que está na tela.

    .venv\\Scripts\\python tests\\servidor_local.py          ->  http://localhost:8765/site/

Serve a raiz do repositório (o site lê ../data) e aceita um único POST, em /__tela, que grava em
.cache/tela.json os valores oficiais exibidos pela página (window.rbTela()). Fluxo da verificação:

  1. abrir http://localhost:8765/site/ ;
  2. no console do navegador:
       await rbAbrirTudo(); await fetch("/__tela", {method: "POST", body: JSON.stringify(rbTela())})
  3. .venv\\Scripts\\python tests\\verify_sources.py --tela .cache\\tela.json --n 0

Só escuta em 127.0.0.1 e só grava naquele arquivo.
"""
import json
import sys
from functools import partial
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parent.parent
DESTINO = RAIZ / ".cache" / "tela.json"


class Manipulador(SimpleHTTPRequestHandler):
    def do_POST(self):
        if self.path != "/__tela":
            self.send_error(404)
            return
        try:
            itens = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))).decode("utf-8"))
            assert isinstance(itens, list) and len(itens) < 5000
        except (ValueError, AssertionError):
            self.send_error(400)
            return
        DESTINO.parent.mkdir(exist_ok=True)
        DESTINO.write_text(json.dumps(itens, ensure_ascii=False, indent=0), encoding="utf-8")
        self.send_response(200)
        self.send_header("Content-Type", "application/json")
        self.end_headers()
        self.wfile.write(json.dumps({"gravados": len(itens)}).encode())

    def end_headers(self):
        self.send_header("Cache-Control", "no-store")
        super().end_headers()


if __name__ == "__main__":
    porta = int(sys.argv[1]) if len(sys.argv) > 1 else 8765
    print(f"http://localhost:{porta}/site/")
    ThreadingHTTPServer(("127.0.0.1", porta), partial(Manipulador, directory=str(RAIZ))).serve_forever()
