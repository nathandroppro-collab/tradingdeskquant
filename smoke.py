"""Run against isolated SQLite storage and restart the API between checks."""
import json
import shutil
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path
from urllib.request import urlopen
from playwright.sync_api import sync_playwright

url = 'http://127.0.0.1:18761'


@contextmanager
def server(folder):
    proc = subprocess.Popen([sys.executable,'-m','uvicorn','app:app','--port','18761',
                             '--log-level','warning'], cwd=folder)
    try:
        for _ in range(50):
            assert proc.poll() is None
            try:
                with urlopen(url+'/api/session') as response:
                    assert json.load(response)['synthetic']
                break
            except OSError:
                time.sleep(.1)
        else:
            raise TimeoutError()
        yield
    finally:
        proc.terminate()
        proc.wait()


with tempfile.TemporaryDirectory() as tmp, sync_playwright() as pw:
    for item in ['web','app.py','engine.py','replay.py']:
        (Path(tmp)/item).symlink_to(Path(item).resolve())
    browser = pw.chromium.launch(executable_path=shutil.which('chromium'))
    for width,height in [(1366,768),(1920,1080),(390,844)]:
        page = browser.new_page(viewport=dict(width=width,height=height))
        page.set_default_timeout(4000)
        errors = []
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('**/*',lambda route: route.continue_() if route.request.url.startswith(url+'/') else route.abort())
        with server(tmp):
            page.goto(url)
            page.wait_for_selector('#estimate span')
            page.keyboard.press('Control+k')
            assert page.evaluate("document.activeElement.id") == 'search'
            page.fill('#search','BTC')
            assert page.locator('#scanner button').count()==1
            page.fill('#search','HELP OF03')
            page.press('#search','Enter')
            page.click('dialog button')
            page.fill('#lots','-1')
            page.wait_for_selector('#error')
            page.click('#reset')
            for i,asset in enumerate(['EUR/USD','DEMO100','BTC/USD']):
                page.locator('#scanner button').nth(i).click()
                page.wait_for_selector('#estimate span')
                page.click('#add')
                page.locator('tbody tr').filter(has_text=asset).wait_for()
            assert page.evaluate("document.documentElement.scrollWidth<=innerWidth")
            page.click('#save')
            page.wait_for_function("document.querySelector('#history').value.length===12")
            uid = page.input_value('#history')
        with server(tmp):
            page.reload()
            page.select_option('#history',uid)
            page.wait_for_selector('tbody tr:nth-child(4)')
            with page.expect_download() as download:
                page.click('#export')
            data = json.loads(download.value.path().read_text())
            assert data['result']['total'][0]['usd']=='322.00'
            assert data['result']['total'][1]['usd']=='-5678.00'
            page.click("a[href=\"history.html\"]")
            page.click("#run")
            page.wait_for_selector("#cursor")
            page.locator("#cursor").press("End")
            assert page.locator("tbody tr:last-child td:last-child").inner_text()=="3"
            assert not errors,errors
            print(width,height,'OK')
        page.close()
