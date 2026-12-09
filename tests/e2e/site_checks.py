"""Checagens do redesign. Cada check_<nome>(browser, base) lança AssertionError se falhar.

Uso: python tests/e2e/site_checks.py [--base http://localhost:8000] [nomes...]
Sem nomes, roda todas. Sai com código 1 se alguma falhar.
"""
import argparse
import pathlib
import re
import sys
import traceback

from playwright.sync_api import sync_playwright

ROOT = pathlib.Path(__file__).resolve().parents[2]
CHECKS = {}


def check(fn):
    CHECKS[fn.__name__.removeprefix("check_")] = fn
    return fn


def read(rel: str) -> str:
    return (ROOT / rel).read_text(encoding="utf-8")


def norm(s: str) -> str:
    return re.sub(r"\s+", " ", s).strip()


# ---------- Task 1: exposição e higiene ----------
@check
def check_config_exclude(browser, base):
    assert not (ROOT / "teste").exists(), "arquivo 'teste' ainda existe"
    cfg = ROOT / "_config.yml"
    assert cfg.exists(), "_config.yml não existe"
    text = cfg.read_text(encoding="utf-8")
    for item in ["firestore.rules", "firebase.json", "package.json", "pnpm-lock.yaml",
                 "pnpm-workspace.yaml", "SECURITY.md", "tests", "docs"]:
        assert item in text, f"_config.yml não exclui {item}"
    for keep in ["firebase-config", "security-utils", "ui-dialog", "fonts"]:
        assert keep not in text, f"_config.yml exclui {keep}, que precisa ser publicado"
    gi = read(".gitignore")
    assert "firebase-config.js" not in gi and "firestore.rules" not in gi, ".gitignore ainda lista arquivos versionados"


# ---------- Task 2: hero legível ----------
HERO_TITLE = "A disciplina do tatame aplicada à vanguarda da Infraestrutura e Automação."


def new_page(browser, base, w=1440, h=900, js=True, reduced=False, path="/", wait="domcontentloaded"):
    ctx = browser.new_context(viewport={"width": w, "height": h}, java_script_enabled=js,
                              reduced_motion="reduce" if reduced else "no-preference")
    page = ctx.new_page()
    page.goto(base + path, wait_until=wait)
    return ctx, page


@check
def check_hero_nojs(browser, base):
    for w, h in [(1440, 900), (375, 812)]:
        ctx, page = new_page(browser, base, w, h, js=False)
        try:
            page.wait_for_timeout(300)
            title = page.locator("#hero-title")
            assert title.is_visible(), f"{w}: título invisível"
            assert norm(title.inner_text()) == HERO_TITLE, f"{w}: título = {title.inner_text()!r}"
            assert "Eu sou Emilio Tahara." in page.locator("#hero-subtitle").inner_text(), f"{w}: subtítulo"
            assert page.locator('a.btn-primary[href="#projeto"]').is_visible(), f"{w}: CTA invisível"
            assert page.locator("header.header").is_visible(), f"{w}: header invisível"
            op = page.eval_on_selector(".hero-text", "e => getComputedStyle(e).opacity")
            assert op == "1", f"{w}: .hero-text opacity {op}"
            hop = page.eval_on_selector("header.header", "e => getComputedStyle(e).opacity")
            assert hop == "1", f"{w}: header opacity {hop}"
        finally:
            ctx.close()


@check
def check_hero_1s(browser, base):
    ctx, page = new_page(browser, base)
    try:
        page.wait_for_timeout(1000)
        got = norm(page.locator("#hero-title").inner_text())
        assert got == HERO_TITLE, f"título aos 1 s = {got!r}"
        assert page.locator("#btn-skip-typing").count() == 0, "botão Pular ainda existe"
    finally:
        ctx.close()


@check
def check_reduced_motion(browser, base):
    ctx, page = new_page(browser, base, reduced=True)
    try:
        ops = page.eval_on_selector_all(".terminal-logs .log-line", "els => els.map(e => getComputedStyle(e).opacity)")
        assert len(ops) == 4, f"esperava 4 .log-line, achei {len(ops)}"
        assert all(o == "1" for o in ops), f"opacidades com reduced-motion: {ops}"
    finally:
        ctx.close()


