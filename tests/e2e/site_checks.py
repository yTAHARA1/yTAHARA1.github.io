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
