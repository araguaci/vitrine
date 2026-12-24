#!/usr/bin/env python3
"""Abre a vitrine em http://localhost:8080/vitrine/, com o mesmo caminho do GitHub Pages."""
import http.server
from pathlib import Path

SITE = Path(__file__).resolve().parent / "site"
BASE = "/vitrine"


class Pagina(http.server.SimpleHTTPRequestHandler):
    def __init__(self, *args, **kwargs):
        super().__init__(*args, directory=str(SITE), **kwargs)

    def do_GET(self):
        if self.path in ("/", BASE):
            self.send_response(302)
            self.send_header("Location", BASE + "/")
            self.end_headers()
        elif self.path.startswith(BASE + "/"):
            super().do_GET()
        else:
            self.send_error(404)  # caminho fora de /vitrine/: quebraria no ar

    def translate_path(self, path):
        return super().translate_path(path[len(BASE):] if path.startswith(BASE + "/") else path)


# No Windows, o registro pode associar .js a um tipo errado e deixar a tela em branco.
Pagina.extensions_map = {**Pagina.extensions_map, ".js": "text/javascript", ".mjs": "text/javascript",
                         ".css": "text/css", ".svg": "image/svg+xml", ".webmanifest": "application/manifest+json"}

if __name__ == "__main__":
    with http.server.ThreadingHTTPServer(("127.0.0.1", 8080), Pagina) as servidor:
        print(f"Abra http://localhost:8080{BASE}/ (Ctrl+C para parar)")
        try:
            servidor.serve_forever()
        except KeyboardInterrupt:
            pass
