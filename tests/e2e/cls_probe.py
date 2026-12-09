"""Mede CLS (PerformanceObserver) por N segundos e lista os erros de console/rede.

Uso: python tests/e2e/cls_probe.py --base URL [--seconds 12]
"""
import argparse

from playwright.sync_api import sync_playwright

OBSERVER = """
window.__cls = 0; window.__shifts = [];
new PerformanceObserver((list) => {
  for (const e of list.getEntries()) {
    if (e.hadRecentInput) continue;
    window.__cls += e.value;
    window.__shifts.push({t: Math.round(e.startTime), v: +e.value.toFixed(4),
      src: (e.sources || []).map(s => s.node ? (s.node.id || s.node.className || s.node.nodeName) : '?').join(',')});
  }
}).observe({type: 'layout-shift', buffered: true});
"""


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("--base", default="http://localhost:8000")
    ap.add_argument("--seconds", type=int, default=12)
    args = ap.parse_args()
    with sync_playwright() as p:
        b = p.chromium.launch()
        for w, h in [(1440, 900), (375, 812)]:
            ctx = b.new_context(viewport={"width": w, "height": h})
            ctx.add_init_script(OBSERVER)
            page = ctx.new_page()
            errs = []
            page.on("console", lambda m: errs.append(f"console.{m.type}: {m.text[:160]}") if m.type == "error" else None)
            page.on("response", lambda r: errs.append(f"HTTP {r.status} {r.url[:160]}") if r.status >= 400 else None)
            page.goto(args.base + "/", wait_until="load")
            page.wait_for_timeout(args.seconds * 1000)
            cls = page.evaluate("window.__cls")
            shifts = page.evaluate("window.__shifts")
            print(f"== {w}px CLS={cls:.4f} shifts={shifts}")
            for e in errs:
                print("  ", e)
            ctx.close()
        b.close()


if __name__ == "__main__":
    main()
