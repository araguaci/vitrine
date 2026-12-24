#!/usr/bin/env python3
"""Verifica se um projeto está pronto para o GitHub Pages em usuario.github.io/<nome>/.

Uso:  python verificar-pages.py CAMINHO_DO_PROJETO
      python verificar-pages.py PASTA_COMPILADA --base /vitrine/NOME/

Só lê os arquivos: não altera nada e não mostra valores de segredos.
Sai com código 1 se houver algum item [CORRIGIR].
"""
import json
import os
import re
import sys
from pathlib import Path

IGNORAR = {".git", "node_modules", "dist", "build", "out", ".next", ".history", ".vscode",
           ".idea", "vendor", "__pycache__", "_site", ".vercel"}
CODIGO = {".html", ".htm", ".css", ".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"}
CHAVES_COMUNS = {"theme", "tema", "locale", "lang", "language", "idioma", "user", "usuario", "token",
                 "settings", "config", "prefs", "preferences", "data", "state", "favorites",
                 "favoritos", "history", "progress", "score", "mode", "dark", "darkmode", "volume"}
SEGREDOS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}"
    r"|\bsk-[A-Za-z0-9_-]{20,}|\bsk_live_\w{16,}|\bAKIA[0-9A-Z]{16}\b|\bAPP_USR-[\w-]{20,}"
    r"|(?i:(?:password|senha|passwd|secret|service_role)\s*[:=]\s*[\"'][^\"'\s]{8,}[\"'])")
ABSOLUTO = re.compile(
    r"""(?:\b(?:src|href|poster|action)\s*=\s*\{?["']|url\(\s*["']?|\bregister\(\s*["']|\bfetch\(\s*["']"""
    r"""|\bimport\(\s*["']|\bcaches\.match\(\s*["'])(/(?!/)[^"')\s]*)""")

# Arquivo citado em texto, como '/src/assets/foto.jpg' dentro de um objeto de dados.
ARQUIVO_ABS = re.compile(
    r"""["'`](/(?!/)[^"'`\s$]+\.(?:png|jpe?g|webp|avif|gif|svg|ico|mp3|ogg|wav|mp4|webm|pdf|json|woff2?|glb|gltf))["'`]""", re.I)
API = re.compile(r"""\bfetch\(\s*["'`]/(?:api|auth)/""")
PWA_CONFIG = re.compile(r"""\b(start_url|scope|id)\s*:\s*["']/["']""")

achados = []


def anotar(nivel, onde, texto):
    if (nivel, onde, texto) not in achados:
        achados.append((nivel, onde, texto))


def ler(p):
    try:
        return p.read_text(encoding="utf-8", errors="replace")
    except OSError:
        return ""


def existe_exato(raiz, alvo):
    """Compara maiúsculas e minúsculas, mesmo no Windows."""
    try:
        partes = Path(os.path.normpath(alvo)).relative_to(raiz).parts
    except ValueError:
        return True  # fora do projeto: não dá para conferir
    atual = raiz
    for parte in partes:
        try:
            if parte not in os.listdir(atual):
                return False
        except OSError:
            return False
        atual = atual / parte
    return True