@check
def check_logs_animate(browser, base):
    ctx, page = new_page(browser, base, wait="commit")
    try:
        page.wait_for_selector(".terminal-logs .log-line:nth-child(4)", state="attached")
        page.wait_for_timeout(100)
        op = float(page.eval_on_selector(".terminal-logs .log-line:nth-child(4)", "e => getComputedStyle(e).opacity"))
        assert op < 1, f"4ª linha já opaca aos ~100 ms ({op})"
        page.wait_for_timeout(1400)
        ops = page.eval_on_selector_all(".terminal-logs .log-line", "els => els.map(e => getComputedStyle(e).opacity)")
        assert all(o == "1" for o in ops), f"aos 1,5 s: {ops}"
    finally:
        ctx.close()


# ---------- Task 3: Entrar fora do menu ----------
PRIVACY_EMAIL = "emilio.tahara01@gmail.com"


@check
def check_nav_no_login(browser, base):
    ctx, page = new_page(browser, base)
    try:
        assert "Entrar" not in page.locator(".nav-links").inner_text(), "menu ainda mostra Entrar"
        assert page.locator("#nav-login").count() == 0, "#nav-login ainda existe"
    finally:
        ctx.close()


@check
def check_cta_opens_login(browser, base):
    ctx, page = new_page(browser, base, wait="load")
    try:
        page.locator("#cta-login").click()
        page.locator("#login").wait_for(state="visible", timeout=10000)
    finally:
        ctx.close()


@check
def check_hash_login(browser, base):
    ctx, page = new_page(browser, base, path="/#login")
    try:
        page.locator("#login").wait_for(state="visible", timeout=10000)
    finally:
        ctx.close()


@check
def check_privacy_note(browser, base):
    ctx, page = new_page(browser, base, path="/#login")
    try:
        page.locator("#login").wait_for(state="visible", timeout=10000)
        note = page.locator("#auth-privacy")
        assert note.count() == 1, "#auth-privacy não existe"
        assert not note.is_visible(), "aviso visível no modo Entrar"
        page.locator("#toggle-auth").click()
        assert note.is_visible(), "aviso invisível no modo Cadastro"
        assert PRIVACY_EMAIL in note.inner_text(), "aviso sem o e-mail"
        page.locator("#toggle-auth").click()
        assert not note.is_visible(), "aviso continua visível ao voltar para Entrar"
    finally:
        ctx.close()


@check
def check_esc_closes_login(browser, base):
    ctx, page = new_page(browser, base, path="/#login")
    try:
        page.locator("#login").wait_for(state="visible", timeout=10000)
        page.keyboard.press("Escape")
        page.locator("#login").wait_for(state="hidden", timeout=3000)
    finally:
        ctx.close()


# ---------- Task 4: Firebase adiado ----------
def wait_js(page, expr: str, timeout_ms: int = 10000) -> None:
    """Como wait_for_function, mas sem eval na página (a CSP do site bloqueia unsafe-eval)."""
    waited = 0
    while waited <= timeout_ms:
        if page.evaluate(expr):
            return
        page.wait_for_timeout(200)
        waited += 200
    raise AssertionError(f"tempo esgotado esperando: {expr}")


@check
def check_no_firebase_before_load(browser, base):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    state = {"loaded": False, "early": []}
    page.on("load", lambda: state.__setitem__("loaded", True))
    page.on("request", lambda r: state["early"].append(r.url)
            if "gstatic.com/firebasejs" in r.url and not state["loaded"] else None)
    try:
        page.goto(base + "/", wait_until="load")
        assert not state["early"], f"Firebase baixado antes do load: {state['early'][:2]}"
        wait_js(page, "document.querySelectorAll('#projetos-lista .window-pane').length >= 1")
        wait_js(page, "document.querySelectorAll('#certificados-lista .window-pane').length >= 1")
    finally:
        ctx.close()


@check
def check_cta_early(browser, base):
    ctx, page = new_page(browser, base, wait="domcontentloaded")
    try:
        page.locator("#cta-login").click(timeout=300)
        page.locator("#login").wait_for(state="visible", timeout=10000)
    finally:
        ctx.close()


@check
def check_mobile_menu_early(browser, base):
    ctx, page = new_page(browser, base, 375, 812, wait="domcontentloaded")
    try:
        page.locator("#menu-toggle").click(timeout=300)
        assert page.get_attribute("#menu-toggle", "aria-expanded") == "true", "menu não abriu"
        assert page.locator(".nav-links.active").count() == 1, ".nav-links sem .active"
        page.keyboard.press("Escape")
        assert page.get_attribute("#menu-toggle", "aria-expanded") == "false", "Esc não fechou o menu"
    finally:
        ctx.close()


