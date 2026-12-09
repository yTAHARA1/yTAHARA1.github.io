# Redesign do portfólio — Plano de implementação

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:executing-plans (escolhido pelo Emilio) para implementar este plano tarefa por tarefa. Os passos usam checkbox (`- [ ]`).

**Goal:** Hero legível na hora (inclusive sem JS), "Entrar" fora do menu com acesso pelo Q&A, Firebase adiado, design system e acessibilidade alinhados — sem tocar em cases, certificados e textos.

**Architecture:** Site estático (GitHub Pages + Jekyll padrão). `index.html` + `styles.css` + `script.js` (UI sem Firebase) + `app.js` (módulo com toda a lógica Firebase, passa a ser importado sob demanda pelo `script.js`). Verificação com Playwright (Python) contra `python -m http.server`.

**Tech Stack:** HTML/CSS/JS puro, Firebase JS SDK 12.17.1 (gstatic), Python 3.15 + Playwright, Lighthouse 13.7.

**Spec:** `docs/superpowers/specs/2026-12-09-portfolio-redesign-design.md`

## Global Constraints

- Design system travado (cores, fontes, raio, transição, componentes-assinatura) — só alinhar usos aos tokens do `:root`, nunca mudar valores.
- Não alterar texto, ordem, dados nem aparência dos cards de cases/certificados; não alterar textos do site (exceto faixa do Q&A e aviso de privacidade, textos fixos abaixo).
- Sem `<script>` inline (CSP). Sem build. Nenhuma dependência nova no site.
- Ao mudar um asset, incrementar o `?v=` da referência (`styles.css?v=15` → `16`, `script.js?v=5` → `6`, `app.js?v=13` → `14`).
- Uma tarefa por commit, na branch `redesign/portfolio`, em worktree. Sem push/merge na `main`.
- Evidência de cada tarefa visual: screenshots 1440 e 375 em `docs/superpowers/evidence/task-N/`.
- Textos fixos:
  - Faixa: título `Tem uma pergunta sobre infraestrutura, Python ou carreira?`, linha `Entre e envie.`, botão `Entrar / Cadastrar`; com sessão, botão `Ir para o Q&A`.
  - Privacidade: `Seu nome e e-mail são usados só para sua conta e suas perguntas. Para excluir seus dados, escreva para emilio.tahara01@gmail.com.`

## Review Focus

1. Visitante que já tinha sessão volta ao site: Blog Q&A/Sair devem aparecer sozinhos depois do carregamento adiado (sem clicar em nada). → `check_session_restore_hook` (Task 4).
2. Link direto `https://…/#login` (ou `#perguntas`, `#admin`) deve carregar o Firebase na hora e abrir a seção. → `check_hash_login` (Task 3).
3. Clique em "Entrar / Cadastrar" antes do Firebase carregar não pode ser perdido. → `check_cta_opens_login` com clique em < 300 ms (Task 4).
4. Menu mobile tem que funcionar antes do `app.js` carregar. → `check_mobile_menu_early` (Task 4).
5. Esc ainda fecha login/admin/Q&A e o menu mobile, e não há mais nenhum Esc ligado ao efeito de digitação. → `check_esc_closes_login` (Task 3).

---

## Arquivos

| Arquivo | Responsabilidade | Tarefas |
|---|---|---|
| `index.html` | Marcação; remove `#nav-login`, botão Pular e `.reveal` do hero/header; adiciona faixa `#participe`, aviso `#auth-privacy`, preload de fonte | 2, 3, 5, 6 |
| `styles.css` | Animação dos logs, fallback sem JS, faixa, foco, contraste, mobile, tokens | 2, 3, 6, 7, 8 |
| `script.js` | UI sem Firebase + carregador `loadApp()`; recebe o menu mobile e o header do `app.js` | 2, 3, 4 |
| `app.js` | Lógica Firebase; expõe `window.portfolioApp` | 3, 4 |
| `_config.yml` (novo) | `exclude` do Jekyll | 1 |
| `tests/e2e/site_checks.py` (novo) | Checagens Playwright nomeadas | 2–8 |
| `tests/e2e/capture.py` (novo) | Screenshots 1440/375 (com e sem JS) + erros de console | 2–8 |

### Harness (criado na Task 2, usado depois)

- Servidor: `python -m http.server 8000` na raiz do worktree (em background).
- `python tests/e2e/site_checks.py [--base http://localhost:8000] [nomes...]` — sem nomes roda todas; imprime `PASS/FAIL nome: motivo`; sai com código ≠ 0 se alguma falhar. Cada checagem é `def check_<nome>(browser, base) -> None` que lança `AssertionError`, registrada num dicionário `CHECKS`.
- `python tests/e2e/capture.py --base URL --out DIR` — gera `1440.png`, `375.png`, `1440-nojs.png`, `375-nojs.png`, `375-full.png` e `console.txt`.