def main():
    args = sys.argv[1:]
    base = None
    if len(args) == 3 and args[1] == "--base":
        base = "/" + args[2].strip("/") + "/"
        args = args[:1]
    if len(args) != 1 or not Path(args[0]).is_dir():
        print(__doc__)
        return 2
    raiz = Path(args[0]).resolve()

    pkg = {}
    if (raiz / "package.json").is_file():
        try:
            pkg = json.loads(ler(raiz / "package.json"))
        except ValueError:
            anotar("AVISO", "package.json", "não consegui ler como JSON")
    deps = {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}
    tipo = next((t for t in ("next", "astro", "vite") if t in deps), None)
    if not tipo:
        tipo = "jekyll" if (raiz / "_config.yml").is_file() else ("node" if pkg else "estático")

    total = 0
    php = []
    tem_index = False
    for pasta, dirs, nomes in os.walk(raiz):
        if ".history" in dirs:
            anotar("AVISO", ".history", "histórico do editor: não deixe ir para um repositório público")
        dirs[:] = [d for d in dirs if d not in IGNORAR]
        for nome in nomes:
            p = Path(pasta) / nome
            rel = p.relative_to(raiz).as_posix()
            ext = p.suffix.lower()
            tam = p.stat().st_size
            total += tam
            if tam > 100 * 1024 ** 2:
                anotar("CORRIGIR", rel, "passa de 100 MB: o GitHub recusa o push")
            if nome == ".env" or (nome.startswith(".env.") and not nome.endswith((".example", ".sample"))):
                anotar("CORRIGIR", rel, "arquivo .env: tire do Git e troque qualquer chave real que já foi publicada")
            if ext in {".pem", ".key", ".pfx", ".p12", ".sql", ".sqlite", ".bak"}:
                anotar("CORRIGIR", rel, "chave, banco ou backup: não publique")
            if ext == ".php":
                php.append(rel)
            manifesto = ext == ".webmanifest" or nome == "manifest.json"
            if tam > 5 * 1024 ** 2 or not (ext in CODIGO or manifesto or ext in {".json", ".yml", ".yaml"}):
                continue
            s = ler(p)
            if SEGREDOS.search(s):
                anotar("CORRIGIR", rel, "parece conter senha ou chave (valor não mostrado)")

            if manifesto:
                try:
                    m = json.loads(s)
                except ValueError:
                    anotar("CORRIGIR", rel, "manifesto não é um JSON válido")
                    continue
                if not isinstance(m, dict):
                    continue
                for campo in ("start_url", "scope"):
                    if str(m.get(campo, "")).startswith("/") and not (base and m[campo].startswith(base)):
                        anotar("CORRIGIR", rel, f'"{campo}" começa com "/": use "./"')
                if str(m.get("id", "")) and not str(m["id"]).strip("/").split("?")[0]:
                    anotar("AVISO", rel, '"id" aponta para a raiz: troque por "/<nome>/" no workflow, não no original')
                icones = [i.get("src", "") for i in m.get("icons", []) if isinstance(i, dict)]
                if any(i.startswith("/") and not (base and i.startswith(base)) for i in icones):
                    anotar("CORRIGIR", rel, 'ícones começam com "/": use "./"')
                continue
            if ext not in CODIGO:
                continue

            # Vite, Astro e Next reescrevem os caminhos do próprio HTML e CSS.
            reescrito = tipo in {"vite", "astro"} and ext in {".html", ".css"} and not rel.startswith("public/")
            for n, linha in enumerate(s.splitlines(), 1):
                if len(linha) > 5000:
                    continue  # minificado
                for a in ABSOLUTO.finditer(linha):
                    if reescrito and "register(" not in a.group(0):
                        continue
                    if base and a.group(1).startswith(base):
                        continue
                    anotar("CORRIGIR", f"{rel}:{n}", f'caminho absoluto "{a.group(1)[:60]}"')
            servidor = rel.split("/")[0] in {"server", "api", "netlify", "functions"} or nome.startswith("server.")
            if ext in {".js", ".mjs", ".jsx", ".ts", ".tsx", ".vue", ".svelte", ".astro"} and not servidor:
                for n, linha in enumerate(s.splitlines(), 1):
                    if len(linha) > 5000:
                        continue
                    for a in ARQUIVO_ABS.finditer(linha):
                        if base and a.group(1).startswith(base):
                            continue
                        anotar("CORRIGIR", f"{rel}:{n}", f'caminho absoluto "{a.group(1)[:60]}"')
                    if API.search(linha):
                        anotar("CORRIGIR", f"{rel}:{n}", "depende de servidor (/api ou /auth): não funciona no Pages")
                    if nome.startswith("vite.config") and PWA_CONFIG.search(linha):
                        anotar("CORRIGIR", f"{rel}:{n}", "PWA preso à raiz: use o caminho base")
            if "caches.delete" in s and not re.search(r"\.startsWith\(", s):
                anotar("CORRIGIR", rel, "apaga o cache de outros apps: filtre pelo prefixo do app")
            if re.search(r"""^\s*["']/(?!/)[^"']*["'],?\s*$""", s, re.M) and "addAll" in s:
                anotar("CORRIGIR", rel, 'lista de cache com caminhos "/...": use "./..."')
            for k in re.findall(r"""(?:local|session)Storage\.(?:get|set|remove)Item\(\s*["']([^"']+)""", s):
                if k.lower() in CHAVES_COMUNS:
                    anotar("CORRIGIR", rel, f'chave "{k}" é genérica: use um prefixo, como "meuapp_{k}"')
            if re.search(r"(?:local|session)Storage\.clear\(", s):
                anotar("CORRIGIR", rel, "storage.clear() apaga dados dos outros apps: remova chave por chave")
            if re.search(r"<BrowserRouter\s*>|createWebHistory\(\s*\)", s):
                anotar("CORRIGIR", rel, "rotas sem caminho base: use import.meta.env.BASE_URL")

            if ext in {".html", ".htm"}:
                if nome == "index.html" and p.parent == raiz:
                    tem_index = True
                    if 'rel="canonical"' not in s:
                        anotar("AVISO", rel, "sem canonical: aponte para o endereço principal, se houver outro")
                if re.search(r"""(?:og|twitter):image["'][^>]*content=["'](?!https?:)""", s):
                    anotar("CORRIGIR", rel, "imagem de prévia precisa do endereço completo (https://...)")
                if tipo == "estático":
                    for ref in re.findall(r"""\b(?:src|href)=["']([^"'#?]+)""", s):
                        if re.match(r"[a-z][a-z0-9+.-]*:|/|\{|\$", ref, re.I):
                            continue
                        if not existe_exato(raiz, p.parent / ref):
                            anotar("CORRIGIR", rel, f'"{ref}" não existe com esse nome exato (confira maiúsculas)')

    if tipo == "estático" and not tem_index:
        anotar("CORRIGIR", ".", "falta index.html na raiz")
    if php:
        anotar("AVISO", php[0], f"{len(php)} arquivo(s) PHP: o GitHub Pages não executa PHP")
    if total > 1024 ** 3:
        anotar("CORRIGIR", ".", "passa de 1 GB, o limite de um site no GitHub Pages")

    print(f"Projeto: {raiz.name} | tipo: {tipo} | {total / 1024 ** 2:.1f} MB\n")
    for nivel in ("CORRIGIR", "AVISO"):
        for n, onde, texto in achados:
            if n == nivel:
                print(f"[{nivel}] {onde}: {texto}")
    graves = sum(n == "CORRIGIR" for n, _, _ in achados)
    print(f"\n{graves} para corrigir, {len(achados) - graves} aviso(s).")
    return 1 if graves else 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    sys.exit(main())