# Registra cada chamada a portfolioApp.showSection e se a sessão já era conhecida naquele momento.
SHOW_SECTION_SPY = """
window.__calls = [];
Object.defineProperty(window, 'portfolioApp', {
  configurable: true,
  get() { return window.__pa; },
  set(v) {
    const orig = v.showSection;
    v.showSection = (id) => { window.__calls.push([id, v.authKnown === true]); return orig(id); };
    window.__pa = v;
  }
});
"""


@check
def check_cta_waits_for_session(browser, base):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    ctx.add_init_script(SHOW_SECTION_SPY)
    page = ctx.new_page()
    try:
        page.goto(base + "/", wait_until="domcontentloaded")
        page.locator("#cta-login").click(timeout=300)
        page.locator("#login").wait_for(state="visible", timeout=10000)
        calls = page.evaluate("window.__calls")
        assert calls, "showSection não foi chamado"
        assert all(known for _, known in calls), f"seção aberta antes de a sessão ser conhecida: {calls}"
    finally:
        ctx.close()


def delayed_load_page(browser, base, path="/"):
    """Página cujo evento load não dispara (foto do hero fica pendente), para separar 'sob demanda' de 'load+idle'."""
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    state = {"loaded": False, "app_before_load": False, "pending": []}
    page.route("**/fotominha_portifolio*", lambda route: state["pending"].append(route))
    page.on("load", lambda: state.__setitem__("loaded", True))
    page.on("request", lambda r: state.__setitem__("app_before_load", True)
            if "/app.js" in r.url and not state["loaded"] else None)
    page.goto(base + path, wait_until="domcontentloaded")
    return ctx, page, state


@check
def check_cases_load_on_hash(browser, base):
    ctx, page, state = delayed_load_page(browser, base, "/#projeto")
    try:
        page.wait_for_timeout(1500)
        assert state["app_before_load"], "app.js não foi pedido ao abrir /#projeto"
    finally:
        page.unroute_all(behavior="ignoreErrors")
        ctx.close()


@check
def check_cases_load_on_scroll(browser, base):
    ctx, page, state = delayed_load_page(browser, base, "/")
    try:
        page.wait_for_timeout(300)
        assert not state["app_before_load"], "app.js pedido antes de rolar (deveria esperar)"
        page.locator("#certificados").scroll_into_view_if_needed()
        page.wait_for_timeout(1000)
        assert state["app_before_load"], "app.js não foi pedido ao chegar perto de Certificados"
    finally:
        page.unroute_all(behavior="ignoreErrors")
        ctx.close()


@check
def check_app_module_ready(browser, base):
    ctx, page = new_page(browser, base, wait="load")
    try:
        wait_js(page, "window.portfolioApp && typeof window.portfolioApp.showSection === 'function'")
    finally:
        ctx.close()


# ---------- Task 5: fontes e imagem social ----------
@check
def check_fonts(browser, base):
    ctx, page = new_page(browser, base, wait="load")
    try:
        hrefs = page.eval_on_selector_all('link[rel="stylesheet"]', "els => els.map(e => e.href)")
        assert any("Inter:wght@400..800" in h for h in hrefs), f"Inter não é variável: {hrefs}"
        pre = page.locator('link[rel="preload"][href="fonts/jetbrains-mono.woff2"][as="font"][type="font/woff2"][crossorigin]')
        assert pre.count() == 1, "preload da JetBrains Mono ausente"
        page.evaluate("document.fonts.ready.then(() => true)")
        assert page.evaluate("document.fonts.check('16px \"JetBrains Mono\"')"), "JetBrains Mono não carregou"
        assert page.evaluate("document.fonts.check('600 16px Inter')"), "Inter 600 não disponível"
    finally:
        ctx.close()


