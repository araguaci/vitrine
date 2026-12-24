# Publicar projetos no GitHub Pages

Guia do labdev para colocar um projeto em `https://araguaci.github.io/NOME/`.
Processo validado em 23/12/2026 com o Mandala (HTML puro) e o Design Fundamentals (Vite + React).

Nos exemplos, troque `NOME` pelo nome exato do repositório e `ENDERECO-PRINCIPAL` pelo domínio oficial do app, como `design.artesdosul.com`.

## 1. O projeto serve?

Serve se roda inteiro no navegador. Não serve se depende de PHP, Node, banco de dados ou chave secreta em tempo de uso. Nesse caso, publique só uma demo com dados de exemplo.

| Situação | Caminho |
|---|---|
| Repositório público, HTML puro | Modelo A |
| Repositório público, Vite | Modelo B |
| Código privado ou só na hospedagem | Modelo C, no repositório `vitrine` |

No plano gratuito do GitHub, o Pages exige repositório público.

**Direitos autorais:** livro, artigo, tradução, foto ou música de outra pessoa só entra com autorização ou licença. Estar num repositório privado não autoriza publicar.

**Uso comercial:** o GitHub não permite usar o Pages para operar loja, SaaS ou o site de um negócio. Vitrine e demonstração de projetos podem. Produto à venda fica na Vercel ou na sua hospedagem.
Regras: https://docs.github.com/en/pages/getting-started-with-github-pages/github-pages-limits

**Antes de tornar um repositório público**, procure senhas também no histórico. Apagar o arquivo hoje não o remove dos commits antigos. Se uma chave real já foi publicada, troque a chave.

## 2. Passo a passo

1. **Verifique o projeto:**

   ```bash
   python verificar-pages.py D:\caminho\do\projeto
   ```

2. **Corrija** o que aparecer como `[CORRIGIR]` (seção 3).
3. **Crie** `.github/workflows/pages.yml` com o modelo A, B ou C (seção 4). Confira o nome do branch com `git branch --show-current`.
4. **Teste no computador**, já no subcaminho (seção 5).
5. **Ative o Pages:** no GitHub, **Settings → Pages → Source: GitHub Actions**. Faça isso antes do push.
6. **Publique:**

   ```bash
   git pull
   git status
   git add .github ARQUIVOS-ALTERADOS
   git commit -m "Publica no GitHub Pages"
   git push
   ```

7. **Acompanhe** na aba **Actions** até ficar verde.
8. **Confira no ar** (seção 6) e anote na tabela da seção 8.

Depois disso, cada push no branch publica sozinho.

## 3. Correções

Todos os apps em `araguaci.github.io` dividem o mesmo domínio, e portanto o mesmo cache e o mesmo `localStorage`. É a causa da maioria dos ajustes.

### Caminhos

O app não fica mais na raiz, então `/app.js` dá 404.

| Onde | Antes | Depois |
|---|---|---|
| HTML puro | `src="/app.js"` | `src="./app.js"` |
| React com Vite | `src="/capa.jpg"` | ``src={`${import.meta.env.BASE_URL}capa.jpg`}`` |
| `index.html` do Vite, em script | `register('/sw.js')` | `register('%BASE_URL%sw.js')` |
| React Router | `<BrowserRouter>` | `<BrowserRouter basename={import.meta.env.BASE_URL}>` |
| Vue Router | `createWebHistory()` | `createWebHistory(import.meta.env.BASE_URL)` |

Essas formas funcionam nos dois endereços, o oficial e o do GitHub.

**Apps criados no Google AI Studio** (Forja, Lapidarium, Viking e parecidos):

- Imagem citada como texto, por exemplo em `src/data/`, não é reescrita pelo Vite. Troque `'/src/assets/images/foto.jpg'` por `` `${import.meta.env.BASE_URL}src/assets/images/foto.jpg` ``. Mantenha no `vite.config.ts` o plugin `copy-unbundled-src-assets`, que leva essas imagens para o `dist`.
- Se houver `VitePWA`, apague `id`, `start_url` e `scope` do manifesto, porque o plugin usa o `--base` no lugar deles, e deixe os ícones sem a barra inicial: `src: 'pwa-192x192.png'`. No site oficial o resultado é o mesmo.
- Se houver `server.ts` com rotas `/api`, essas funções não existem no Pages. Publique uma versão de demonstração sem elas.
- Nunca coloque `GEMINI_API_KEY` em `define` no `vite.config.ts` nem em variável `VITE_`: a chave iria parar no código público.

O GitHub diferencia maiúsculas de minúsculas e o Windows não. `Logo.png` chamado como `logo.png` funciona no seu computador e quebra no ar.

### Service worker (`sw.js`)

Use um prefixo próprio no nome do cache e apague só o que tiver esse prefixo. Sem isso, um app apaga o cache dos outros.