---

### Task 0: Worktree e documentos

- [ ] Usar `superpowers:using-git-worktrees` para criar a branch `redesign/portfolio` a partir da `main`.
- [ ] Commit do spec e deste plano: `git commit -m "docs: spec e plano do redesign do portfólio"`.
- [ ] Rodar `capture.py` (após criá-lo na Task 2, passo 1) contra a `main` local e salvar em `docs/superpowers/evidence/baseline-local/`; rodar `lighthouse http://localhost:8000/ --quiet --output=json` (mobile e `--preset=desktop`) e guardar os JSONs na mesma pasta. É o "antes" local.

### Task 1: Exposição e higiene (risco)

**Files:** Delete `teste` · Create `_config.yml` · Modify `.gitignore:7-8`

- [ ] `git rm teste`.
- [ ] `_config.yml` com `exclude: [firestore.rules, firebase.json, package.json, pnpm-lock.yaml, pnpm-workspace.yaml, SECURITY.md, tests, docs, node_modules]`. **Não** excluir `firebase-config.js`, `security-utils.js`, `ui-dialog.js`, `fonts`, imagens, PDF.
- [ ] `.gitignore`: remover as linhas `firebase-config.js` e `firestore.rules`.
- [ ] Verificar: `git ls-files teste` vazio; `python -c "import re,sys; t=open('_config.yml').read(); [sys.exit(f'falta {x}') for x in ['firestore.rules','package.json','SECURITY.md','tests','docs'] if x not in t]; sys.exit('firebase-config excluído!') if 'firebase-config' in t else print('ok')"` → `ok`.
- [ ] Commit: `chore: remove arquivo vazio e exclui arquivos internos da publicação`.
- **Pronto quando:** o check acima imprime `ok`. (Confirmação de 404 no site real fica para depois do deploy autorizado: `firestore.rules`, `package.json`, `SECURITY.md`, `teste`.)

### Task 2: Hero legível na hora (problema 1)

**Files:** Modify `index.html:80,101,113-120,138-139` · `styles.css` (bloco `.reveal` ~549, `.terminal-cursor` ~1328, `.btn-skip` ~1343, reduced-motion ~2118) · `script.js:45-152` · Create `tests/e2e/site_checks.py`, `tests/e2e/capture.py`

**Interfaces:** Produz `CHECKS` e o formato das checagens (ver Harness).

- [ ] **Passo 1:** Criar `capture.py` e `site_checks.py` com as checagens:
  - `check_hero_nojs`: JS desligado, viewports 1440×900 e 375×812. `#hero-title` visível e `innerText` (espaços normalizados) == `A disciplina do tatame aplicada à vanguarda da Infraestrutura e Automação.`; `#hero-subtitle` contém `Eu sou Emilio Tahara.`; `a.btn-primary[href="#projeto"]` visível; `header.header` visível; `getComputedStyle(.hero-text).opacity == "1"`.
  - `check_hero_1s`: JS ligado, 1440: aos 1000 ms após `domcontentloaded`, mesmo texto completo do título; `#btn-skip-typing` não existe.
  - `check_reduced_motion`: `reduced_motion="reduce"`; aos 0 ms cada `.terminal-logs .log-line` tem opacity `1`.
  - `check_logs_animate`: sem reduced-motion, aos 100 ms a 4ª `.log-line` tem opacity < 1 e aos 1500 ms todas == 1.
  - `check_esc_closes_login` fica para a Task 3.
- [ ] **Passo 2:** Subir servidor e rodar as 4 checagens → esperado FAIL (`hero_nojs`: opacity 0; `hero_1s`: texto incompleto; `.log-line` inexistente).
- [ ] **Passo 3:** Implementar:
  - `index.html`: tirar `reveal` do `<header>` e da `.hero-text` e `delay-2` da `.hero-image-wrapper` (tirar `reveal` dela também); remover `#btn-skip-typing`; cada linha de log vira `<span class="log-line log-…">` (classes `log-muted`, `log-err`, `log-warn`, `log-ok` com as cores dos tokens, substituindo os `style` inline) dentro de `.terminal-logs`; mover o `style` inline de `.terminal-logs` para o CSS; adicionar `<span class="terminal-cursor" aria-hidden="true"></span>` ao fim de `#hero-subtitle`.
  - `styles.css`: `@keyframes log-in` (opacity 0→1, translateY 4px→0); `.log-line{display:block; animation: log-in .25s both}` com `animation-delay` 0/.15/.3/.45 s por `:nth-child`; `@media (scripting: none){ .reveal{opacity:1; transform:none} }`; no bloco reduced-motion: `.log-line{animation:none; opacity:1}` e `.terminal-cursor{animation:none; background:var(--accent-green)}`; remover regras `.btn-skip` (incluindo os seletores em ~582 e ~1486).
  - `script.js`: apagar o bloco "TERMINAL TYPING EFFECT" inteiro (linhas 45-152).
