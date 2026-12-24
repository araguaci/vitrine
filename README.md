# Vitrine

Demonstrações dos projetos da Artes do Sul: https://araguaci.github.io/vitrine/

Este repositório guarda só as versões compiladas.

```bash
python publicar.py NOME CAMINHO_DO_PROJETO   # compila e publica um app
python testar.py                             # abre em http://localhost:8080/vitrine/
python publicar.py --indice                  # refaz a página inicial
```

Os nomes e textos ficam em `apps.json`. As capas, em `site/capas/NOME.jpg`. O `site/index.html` é gerado: para mudar o desenho, edite o `modelo.html`.
