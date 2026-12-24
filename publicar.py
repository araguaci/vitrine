#!/usr/bin/env python3
"""Compila um app Vite e coloca a cópia pública na vitrine.

Uso (na pasta deste repositório):
  python publicar.py NOME CAMINHO_DO_PROJETO   compila e publica um app
  python publicar.py --indice                  só refaz a página inicial

NOME precisa existir no apps.json. O código original não é alterado:
os ajustes são feitos só nos arquivos compilados, em site/NOME/.
"""
import html
import json
import os
import re
import shutil
import subprocess
import sys
from pathlib import Path

AQUI = Path(__file__).resolve().parent
SITE = AQUI / "site"
REPO = "vitrine"
USUARIO = "araguaci"
TEXTO = {".html", ".js", ".mjs", ".css", ".json", ".webmanifest", ".svg"}
SEGREDOS = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----|\bgh[pousr]_[A-Za-z0-9]{30,}|\bgithub_pat_\w{30,}"
    r"|\bsk-[A-Za-z0-9_-]{20,}|\bsk_live_\w{16,}|\bAKIA[0-9A-Z]{16}\b|\bAIza[0-9A-Za-z_-]{35}"
    r"|\bAPP_USR-[\w-]{20,}")


def parar(msg):
    sys.exit(f"\nPAREI: {msg}\nNada foi publicado.")


def rodar(cmd, pasta, tolerar=False):
    print("\n>", " ".join(cmd))
    exe = shutil.which(cmd[0])  # no Windows, encontra npm.cmd, pnpm.cmd...
    if not exe:
        parar(f"não encontrei o programa {cmd[0]}. Instale e tente de novo.")
    ok = subprocess.run([exe, *cmd[1:]], cwd=pasta).returncode == 0
    if not ok and not tolerar:
        parar("o comando acima falhou. Veja a mensagem de erro.")
    return ok


def ler_apps():
    return json.loads((AQUI / "apps.json").read_text(encoding="utf-8"))


def ajustar_caminhos(dist, base):
    """Põe o caminho base em "/arquivo" quando o arquivo existe na pasta compilada."""
    existentes = {p.relative_to(dist).as_posix() for p in dist.rglob("*") if p.is_file()}
    padrao = re.compile(r"""(["'`(])/([^"'`()\s\\?#$]+)(?=["'`)?#])""")
    total = 0

    def trocar(m):
        nonlocal total
        if m.group(2) not in existentes:
            return m.group(0)
        total += 1
        return f"{m.group(1)}{base}{m.group(2)}"

    for p in dist.rglob("*"):
        if p.is_file() and p.suffix.lower() in TEXTO:
            antes = p.read_bytes().decode("utf-8", errors="surrogateescape")
            depois = padrao.sub(trocar, antes)
            if depois != antes:
                p.write_bytes(depois.encode("utf-8", errors="surrogateescape"))
    return total


