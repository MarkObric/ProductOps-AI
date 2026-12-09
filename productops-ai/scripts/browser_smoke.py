import os
import socket
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from playwright.sync_api import sync_playwright


@contextmanager
def server():
    with tempfile.TemporaryDirectory() as temp:
        with socket.socket() as sock:
            sock.bind(("127.0.0.1", 0))
            port = sock.getsockname()[1]
        cmd = [
            os.environ.get("APP_PYTHON", sys.executable),
            "-m",
            "streamlit",
            "run",
            "app.py",
            "--server.port",
            str(port),
        ]
        proc = subprocess.Popen(cmd, env={**os.environ, "PRODUCTOPS_HOME": temp})
        try:
            for attempt in range(100):
                if proc.poll() is not None:
                    raise RuntimeError("Streamlit exited")
                try:
                    with socket.create_connection(("127.0.0.1", port), timeout=1):
                        break
                except OSError:
                    time.sleep(0.2)
            else:
                raise TimeoutError("Startup timed out")
            yield f"http://127.0.0.1:{port}"
        finally:
            proc.terminate()
            proc.wait(timeout=15)


with server() as url, sync_playwright() as w:
    b = w.chromium.launch(executable_path=os.environ.get("CHROME"))
    p = b.new_page(viewport={"width": 1440, "height": 1050}, device_scale_factor=1)
    p.set_default_timeout(12000)
    p.goto(url)

    def until(t):
        p.get_by_text(t, exact=False).first.wait_for(state="visible")
        p.wait_for_timeout(470)

    def click(t):
        p.get_by_text(t, exact=True).first.click()
        p.wait_for_timeout(520)

    def snap(n):
        assert not p.locator("[data-testid=stException]").count()
        p.wait_for_timeout(600)
        p.screenshot(path="docs/demo/" + n + ".png")
        print("Captured", n, flush=True)

    try:
        until("Sprint progress")
        until("Remaining")
        snap("overview")
        click("Daily Briefing")
        until("Priorities for today")
        click("Refresh briefing")
        until("BOOK-103")
        snap("briefing")
        click("Backlog")
        until("Story review")
        snap("board")
        click("Story review")
        until("Generate improvement")
        click("Generate improvement")
        until("Send to approvals")
        snap("review")
        click("Change Impact")
        until("Analyze impact")
        click("Analyze impact")
        until("Confirmed graph links")
        p.get_by_text("Confirmed graph links", exact=True).first.scroll_into_view_if_needed()
        p.get_by_text("Confirmed graph links", exact=True).first.evaluate(
            "e=>e.scrollIntoView({block:'start'})"
        )
        p.wait_for_timeout(700)
        snap("impact")
        click("Send to approvals")
        until("Decision rationale")
        p.get_by_label("Decision rationale").fill("Approve inclusive boundary for the pilot.")
        p.get_by_label("Decision rationale").press("Enter")
        p.wait_for_timeout(500)
        click("Approve locally")
        until("Applied locally")
        snap("decision")
        click("Requirements")
        until("Traceability")
        click("Dependency Graph")
        until("Inspect artifact")
        click("AI Copilot")
        until("Ask copilot")
        click("Ask copilot")
        until("Snapshot evidence")
        click("Integrations and Settings")
        until("Clear demo decisions")
        click("Clear demo decisions, proposals, runs and snapshots")
        click("Reset demo")
        until("BookFlow reset")
        print("PASS", flush=True)
    except Exception:
        print(p.locator("body").inner_text()[:2700])
        Path(".runtime").mkdir(exist_ok=True)
        p.screenshot(path=".runtime/browser-failure.png")
        raise
    finally:
        b.close()
