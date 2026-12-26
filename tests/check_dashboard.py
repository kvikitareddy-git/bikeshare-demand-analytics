"""Optional browser smoke test. Run with Playwright and Chromium installed."""
import csv
import shutil
from pathlib import Path
from tempfile import TemporaryDirectory

import pandas as pd
from playwright.sync_api import sync_playwright

ROOT = Path(__file__).resolve().parents[1]
data = pd.read_csv(ROOT / 'data/hour.csv')
with sync_playwright() as pw, TemporaryDirectory() as tmp:
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    page = browser.new_page(viewport={'width': 1320, 'height': 1040})
    errors = []
    page.on('pageerror', lambda e: errors.append(str(e)))
    page.goto((ROOT / 'reports/dashboard.html').as_uri())
    page.screenshot(path=str(ROOT/'build/preview.png'))
    for year in ['0', '2011', '2012']:
        for day in ['all', '0', '1']:
            page.select_option('#yr', year)
            page.select_option('#days', day)
            d = data if year == '0' else data[data.yr == int(year)-2011]
            if day != 'all':
                d = d[d.workingday == int(day)]
            nums = page.locator('#metrics b').all_text_contents()
            assert nums[0] == f'{d.cnt.sum():,}', nums
            assert nums[2] == f'{d.groupby("hr").cnt.mean().idxmax():02d}:00', nums
            assert page.locator('.bar').count() == 24
            page.locator('.bar').nth(8).click()
            assert '08:00' in page.inner_text('#readout')
            page.locator('.cell').first.click()
            assert 'observations' in page.inner_text('#heatinfo')
            with page.expect_download() as dl:
                page.click('#download')
            dest = Path(tmp)/'export.csv'
            dl.value.save_as(dest)
            with dest.open() as f:
                rows = list(csv.DictReader(f))
                assert sum(int(r['Total rides']) for r in rows) == d.cnt.sum()
    page.click('#reset')
    page.click('#sort')
    assert '2012-09' in page.locator('#months tbody tr').first.inner_text()
    page.click('#testLink')
    assert '39,727' in page.locator('#results').inner_text()
    page.screenshot(path=str(ROOT/'build/test.png'))
    for name in ['shifts', 'quality', 'demand']:
        page.click(f'[data-page="{name}"]')
        if name == 'quality':
            assert '165' in page.inner_text('#qa')
        for width in [320, 390, 760, 1260]:
            page.set_viewport_size({'width':width, 'height':860})
            assert page.evaluate('document.documentElement.scrollWidth <= window.innerWidth'), (name,width)
            if name == 'demand' and width == 390:
                page.screenshot(path=str(ROOT/'build/mobile.png'))
    assert not errors, errors
    print('All filter combinations, exports, navigation and responsive widths passed.')
    browser.close()
