"""Start a private server over loopback and drive the UI with Chromium."""
import os
import socket
import subprocess
import sys
import tempfile
import time
import urllib.request
from pathlib import Path
from playwright.sync_api import sync_playwright, expect

ROOT=Path(__file__).resolve().parents[1]
with tempfile.TemporaryDirectory() as data, socket.socket() as sock:
    sock.bind(("127.0.0.1",0)); port=sock.getsockname()[1]; sock.close()
    env={**os.environ,"NINEANTRA_DATA":data}
    url=f"http://127.0.0.1:{port}"
    with tempfile.TemporaryFile() as log:
        process=subprocess.Popen([sys.executable,"-m","uvicorn","nineantra.api:create_app","--factory","--host","127.0.0.1","--port",str(port)],cwd=ROOT,env=env,stdout=log,stderr=log)
        try:
            for _ in range(100):
                try:
                    with urllib.request.urlopen(url+"/api/status",timeout=1): break
                except OSError: time.sleep(.1)
            else: raise RuntimeError("Server did not start")
            with sync_playwright() as p:
                browser=p.chromium.launch(executable_path=os.environ.get("CHROMIUM_PATH","/usr/bin/chromium"),args=["--no-sandbox"])
                page=browser.new_page(viewport={"width":1280,"height":900})
                failures=[]; external=[]
                page.on("pageerror",lambda e:failures.append(str(e)))
                page.on("request",lambda r:external.append(r.url) if not r.url.startswith(url) else None)
                page.goto(url); expect(page.locator("#total")).to_have_text("0 records")
                page.locator("#count").fill("55")
                page.locator("#generate").click()
                expect(page.locator("#total")).to_have_text("55 records")
                page.locator("#migrate").click()
                expect(page.locator("#state")).to_contain_text("matches the current source")
                page.locator("#policies tr").first.click()
                expect(page.locator("#details")).to_contain_text("Normalized target")
                expect(page.locator("#details")).to_contain_text("Migrated")
                page.locator("#next").click()
                expect(page.locator("#page")).to_have_text("51–55 of 55")
                page.locator("#search").fill("POL-000001")
                expect(page.locator("#total")).to_have_text("1 records")
                page.locator("#policies tr").first.click()
                expect(page.locator("#details")).to_contain_text("POL-000001")
                page.locator("#date").fill("2025-01-01")
                expect(page.locator("#details")).to_contain_text("Effective premium")
                assert not failures, failures
                assert not external, external
                if os.environ.get("NINEANTRA_SCREENSHOT"): page.screenshot(path=os.environ["NINEANTRA_SCREENSHOT"],full_page=True)
                browser.close()
                print("PASS browser: synthetic generation, migration, detail, pagination, search, date selection; no external requests or page errors")
        finally:
            process.terminate()
            try: process.wait(timeout=5)
            except subprocess.TimeoutExpired: process.kill(); process.wait()