def publicar(nome, projeto):
    app = next((a for a in ler_apps() if a.get("nome") == nome), None)
    if not app:
        parar(f'"{nome}" não está no apps.json.')
    if app.get("url"):
        parar(f'"{nome}" tem repositório próprio e já é publicado por lá.')
    if not re.fullmatch(r"[a-z0-9][a-z0-9-]*", nome) or nome == "capas":
        parar("use só letras minúsculas, números e hífen no nome.")
    projeto = Path(projeto).resolve()
    if not (projeto / "package.json").is_file():
        parar(f"não há package.json em {projeto}")
    pkg = json.loads((projeto / "package.json").read_text(encoding="utf-8"))
    if "vite" not in {**(pkg.get("dependencies") or {}), **(pkg.get("devDependencies") or {})}:
        parar("este script só compila projetos Vite.")

    pnpm = (projeto / "pnpm-lock.yaml").is_file()
    # Projetos do AI Studio pedem um esbuild antigo, só para o servidor, e o npm recusa.
    # --force aceita essa diferença e ainda instala as dependências indiretas (react-is, por exemplo).
    if pnpm:
        instalar = ["pnpm", "install", "--frozen-lockfile"]
    elif (projeto / "package-lock.json").is_file():
        instalar = ["npm", "ci", "--force"]
    else:
        instalar = ["npm", "install", "--no-package-lock", "--force"]
    # Confere o Vite, e não só a pasta: uma instalação interrompida deixa node_modules pela metade.
    instalou = not (projeto / "node_modules" / "vite" / "package.json").is_file()
    if instalou:
        rodar(instalar, projeto)

    base = f"/{REPO}/{nome}/"
    saida = projeto / app.get("saida", "dist")
    if saida == projeto or projeto not in saida.parents:
        parar('"saida", no apps.json, precisa ser uma pasta dentro do projeto.')
    # No Git Bash, MSYS_NO_PATHCONV evita que /vitrine/... vire um caminho do Windows.
    os.environ["MSYS_NO_PATHCONV"] = "1"
    compilar = (["pnpm", "exec"] if pnpm else ["npx", "--no-install"]) + ["vite", "build", f"--base={base}"]
    if not rodar(compilar, projeto, tolerar=not instalou):
        print("\nO build falhou. Vou completar as dependências e tentar mais uma vez.")
        rodar(instalar, projeto)
        rodar(compilar, projeto)
    if not (saida / "index.html").is_file():
        parar(f'não encontrei {saida / "index.html"}. Ajuste "saida" no apps.json.')

    tmp = AQUI / ".tmp" / nome
    shutil.rmtree(tmp, ignore_errors=True)
    shutil.copytree(saida, tmp, ignore=shutil.ignore_patterns("*.map", ".env*", ".git*", "server.js", "server.cjs"))
    for p in tmp.rglob("*"):
        if p.is_file() and p.suffix.lower() in TEXTO and SEGREDOS.search(p.read_text(encoding="utf-8", errors="replace")):
            parar(f"{p.relative_to(tmp)} parece conter uma chave secreta. Tire a chave do frontend e troque-a.")

    n = ajustar_caminhos(tmp, base)
    pagina = tmp / "index.html"
    s = pagina.read_text(encoding="utf-8")
    if app.get("oficial") and 'rel="canonical"' not in s:
        link = f'<link rel="canonical" href="{html.escape(app["oficial"], quote=True)}">'
        s = s.replace("</head>", f"{link}</head>", 1)
    if re.search(r'"id"\s*:\s*"/"', s):
        print("Aviso: confira o id do PWA.")
    pagina.write_text(s, encoding="utf-8")

    destino = SITE / nome
    if destino.exists():
        shutil.rmtree(destino)
    shutil.move(str(tmp), str(destino))
    shutil.rmtree(AQUI / ".tmp", ignore_errors=True)
    print(f"\n{n} caminho(s) ajustado(s) na cópia pública.\n")
    subprocess.run([sys.executable, str(AQUI / "verificar-pages.py"), str(destino), "--base", base])
    indice()
    if not (SITE / "capas" / f"{nome}.jpg").is_file():
        print(f"Falta a capa: salve uma captura da tela em site/capas/{nome}.jpg e rode --indice.")
    print(f"\nTeste antes do push:\n  python testar.py\n  http://localhost:8080{base}")


def indice():
    cartoes = []
    for a in ler_apps():
        nome = a["nome"]
        if a.get("url"):
            url = a["url"]
        elif (SITE / nome / "index.html").is_file():
            url = f"./{nome}/"
        else:
            continue  # ainda não publicado
        titulo = html.escape(a["titulo"])
        if (SITE / "capas" / f"{nome}.jpg").is_file():
            capa = f'<img src="./capas/{nome}.jpg" alt="" width="884" height="629" loading="lazy">'
        else:
            capa = f'<span class="sem-capa" aria-hidden="true">{titulo[0]}</span>'
        cartoes.append(
            f'      <li><a href="{html.escape(url, quote=True)}">\n'
            f'        <span class="capa">{capa}</span>\n'
            f'        <span class="texto"><strong>{titulo}</strong>\n'
            f'        <span>{html.escape(a["descricao"])}</span>\n'
            f'        <em>Abrir</em></span>\n      </a></li>')
    modelo = (AQUI / "modelo.html").read_text(encoding="utf-8")
    SITE.mkdir(exist_ok=True)
    (SITE / "index.html").write_text(modelo.replace("<!--APPS-->", "\n".join(cartoes)), encoding="utf-8")
    print(f"Página inicial refeita com {len(cartoes)} app(s).")


if __name__ == "__main__":
    for fluxo in (sys.stdout, sys.stderr):
        if hasattr(fluxo, "reconfigure"):
            fluxo.reconfigure(encoding="utf-8", line_buffering=True)
    if sys.argv[1:] == ["--indice"]:
        indice()
    elif len(sys.argv) == 3 and not sys.argv[1].startswith("-"):
        publicar(sys.argv[1], sys.argv[2])
    else:
        sys.exit(__doc__)