@check
def check_og_image(browser, base):
    ctx, page = new_page(browser, base, js=False)
    try:
        og = page.get_attribute('meta[property="og:image"]', "content")
        assert og.endswith("/social-preview.jpg"), f"og:image = {og}"
        assert page.get_attribute('meta[property="og:image:width"]', "content") == "1200"
        assert page.get_attribute('meta[property="og:image:height"]', "content") == "630"
        assert page.get_attribute('meta[property="og:image:type"]', "content") == "image/jpeg"
        assert page.get_attribute('meta[name="twitter:image"]', "content").endswith("/social-preview.jpg")
        f = ROOT / "social-preview.jpg"
        assert f.exists() and f.stat().st_size < 200_000, f"tamanho: {f.stat().st_size if f.exists() else 'inexistente'}"
        page.goto(base + "/social-preview.jpg")
        dims = page.evaluate("[document.images[0].naturalWidth, document.images[0].naturalHeight]")
        assert dims == [1200, 630], f"dimensões {dims}"
    finally:
        ctx.close()


# ---------- Task 6: acessibilidade e mobile ----------
@check
def check_focus_visible_auth(browser, base):
    ctx, page = new_page(browser, base, path="/#login")
    try:
        page.locator("#login").wait_for(state="visible", timeout=10000)
        page.locator("#auth-email").focus()
        page.keyboard.press("Shift+Tab")
        page.keyboard.press("Tab")
        style = page.eval_on_selector("#auth-email", "e => [document.activeElement === e, getComputedStyle(e).outlineStyle, getComputedStyle(e).outlineWidth]")
        assert style[0], "#auth-email não recebeu foco pelo teclado"
        assert style[1] == "solid" and style[2] != "0px", f"sem anel de foco: {style[1]} {style[2]}"
    finally:
        ctx.close()


@check
def check_curriculo_label(browser, base):
    ctx, page = new_page(browser, base, js=False)
    try:
        label = page.get_attribute(".btn-curriculo", "aria-label")
        visible = norm(page.locator(".btn-curriculo").inner_text().replace("↓", ""))
        assert label is None or visible in norm(label), f"aria-label {label!r} não contém o texto visível {visible!r}"
    finally:
        ctx.close()


@check
def check_logo_label(browser, base):
    ctx, page = new_page(browser, base, js=False)
    try:
        label = page.get_attribute(".logo", "aria-label")
        assert label is None, f"logo com aria-label {label!r} (não contém o texto visível ET_)"
        assert "Emilio Tahara" in page.locator(".logo").inner_text(), "logo sem nome acessível"
        assert page.locator(".logo").bounding_box()["width"] < 120, "texto oculto do logo está visível"
    finally:
        ctx.close()


@check
def check_no_static_tabindex(browser, base):
    ctx, page = new_page(browser, base, wait="load")
    try:
        wait_js(page, "document.querySelectorAll('#projetos-lista .window-pane').length >= 1")
        wait_js(page, "document.querySelectorAll('#certificados-lista .window-pane').length >= 1")
        sel = ".terminal-window, .grid-especialidades .window-pane, #projetos-lista .window-pane, #certificados-lista .window-pane"
        n = page.eval_on_selector_all(sel, "els => els.filter(e => e.hasAttribute('tabindex')).length")
        assert n == 0, f"{n} janelas sem interação ainda com tabindex"
    finally:
        ctx.close()


@check
def check_mobile_order(browser, base):
    ctx, page = new_page(browser, base, 375, 812, js=False)
    try:
        t = page.locator("#hero-title").bounding_box()
        img = page.locator(".hero-image-wrapper").bounding_box()
        assert t["y"] < img["y"], "foto acima do título no mobile"
        assert t["y"] + t["height"] < 812, f"título termina abaixo da dobra ({t['y'] + t['height']:.0f}px)"
    finally:
        ctx.close()


@check
def check_text_dim_unused_small(browser, base):
    css = read("styles.css")
    hits = [i + 1 for i, line in enumerate(css.splitlines()) if re.search(r"(?<!-)color:\s*var\(--text-dim\)", line)]
    assert not hits, f"color: var(--text-dim) nas linhas {hits}"


# ---------- Task 7: CLS e console ----------
# Erros de terceiros, fora do código do site (investigados na Task 7):
KNOWN_EXTERNAL_ERRORS = [
    # App Check em localhost: token de depuração ainda não cadastrado no Console (ver SECURITY.md). Só local.
    ("exchangeDebugToken", 403),
    # reCAPTCHA Enterprise (provedor do App Check): endpoint interno 'clr' responde 400 em Chromium
    # automatizado/headless; acontece igual no site publicado antes do redesign. Não é chamado pelo site.
    ("recaptcha/enterprise/clr", 400),
]