- [ ] **Passo 4:** Rodar as 4 checagens → PASS. Rodar `capture.py` → `docs/superpowers/evidence/task-2/`; olhar as screenshots.
- [ ] **Passo 5:** Commit: `fix: hero legível imediatamente; animação só nos logs do terminal`.
- **Pronto quando:** as 4 checagens passam e `1440-nojs.png`/`375-nojs.png` mostram título, subtítulo e CTAs.

### Task 3: "Entrar" fora do menu + faixa do Q&A + privacidade (problema 2)

**Files:** Modify `index.html:93` (remover `#nav-login`), antes de `<footer>` (nova seção), dentro do `#auth-form` · `styles.css` (faixa) · `app.js:54,125,137-208,258-286` · `script.js` (Esc)

**Interfaces:**
- Produz em `app.js`: `window.portfolioApp = { showSection(id: 'login'|'perguntas'|'admin'): void }` e `function updateCta(loggedIn: boolean): void` (troca texto/ação do `#cta-login`).
- Marcação nova: `<section class="participe" id="participe">` com uma `.window-pane` (título de janela `send_question.sh`), `h2` com o título fixo, `p` com `Entre e envie.`, `<button type="button" id="cta-login" class="btn-secondary">Entrar / Cadastrar</button>`. No `#auth-form`, `<p id="auth-privacy" class="auth-privacy" hidden>` com o texto fixo de privacidade.

- [ ] **Passo 1:** Checagens (JS ligado, aguardando até 10 s):
  - `check_nav_no_login`: `.nav-links` não contém o texto `Entrar`; `#nav-login` não existe.
  - `check_cta_opens_login`: clicar `#cta-login` → `#login` visível em ≤ 10 s.
  - `check_hash_login`: abrir `/#login` → `#login` visível em ≤ 10 s.
  - `check_privacy_note`: abrir login, clicar `#toggle-auth` → `#auth-privacy` visível e contém `emilio.tahara01@gmail.com`; clicar de novo → oculto.
  - `check_esc_closes_login`: com `#login` visível, `Escape` → `#login` oculto.
- [ ] **Passo 2:** Rodar → FAIL (`#cta-login` inexistente etc.).
- [ ] **Passo 3:** Implementar: remover `#nav-login` e suas referências em `app.js` (`navLogin.style…` passa a ser `updateCta(...)`); ligar `#cta-login` a `showSection('login')` sem sessão e `showSection('perguntas')` com sessão; tratar `location.hash` em `['#login','#perguntas','#admin']` no carregamento (`#admin` só abre se `currentRole==='admin'`, senão abre login); `toggleAuth` mostra/oculta `#auth-privacy` junto com `passwordRequirements`. Estilo da faixa só com classes existentes + espaçamento (sem cores novas).
- [ ] **Passo 4:** Checagens → PASS; checagens da Task 2 ainda PASS. `capture.py` → `evidence/task-3/`. **Teste manual pelo Emilio** (contas reais não são automatizáveis): entrar com a conta admin → aparecem Blog Q&A, Administração, Sair; sair → somem.
- [ ] **Passo 5:** Commit: `feat: tira Entrar do menu e adiciona faixa de acesso ao Q&A com aviso de privacidade`.
- **Pronto quando:** checagens passam e o teste manual do Emilio confirma login/admin.

### Task 4: Firebase adiado

**Files:** Modify `index.html:570` (remover `<script type="module" src="app.js">`) · `script.js` · `app.js:76-122` (mover menu mobile + header para `script.js`)

**Interfaces:**
- Produz em `script.js`: `function loadApp(): Promise<void>` — memoizada; faz `import('./app.js?v=14')`; chamada (a) após `load` + `requestIdleCallback({timeout: 2000})` (fallback `setTimeout(…, 1500)`), (b) imediatamente no clique de `#cta-login` (depois chama `window.portfolioApp.showSection`), (c) imediatamente se o hash for `#login|#perguntas|#admin`.
- Consome: `window.portfolioApp.showSection` (Task 3).