```js
const CACHE = 'NOME-v1'; // aumente a versão quando mudar os arquivos

self.addEventListener('activate', (event) => {
  event.waitUntil(
    caches.keys().then((keys) => Promise.all(
      keys
        .filter((k) => k.startsWith('NOME-') && k !== CACHE)
        .map((k) => caches.delete(k))
    ))
  );
});
```

Na lista de arquivos do cache, use `./index.html`, não `/index.html`.

### Manifesto do PWA

- `start_url` e `scope`: `"./"`.
- Ícones e atalhos: começando com `./`.
- `id`: se existir e apontar para a raiz (`"/"` ou `"/?..."`), troque por `/NOME/` só na cópia do GitHub, pelo workflow. Mudar no original faz o navegador tratar o app já instalado como outro.

### `localStorage`

Troque chaves genéricas (`theme`, `locale`, `user`) por chaves com prefixo (`meuapp_theme`) e não use `localStorage.clear()`. Quem já usa o app perde essa preferência uma vez. Se a chave guarda algo importante, como progresso, copie o valor antigo para a nova.

### Google e redes sociais

- `canonical` apontando para o endereço oficial, para a cópia não competir com ele:

  ```html
  <link rel="canonical" href="https://ENDERECO-PRINCIPAL/" />
  ```

  Em HTML de uma página só, pode ficar no código. Em app com rotas, deixe para o workflow (modelo B), senão todas as páginas do site oficial apontam para a inicial.
- `og:image` e `twitter:image` com o endereço completo, começando com `https://`.

## 4. Modelos de workflow

Salve como `.github/workflows/pages.yml`. Ajuste `branches` se o seu for `master`.

### Modelo A: HTML puro

Na etapa "Montar o site", liste só o que o navegador usa. Deixe de fora PHP, README e scripts.

```yaml
name: Publicar no GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v7

      - name: Montar o site
        run: |
          mkdir -p _site
          cp index.html _site/
          cp -r assets _site/
          # Só se o manifesto tiver um "id" na raiz:
          # sed -i 's|"id": "/"|"id": "/NOME/"|' _site/manifest.webmanifest

      - uses: actions/upload-pages-artifact@v5
        with:
          path: _site

      - id: deployment
        uses: actions/deploy-pages@v5
```

### Modelo B: Vite (React, Vue, Svelte)

Troque `NOME`, `ENDERECO-PRINCIPAL`, a lista de rotas e a pasta de saída (`dist` é o padrão do Vite; no Design Fundamentals é `dist/spa`).

```yaml
name: Publicar no GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v7

      - uses: actions/setup-node@v7
        with:
          node-version: 22

      # Com npm: troque as três linhas por "npm ci" e "npx vite build --base=/NOME/".
      # "corepack" usa a versão do campo "packageManager" do package.json.
      - run: corepack enable
      - run: pnpm install --frozen-lockfile
      - run: pnpm exec vite build --base=/NOME/

      - name: Preparar para o GitHub Pages
        working-directory: dist
        run: |
          sed -i 's|</title>|</title><link rel="canonical" href="https://ENDERECO-PRINCIPAL/" />|' index.html
          grep -q 'rel="canonical"' index.html
          # Uma cópia por rota evita o 404 ao recarregar. Mantenha o 404 na lista.
          for rota in sobre contato 404; do
            cp index.html "$rota.html"
          done

      - uses: actions/upload-pages-artifact@v5
        with:
          path: dist

      - id: deployment
        uses: actions/deploy-pages@v5
```

Rota com barra, como `/blog/post`, precisa da pasta antes: `mkdir -p blog && cp index.html blog/post.html`.

### Modelo C: repositório `vitrine`, só com arquivos compilados

O código-fonte continua privado. O endereço fica `araguaci.github.io/vitrine/NOME/`.

```text
vitrine/
├── apps.json          nomes e textos dos apps
├── modelo.html        desenho da página inicial
├── publicar.py        compila um app e refaz a página inicial
├── testar.py          abre a vitrine no computador
├── verificar-pages.py
└── site/              o que vai ao ar (não edite o index.html aqui)
```

1. Confira se o app está no `apps.json`. Se não estiver, acrescente.
2. Na pasta `vitrine`, rode `python publicar.py NOME CAMINHO_DO_PROJETO`. O projeto original não é alterado.
3. Rode `python testar.py` e abra `http://localhost:8080/vitrine/NOME/`.
4. Salve uma captura da tela em `site/capas/NOME.jpg` e rode `python publicar.py --indice`.
5. Faça commit e push na `vitrine`.

O script troca os caminhos na cópia compilada, então as correções de imagem do AI Studio (seção 3) só são necessárias se você publicar pelo modelo B.

O código compilado é público e pode ser lido por qualquer pessoa. O script para se achar uma chave conhecida, mas não reconhece todas: nunca coloque chave secreta no frontend.

