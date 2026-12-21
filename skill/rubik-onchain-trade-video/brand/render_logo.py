"""Render brand/rubik_icon.svg to a 512 px PNG and write assets/rubik_logo.js (data URL)."""
import base64, pathlib, sys
from playwright.sync_api import sync_playwright
here = pathlib.Path(__file__).resolve().parent
svg = (here / 'rubik_icon.svg').read_text()
png = here / 'rubik_icon_512.png'
with sync_playwright() as p:
    b = p.chromium.launch(); pg = b.new_page(viewport={'width': 512, 'height': 512})
    pg.set_content(f'<html><body style="margin:0;background:transparent">{svg}</body></html>')
    pg.locator('svg').screenshot(path=str(png), omit_background=True); b.close()
url = 'data:image/png;base64,' + base64.b64encode(png.read_bytes()).decode()
(here.parent / 'assets' / 'rubik_logo.js').write_text(f'window.RUBIK_LOGO = "{url}";\n')
print('ok', png, png.stat().st_size)
