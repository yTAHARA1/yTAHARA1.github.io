"""Percorre a página só com Tab e registra a sequência de foco e se o anel aparece.

Uso: python tests/e2e/keyboard_walk.py --base http://localhost:8000 --out arquivo.txt [--width 1440]
"""
import argparse

from playwright.sync_api import sync_playwright

DESCRIBE = """() => {
  const e = document.activeElement;
  if (!e || e === document.body) return null;
  window.__kw = window.__kw || new WeakSet();
  if (window.__kw.has(e)) return null;  // deu a volta na página
  window.__kw.add(e);
  const s = getComputedStyle(e);
  const ring = (s.outlineStyle !== 'none' && s.outlineWidth !== '0px') || s.boxShadow !== 'none';
  const label = (e.getAttribute('aria-label') || e.innerText || e.value || e.id || '').trim().replace(/\\s+/g, ' ').slice(0, 50);
  return `${e.tagName.toLowerCase()}${e.id ? '#' + e.id : ''} | ${label} | anel=${ring}`;
}"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--out", required=True)
    ap.add_argument("--width", type=int, default=1440)
    args = ap.parse_args()
    lines = []
    with sync_playwright() as p:
        b = p.chromium.launch()
        page = b.new_page(viewport={"width": args.width, "height": 900})
        page.goto(args.base + "/", wait_until="load")
        page.wait_for_timeout(4000)  # deixa o app.js carregar
        for i in range(120):
            page.keyboard.press("Tab")
            d = page.evaluate(DESCRIBE)
            if d is None:
                break
            lines.append(f"{i + 1:02d}. {d}")
        b.close()
    no_ring = [l for l in lines if "anel=False" in l]
    lines.append(f"\n{len(lines)} paradas; sem anel visível: {len(no_ring)}")
    open(args.out, "w", encoding="utf-8").write("\n".join(lines) + "\n")
    print("\n".join(lines[-12:]))


if __name__ == "__main__":
    main()
