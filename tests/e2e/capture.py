"""Screenshots 1440/375 (com e sem JS) + erros de console/rede.

Uso: python tests/e2e/capture.py --base http://localhost:8000 --out docs/superpowers/evidence/task-N
"""
import argparse
import os

from playwright.sync_api import sync_playwright

VIEWS = [
    ("1440", 1440, 900, True),
    ("375", 375, 812, True),
    ("1440-nojs", 1440, 900, False),
    ("375-nojs", 375, 812, False),
]


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--out", required=True)
    args = ap.parse_args()
    os.makedirs(args.out, exist_ok=True)
    log = []
    with sync_playwright() as p:
        browser = p.chromium.launch()
        for name, w, h, js in VIEWS:
            ctx = browser.new_context(viewport={"width": w, "height": h}, java_script_enabled=js)
            page = ctx.new_page()
            page.on("console", lambda m, n=name: log.append(f"[{n}] console.{m.type}: {m.text}")
                    if m.type in ("error", "warning") else None)
            page.on("pageerror", lambda e, n=name: log.append(f"[{n}] pageerror: {e}"))
            page.on("response", lambda r, n=name: log.append(f"[{n}] HTTP {r.status} {r.url}")
                    if r.status >= 400 else None)
            page.goto(args.base + "/", wait_until="domcontentloaded")
            page.wait_for_timeout(1000)
            page.screenshot(path=os.path.join(args.out, f"{name}.png"))
            if name == "375":
                page.wait_for_timeout(5000)
                page.screenshot(path=os.path.join(args.out, "375-full.png"), full_page=True)
            ctx.close()
        browser.close()
    with open(os.path.join(args.out, "console.txt"), "w", encoding="utf-8") as f:
        f.write("\n".join(log) + "\n")
    print(f"ok: {args.out} ({len(log)} linhas de console/rede)")


if __name__ == "__main__":
    main()