- [ ] **Passo 1:** Checagens:
  - `check_no_firebase_before_load`: registrar requisições; nenhuma URL com `gstatic.com/firebasejs` antes do evento `load`; após 10 s, `#projetos-lista .window-pane` ≥ 1 e `#certificados-lista .window-pane` ≥ 1.
  - `check_cta_opens_login` com clique em < 300 ms após `domcontentloaded` (variante `check_cta_early`).
  - `check_mobile_menu_early`: 375, em < 300 ms após `domcontentloaded` clicar `#menu-toggle` → `aria-expanded="true"` e `.nav-links.active`; `Escape` → `aria-expanded="false"`.
  - `check_session_restore_hook`: após 10 s, `window.portfolioApp` definido (garante que `onAuthStateChanged` foi registrado sem interação).
- [ ] **Passo 2:** Rodar → FAIL (`firebasejs` antes do `load`; menu inerte antes do módulo).
- [ ] **Passo 3:** Implementar conforme Interfaces; o `script.js` deixa de ser só `DOMContentLoaded`-bound para o carregador (usar `window.addEventListener('load', …)`). Remover `style` inline do `#menu-toggle` (o CSS já trata a exibição; confirmar `display:none` no desktop).
- [ ] **Passo 4:** Todas as checagens (Tasks 2–4) PASS. Lighthouse mobile local → anotar Performance/LCP/TBT. `capture.py` → `evidence/task-4/`. Repetir o teste manual de login/admin.
- [ ] **Passo 5:** Commit: `perf: carrega Firebase depois que a página aparece`.
- **Pronto quando:** checagens passam, cases e certificados aparecem sem interação, Performance mobile local maior que a do baseline local.

### Task 5: Fontes e imagem de compartilhamento

**Files:** Modify `index.html:25-28,40-43` · Create `social-preview.jpg` (substitui o PNG nas metatags; remover `social-preview.png`)

- [ ] **Passo 1:** Checagens:
  - `check_fonts`: link do Google Fonts contém `Inter:wght@400..800`; existe `<link rel="preload" href="fonts/jetbrains-mono.woff2" as="font" type="font/woff2" crossorigin>`; após `document.fonts.ready`, `document.fonts.check('16px "JetBrains Mono"')` e `document.fonts.check('600 16px Inter')` são `true`.
  - `check_og_image`: `meta[property="og:image"]` termina em `social-preview.jpg`; `og:image:width` = `1200`, `og:image:height` = `630`; arquivo local < 200 000 bytes; `naturalWidth/Height` = 1200/630.
- [ ] **Passo 2:** Rodar → FAIL.
- [ ] **Passo 3:** Gerar o JPG com Pillow num venv temporário fora do repo (escalar a arte para 1200 de largura e centralizar sobre fundo `#08080a` em 1200×630; qualidade ~85); atualizar `og:image`, `og:image:type` (`image/jpeg`), `width`, `height`, `twitter:image`; trocar a URL das fontes e adicionar o preload.
- [ ] **Passo 4:** Checagens PASS; abrir o JPG e conferir que a arte está inteira. Commit: `perf: fonte Inter variável, preload da JetBrains Mono e imagem social 1200x630`.
- **Pronto quando:** checagens passam e a imagem mostra a arte completa.

### Task 6: Acessibilidade e mobile

**Files:** `index.html` (`aria-label` do `.btn-curriculo` ~130; `tabindex` em ~102,190,215,238) · `app.js` (templates: remover `tabindex="0"` de `.window-pane` em 462,503,559 — muda só o atributo, nada visível) · `styles.css` (`.auth-box` foco ~753-776, 888, 902-905, 1375-1380; `--text-dim` em ~1346, ~1965; mobile ~629-632)

- [ ] **Passo 1:** Checagens:
  - `check_focus_visible_auth`: abrir login, dar `Tab` até `#auth-email` → `getComputedStyle(el).outlineStyle` == `solid` (ou `boxShadow` ≠ `none`).
  - `check_curriculo_label`: `.btn-curriculo` sem `aria-label` ou com `aria-label` começando por `Baixar currículo`.
  - `check_no_static_tabindex`: `.terminal-window`, `.grid-especialidades .window-pane`, `#projetos-lista .window-pane`, `#certificados-lista .window-pane` sem atributo `tabindex`.
  - `check_mobile_order`: 375×812 sem JS: `#hero-title` acima de `.hero-image-wrapper` e `bottom` do título < 812.
  - `check_text_dim_unused_small`: nenhuma regra do `styles.css` com `color: var(--text-dim)` (checagem estática).
