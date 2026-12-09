# Redesign do portfólio — legibilidade, leveza e acesso discreto ao login

Data: 2026-12-09 · Status: aguardando aprovação · Abordagem escolhida: **1 — ajustes nos arquivos atuais**

## 1. Intenção

O portfólio (https://ytahara1.github.io) é avaliado por recrutadores e gestores de TI em menos de 30 segundos. Sucesso = em 5 segundos a pessoa entende quem é o Emilio, o que ele faz, e chega aos Case Studies ou ao currículo.

Hoje isso falha por três motivos medidos na auditoria (Fase 1):

- O título é apagado e redigitado por ~4,8 s; com 1 s de página ele está pela metade. Com JS desligado a página fica **inteira preta** (`.reveal` com `opacity:0` no header e no hero).
- "Entrar" aparece no menu sem contexto, o que passa má impressão para um perfil de segurança.
- Lighthouse mobile **59** (LCP 6,1 s, CLS 0,198); ~1 MB de JS do Firebase carregado antes de tudo.

## 2. Objetivos

1. Hero (título, subtítulo, CTAs, foto) legível imediatamente, inclusive com JS desligado.
2. Animação de terminal mantida, mas sem bloquear leitura e respeitando `prefers-reduced-motion`.
3. "Entrar" fora do menu principal; login continua aberto a visitantes; menus pós-login inalterados.
4. Site mais leve: Firebase carregado depois que a página aparece.
5. Uso do design system travado sem divergências (cores e fontes).
6. Acessibilidade e mobile corrigidos (foco visível, contraste, ordem no mobile).
7. Arquivos internos e lixo fora do site publicado.

## 3. Não-objetivos (fora de escopo)

- **Projetos, cases e certificados:** nada no conteúdo, ordem, dados do Firestore, nem na aparência dos cards. Só herdam correções globais (verde e fonte do design system).
- **Textos do site** (título, subtítulo, Sobre, Especialidades, rodapé): não mudam. Exceções: a nova chamada do Q&A e o aviso de privacidade (seção 6).
- Regras do Firestore (`firestore.rules`), estrutura do banco, novas seções, build/bundler, troca de cores/fontes/componentes-assinatura.

## 4. Anti-objetivos (falharia mesmo "funcionando")

- Login, Q&A ou painel admin deixarem de funcionar para visitantes ou para o Emilio.
- O site perder a cara de terminal (janela bash, logs [ERR]/[WARN]/[OK], cards-arquivo, botões verdes).
- Qualquer texto inventado sobre experiência, números ou certificados.

## 5. Restrições

- Site estático no GitHub Pages, sem build. Mudanças pequenas e reversíveis, uma tarefa por commit, em branch separada; sem push/merge na `main` sem autorização.
- Design system travado: fundo `#08080a`, superfície `#0f1013`, hover `#15161c`, borda `#1f2229`, verde `#00ff7f`, erro `#ff4757`, aviso `#ffa502`, textos `#f3f4f6`/`#9ca3af`/`#6b7280`, JetBrains Mono (títulos, botões, terminal) + Inter (corpo), raio 6px, transição `all .2s cubic-bezier(.4,0,.2,1)`. As variáveis do `:root` já batem; os desvios estão no uso.
- CSP via `<meta>` bloqueia script inline: nada de `<script>` inline.
- Firebase App Check pode ser imposto no futuro (SECURITY.md); a leitura pública deve continuar pelo SDK (não trocar por REST).

## 6. Abordagens consideradas

| # | Abordagem | Trade-off | Decisão |
|---|---|---|---|
| 1 | Ajustes nos arquivos atuais: texto no HTML, animação só nos logs, Firebase adiado | Ganho de performance bom, não máximo (Firebase ainda é baixado, só depois) | **Escolhida pelo Emilio** |
| 2 | Separar em duas páginas (portfólio estático + página de login/Q&A/admin) | Maior ganho, mas muda o fluxo dos visitantes e mexe em muito código ("não reescrever") | Descartada |
| 3 | Só CSS | Mais simples, mas não resolve hero sem JS nem peso do Firebase | Descartada |

## 7. Decisões do Emilio

- O painel admin continua acessível pelo site.
- O login continua aberto a visitantes (Q&A mantido).
- Menu depois do login fica como hoje: visitante logado vê **Blog Q&A** e **Sair**; admin vê também **Administração**. A permissão real é garantida pelas regras do Firestore.
- Não interferir em projetos, cases e certificados.
- Abordagem 1.

## 8. Design

### 8.1 Hero e animação

- `#hero-title` e `#hero-subtitle` permanecem no HTML e nunca são apagados. O efeito de digitação destrutivo de `script.js` sai, junto com o botão "Pular [Esc]" e o handler de Esc ligado a ele.
- Animação nova, **só CSS**: as 4 linhas de log do terminal aparecem em sequência (~150 ms entre linhas, total < 1 s) e um cursor piscante fica no fim do subtítulo. O conteúdo principal não depende dela.
- `prefers-reduced-motion: reduce` → logs já visíveis, cursor parado.
- Header e hero perdem a classe `.reveal`. Nas demais seções, o `.reveal` continua, mas com fallback `@media (scripting: none) { .reveal { opacity:1; transform:none } }` para JS desligado.

### 8.2 Menu e acesso ao login

- "Entrar" sai de `.nav-links`. `#nav-login` deixa de existir no menu.
- Nova faixa antes do rodapé, no padrão janela-terminal (`send_question.sh`), com o texto: **"Tem uma pergunta sobre infraestrutura, Python ou carreira? Entre e envie."** e um botão secundário "Entrar / Cadastrar". O botão abre a seção `#login` existente (mesmo `showSection('login')`). O Emilio também entra por ali.
- Quando há sessão, a faixa troca para "Ir para o Q&A" (abre `#perguntas`). Links diretos `#login` continuam funcionando.
- Blog Q&A, Administração e Sair no menu: comportamento atual preservado.

### 8.3 Privacidade (LGPD)

- No modo cadastro, abaixo do formulário, uma linha: *"Seu nome e e-mail são usados só para sua conta e suas perguntas. Para excluir seus dados, escreva para emilio.tahara01@gmail.com."* (e-mail que já está no rodapé). Texto proposto por mim; o Emilio revisa no plano.

### 8.4 Performance

- `app.js` continua módulo, mas a importação de `firebase-config.js` e dos SDKs passa a ser dinâmica, disparada após o evento `load` + `requestIdleCallback` (fallback `setTimeout`). Cards de cases/certificados continuam vindo do Firestore, renderizados pelo mesmo template — só aparecem um pouco depois.
- Clicar em "Entrar" antes do Firebase carregar dispara o carregamento na hora (não espera o idle).
- Google Fonts: Inter como fonte variável `wght@400..800` (hoje carrega 300, não usado, e não carrega 600, usado nos botões). `<link rel="preload">` para `fonts/jetbrains-mono.woff2`.
- `social-preview.png` (896 KB, 2172×724) → versão 1200×630 com < 200 KB, mesma arte; metatags `og:image*` atualizadas.
- Investigar e reduzir o CLS (meta < 0,1) e os 2 erros 400 no console (provável App Check/reCAPTCHA).

### 8.5 Design system (alinhamento, sem mudar valores)

- Trocar os 29 usos de `#00ff88`/`rgba(0,255,136,…)` e `#00df76` por `var(--accent-green)` / `rgba(0,255,127,…)`.
- `.overline` e demais `font-family: monospace` → `'JetBrains Mono', monospace`.
- Títulos de seção (`h2`, `.section-title`) em JetBrains Mono, como o design system define. **Muda a aparência dos títulos** — fica como tarefa isolada e reversível; o Emilio confirma pela screenshot.
- `#050507` do terminal e `rgba(10,10,12,.8)` do header → derivados dos tokens (`--bg-primary`).

### 8.6 Acessibilidade e mobile

- Foco visível nos inputs do login (remover `outline:none !important` do `.auth-box`, usar o anel verde do site).
- Textos pequenos em `--text-dim` sobre o fundo (4,1:1) passam a usar `--text-muted` (o token não muda).
- `aria-label` do botão de currículo alinhado ao texto visível (falha do Lighthouse "label-content-name-mismatch").
- Remover `tabindex="0"` de janelas sem interação (terminal, especialidades e cards renderizados) — invisível para quem usa mouse.
- Mobile ≤ 768px: texto do hero antes da foto (remover `order:-1`), para nome e CTAs ficarem na primeira tela de 375px.
- Remover o `style` inline do `#menu-toggle` (já tratado no CSS).

### 8.7 Exposição e higiene

- Apagar o arquivo vazio `teste`.
- `_config.yml` do Jekyll com `exclude:` para `firestore.rules`, `firebase.json`, `package.json`, `pnpm-*.yaml`, `SECURITY.md`, `tests/`, `docs/`. O `firebase-config.js` precisa continuar publicado.
- `.gitignore`: remover as linhas `firebase-config.js` e `firestore.rules` (os arquivos são versionados; a regra não tem efeito e engana).
- Ações no Console (fora do código, em instruções para o Emilio): restringir a API key ao domínio `ytahara1.github.io`; plano de imposição do App Check já descrito no SECURITY.md.

## 9. Critérios de sucesso (medidos no fim)

| Critério | Antes | Meta |
|---|---|---|
| Hero legível com JS desligado (1440 e 375) | página preta | título, subtítulo, CTAs e foto visíveis |
| Título completo em 1 s com JS ligado | pela metade | completo |
| Lighthouse mobile — Performance | 59 | ≥ 80 |
| Lighthouse — Acessibilidade | 100 | ≥ 95 (manter 100) |
| LCP mobile | 6,1 s | < 2,5 s |
| CLS | 0,198 | < 0,1 |
| Login, cadastro, Q&A e painel admin | funcionam | funcionam igual |
| Navegação por teclado (Tab do topo ao rodapé, Esc fecha menu) | — | sem armadilhas, foco sempre visível |

## 10. Deixado para quem implementa

- Valores exatos de atraso/duração da animação dos logs (dentro de < 1 s total).
- Forma da faixa "Tem uma pergunta?" dentro dos componentes existentes (janela-terminal + `btn-secondary`).
- Como gerar a imagem 1200×630 (ex.: Pillow em ambiente temporário), desde que a arte seja a mesma.
- Causa do CLS e dos erros 400 (investigar com systematic-debugging antes de mexer).

## 11. Chamadas feitas por mim (revisar)

1. Texto da faixa do Q&A e do aviso de privacidade (8.2 e 8.3).
2. Títulos de seção em JetBrains Mono (8.5) — segue o design system, mas muda o visual.
3. Botão "Pular [Esc]" removido, porque não há mais o que pular.
4. Meta de Performance mobile ≥ 80 (não 90+), porque o Firebase continua sendo baixado.