```yaml
name: Publicar no GitHub Pages

on:
  push:
    branches: [main]
  workflow_dispatch:

permissions:
  contents: read
  pages: write
  id-token: write

concurrency:
  group: pages
  cancel-in-progress: false

jobs:
  deploy:
    runs-on: ubuntu-latest
    environment:
      name: github-pages
      url: ${{ steps.deployment.outputs.page_url }}
    steps:
      - uses: actions/checkout@v7

      - uses: actions/upload-pages-artifact@v5
        with:
          path: site

      - id: deployment
        uses: actions/deploy-pages@v5
```

## 5. Teste no computador

Abrir na raiz do `localhost` esconde os erros de caminho. Teste sempre com o subcaminho.

**HTML puro:** a pasta do projeto precisa ter o mesmo nome do repositório. Rode na pasta que a contém e abra `http://localhost:8080/NOME/`:

```bash
python -m http.server 8080
```

**Vite:** abra o endereço que aparecer no terminal, já com `/NOME/`:

```bash
pnpm exec vite build --base=/NOME/
pnpm exec vite preview --base=/NOME/
```

Abra as ferramentas do navegador (F12) e confira se não há 404 na aba **Network** nem erro no **Console**.

## 6. Conferência no ar

- [ ] A página inicial abre completa, com imagens e ícones.
- [ ] Nenhum 404 na aba Network.
- [ ] Cada rota abre pelo link direto e ao recarregar.
- [ ] O menu troca de tela sem sair de `/NOME/`.
- [ ] Em **Application → Service Workers**, o app está ativo.
- [ ] Em **Application → Cache Storage**, os caches dos outros apps continuam lá.
- [ ] Com **Offline** marcado na aba Network, o app abre depois da segunda visita.
- [ ] No celular, a tela não corta nem transborda.
- [ ] O site oficial continua funcionando, se publica a partir do mesmo branch.

## 7. Problemas comuns

| Sintoma | Causa provável | Solução |
|---|---|---|
| Deploy falha com erro de Pages não encontrado | Pages não foi ativado | Ative em Settings e rode de novo na aba Actions |
| O workflow não aparece em Actions | Branch errado no `pages.yml` | Ajuste `branches` |
| Tela em branco | JS com caminho errado | Confira o `--base` e a barra no fim |
| 404 só ao recarregar | Falta a cópia da rota | Inclua a rota na lista do modelo B |
| Imagem some só no ar | Maiúscula ou minúscula diferente | Iguale o nome do arquivo e o do código |
| A versão antiga insiste | Cache do service worker | Aumente a versão do cache e recarregue duas vezes |
| `pnpm install` falha por lockfile | `package.json` mudou sem atualizar o lock | Rode `pnpm install` local e faça commit do lock |
| `patch does not apply` no Windows | Quebra de linha | `git apply --ignore-whitespace arquivo.patch` |

**Para desfazer uma publicação ruim:** `git revert HEAD` e `git push`. **Para tirar do ar:** Settings → Pages → Unpublish site.

**Limites do Pages:** site de até 1 GB e cerca de 100 GB de tráfego por mês, com até 10 minutos por deploy. O GitHub recusa arquivos acima de 100 MB.

## 8. Controle dos projetos

| # | Projeto | Modelo | Endereço | Situação |
|---|---|---|---|---|
| 1 | Mandala | A | `/mandala/` | No ar em 23/12/2026 |
| 2 | Design Fundamentals | B | `/design-fundamentals/` | No ar em 23/12/2026 |
| 3 | Miaudia | C | `/vitrine/miaudia/` | Falta compilar |
| 4 | IsometricCraft | C | `/vitrine/isometric/` | Falta localizar o código |
| 5 | ColorBook | C | `/vitrine/colorbook/` | Falta localizar o código |
| 6 | AudioViz 3D | C | `/vitrine/audioviz/` | Falta localizar o código |
| 7 | GlitchLab | C | `/vitrine/glitchlab/` | Falta localizar o código |
| 8 | Polygonize 3D | C | `/vitrine/polygonize/` | Falta localizar o código |
| 9 | DevStudio | C | `/vitrine/dev/` | Falta localizar o código |
| 10 | Kaizen | C | `/vitrine/kaizen/` | Falta localizar o código |
| 11 | Terra Earth Gaia | A | `/earth-rainbow-bridge/` | No ar em 23/12/2026 |
| 12 | Sabedoria Viking | C | `/vitrine/viking-wisdom/` | Falta compilar |
| 13 | Lapidarium Angelicum | C | `/vitrine/lapidarium-angelicum/` | Falta compilar |
| 14 | A Forja do Propósito | C | `/vitrine/forja/` | Falta compilar |
| 15 | Sovereign Nations | C | `/vitrine/sovereign-nations/` | Falta compilar |
| 16 | Theme Studio | C | `/vitrine/theme-studio/` | Precisa de versão demo, sem servidor |
| 17 | ChromaCraft | C | `/vitrine/cromacraft/` | Precisa de versão demo, sem servidor |
| 18 | Marco Aurélio | C | `/vitrine/marco-aurelio/` | Parado: falta autorização do ensaio |
| 19 | Arquétipos | | | Parado: não publicar a pasta `fontes/` |
| 20 | | | | |