- [ ] **Passo 2:** Rodar → FAIL.
- [ ] **Passo 3:** Implementar: foco do `.auth-box` com o mesmo anel do site (`outline: 2px solid var(--accent-green); outline-offset: 2px` em `:focus-visible`), removendo os `outline:none !important`; `color: var(--text-dim)` → `var(--text-muted)`; remover `order:-1` do `.hero-image-wrapper` no mobile; ajustar `aria-label`; remover os `tabindex`.
- [ ] **Passo 4:** Checagens PASS; Lighthouse Acessibilidade local ≥ 95 (sem a falha "label-content-name-mismatch"); navegação só por teclado do topo ao rodapé, registrar em `evidence/task-6/teclado.txt` a sequência de foco. `capture.py` → `evidence/task-6/`.
- [ ] **Passo 5:** Commit: `a11y: foco visível no login, contraste, ordem do hero no mobile`.
- **Pronto quando:** checagens passam e Acessibilidade ≥ 95.

### Task 7: CLS e erros de console

**Files:** a definir pela investigação (provável `styles.css`, `firebase-config.js`).

- [ ] **Passo 1:** Usar `superpowers:systematic-debugging`. Ler os itens `layout-shift-elements`/`layout-shifts` do JSON do Lighthouse local e as URLs dos erros 400 (`capture.py` registra `response.url` com status ≥ 400).
- [ ] **Passo 2:** Escrever `check_console_clean`: nenhum erro de console após 10 s, exceto os listados em `KNOWN_EXTERNAL_ERRORS` (cada item com a URL e a causa documentada no código da checagem).
- [ ] **Passo 3:** Corrigir as causas que estão no código do site. Se o 400 vier do App Check/reCAPTCHA em ambiente local/headless (fora do código), documentar em `KNOWN_EXTERNAL_ERRORS` e no relatório.
- [ ] **Passo 4:** Lighthouse mobile e desktop locais: CLS < 0,1. Todas as checagens PASS. Commit: `fix: reduz layout shift e erros de console`.
- **Pronto quando:** CLS < 0,1 e `check_console_clean` PASS.

### Task 8: Alinhamento ao design system (polimento)

**Files:** `styles.css`, `script.js` (console.log), `app.js:635` (`rgba(0,255,136,…)`), `index.html:308` (`#00df76`)

- [ ] **Passo 1:** Checagens estáticas: `check_no_offbrand_green` — nenhuma ocorrência de `0,\s*255,\s*136`, `#00ff88`, `#00df76` em `styles.css`, `script.js`, `app.js`, `index.html`; `check_no_generic_mono` — nenhum `font-family:\s*monospace;`; `check_no_offbrand_bg` — nenhum `#050507` nem `10, 10, 12`.
- [ ] **Passo 2:** Rodar → FAIL. **Passo 3:** substituir por `var(--accent-green)` / `rgba(0, 255, 127, α)` mantendo o α; `monospace` → `'JetBrains Mono', monospace`; `#050507` → `var(--bg-primary)`; header → `rgba(8, 8, 10, 0.8)`.
- [ ] **Passo 4:** Checagens PASS; `capture.py` → `evidence/task-8/`, comparar com task-7 (diferença deve ser imperceptível exceto o verde). Commit: `style: usa os tokens do design system em todo o código`.

### Task 9: Títulos de seção em JetBrains Mono (isolada, reversível)

**Files:** `styles.css` (`h1, h2, h3, h4` ~54 ou `.section-title` ~391, `.sobre-text h2`, `.footer h2`)

- [ ] **Passo 1:** `check_titles_mono`: `getComputedStyle` de `.section-title`, `.sobre-text h2` e `.footer-content h2` começa com `"JetBrains Mono"`; corpo (`p` do `.sobre-text`) continua `Inter`.
- [ ] **Passo 2:** FAIL. **Passo 3:** aplicar `font-family: 'JetBrains Mono', monospace` a `h2` (e `letter-spacing` ajustado se quebrar linha em 375). **Passo 4:** PASS; screenshots `evidence/task-9/` para o Emilio aprovar o visual. Commit: `style: títulos de seção em JetBrains Mono`.
- **Pronto quando:** checagem passa e o Emilio aprova a screenshot (se não aprovar, `git revert` deste commit).

### Task 10: Verificação final (entrada da Fase 5)

- [ ] Rodar todas as checagens; `capture.py` → `evidence/final/`; Lighthouse mobile e desktop locais → `evidence/final/`; comparar com `baseline-local/`.
- [ ] Tabela antes/depois dos critérios do spec (seção 9). Seguir para `superpowers:requesting-code-review`.