CLS_OBSERVER = """
window.__cls = 0;
new PerformanceObserver((list) => {
  for (const e of list.getEntries()) if (!e.hadRecentInput) window.__cls += e.value;
}).observe({type: 'layout-shift', buffered: true});
"""


@check
def check_cls(browser, base):
    for w, h in [(1440, 900), (375, 812)]:
        ctx = browser.new_context(viewport={"width": w, "height": h})
        ctx.add_init_script(CLS_OBSERVER)
        page = ctx.new_page()
        try:
            page.goto(base + "/", wait_until="load")
            page.wait_for_timeout(8000)  # cobre a animação e a chegada do Firebase
            cls = page.evaluate("window.__cls")
            assert cls < 0.1, f"{w}px: CLS {cls:.3f}"
        finally:
            ctx.close()


@check
def check_console_clean(browser, base):
    ctx = browser.new_context(viewport={"width": 1440, "height": 900})
    page = ctx.new_page()
    bad_http, console_errors = [], []
    known_failures = 0

    def on_response(r):
        nonlocal known_failures
        if r.status < 400:
            return
        if any(k in r.url and r.status == s for k, s in KNOWN_EXTERNAL_ERRORS):
            known_failures += 1
        else:
            bad_http.append(f"{r.status} {r.url[:120]}")

    page.on("response", on_response)
    page.on("console", lambda m: console_errors.append(m.text[:160]) if m.type == "error" else None)
    page.on("pageerror", lambda e: console_errors.append(f"pageerror: {e}"))
    try:
        page.goto(base + "/", wait_until="load")
        page.wait_for_timeout(10000)
        assert not bad_http, f"respostas com erro não conhecidas: {bad_http}"
        resource = [e for e in console_errors if e.startswith("Failed to load resource")]
        other = [e for e in console_errors if not e.startswith("Failed to load resource")]
        assert not other, f"erros de console: {other}"
        assert len(resource) <= known_failures, f"{len(resource)} falhas de recurso, só {known_failures} conhecidas"
    finally:
        ctx.close()


# ---------- Task 8: design system ----------
SITE_FILES = ["styles.css", "script.js", "app.js", "index.html"]


def grep_site(pattern: str) -> list:
    hits = []
    for f in SITE_FILES:
        for i, line in enumerate(read(f).splitlines(), 1):
            if re.search(pattern, line, re.IGNORECASE):
                hits.append(f"{f}:{i}")
    return hits


@check
def check_no_offbrand_green(browser, base):
    hits = grep_site(r"0,\s*255,\s*136|#00ff88|#00df76|0,\s*223,\s*118|#00ff85")
    assert not hits, f"verde fora do design system em {hits}"


@check
def check_no_generic_mono(browser, base):
    hits = grep_site(r"font-family:\s*monospace\s*[;\"]")
    assert not hits, f"monospace genérica em {hits}"


@check
def check_no_offbrand_bg(browser, base):
    hits = grep_site(r"#050507|10,\s*10,\s*12")
    assert not hits, f"fundo fora do design system em {hits}"


# ---------- Task 9: títulos de seção em JetBrains Mono ----------
@check
def check_titles_mono(browser, base):
    ctx, page = new_page(browser, base, js=False)
    try:
        for sel in [".section-title", ".sobre-text h2", ".footer-content h2", ".participe-box h2"]:
            fam = page.eval_on_selector(sel, "e => getComputedStyle(e).fontFamily")
            assert fam.startswith('"JetBrains Mono"'), f"{sel}: {fam}"
        body = page.eval_on_selector(".sobre-text p", "e => getComputedStyle(e).fontFamily")
        assert body.startswith("Inter"), f"corpo deixou de ser Inter: {body}"
    finally:
        ctx.close()


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("names", nargs="*")
    args = ap.parse_args()
    names = args.names or list(CHECKS)
    unknown = [n for n in names if n not in CHECKS]
    if unknown:
        print("checagens desconhecidas:", unknown)
        return 2
    failed = 0
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for n in names:
            try:
                CHECKS[n](browser, args.base)
                print(f"PASS {n}")
            except AssertionError as e:
                failed += 1
                print(f"FAIL {n}: {e}")
            except Exception as e:  # erro do próprio teste
                failed += 1
                print(f"ERROR {n}: {e!r}")
                traceback.print_exc(limit=2)
        browser.close()
    print(f"{len(names) - failed}/{len(names)} passaram")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
