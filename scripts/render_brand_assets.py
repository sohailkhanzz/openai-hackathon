"""Render the original TrialBridge glyph at favicon size and in the sharing graphic."""
from pathlib import Path

from playwright.sync_api import sync_playwright

from src.config import ROOT

ASSETS = ROOT / "web/public/brand"

def main() -> None:
    with sync_playwright() as playwright:
        browser = playwright.chromium.launch(channel="msedge", headless=True, args=["--disable-background-networking"])
        page = browser.new_page(viewport={"width": 32, "height": 32}, device_scale_factor=1)
        svg = (ASSETS / "favicon.svg").read_text(encoding="utf-8")
        page.set_content(f'<style>body{{margin:0}}svg{{width:32px;height:32px;display:block}}</style>{svg}')
        page.screenshot(path=str(ASSETS / "favicon.png"), omit_background=True)
        page.set_viewport_size({"width": 1200, "height": 630})
        page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
        page.evaluate("""(svg) => {
          const panel=document.createElement('main');
          panel.setAttribute('style','height:630px;padding:78px;display:grid;align-content:center;gap:22px;background:radial-gradient(ellipse at 12% 15%,var(--accent-soft),transparent 57%),var(--bg)');
          panel.innerHTML='<div style="width:100px;height:100px">'+svg+'</div><h1 style="font-size:90px;line-height:1;letter-spacing:-.04em">TrialBridge</h1><p style="font-size:32px;color:var(--text-muted)">Clinical trial pre-screening with traceable evidence</p><span style="font:600 16px var(--font-mono);color:var(--clinical)">SYNTHETIC DATA • COORDINATOR REVIEW</span>';
          document.body.replaceChildren(panel);
          const mark=panel.querySelector('svg'); mark.setAttribute('width','100'); mark.setAttribute('height','100');
        }""", svg)
        page.evaluate("document.fonts.ready")
        page.screenshot(path=str(ASSETS / "og.png"))
        browser.close()

if __name__ == "__main__":
    main()
