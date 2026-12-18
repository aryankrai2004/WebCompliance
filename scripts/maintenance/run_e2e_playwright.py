"""Full Playwright End-to-End Test Suite (Scenarios 1-7) against live Backend + Frontend + SQLite.

Runs completely isolated using temporary directories for SQLite, evidence, and reports so local user
data in ./local-data is untouched.
"""
from __future__ import annotations

import asyncio
import http.server
import os
import socketserver
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

import httpx
from playwright.async_api import async_playwright

ROOT_DIR = Path(__file__).resolve().parents[2]
BACKEND_DIR = ROOT_DIR / "backend"
FRONTEND_DIR = ROOT_DIR / "frontend"
PYTHON_EXE = BACKEND_DIR / ".venv" / "Scripts" / "python.exe"
ALEMBIC_EXE = BACKEND_DIR / ".venv" / "Scripts" / "alembic.exe"

FIXTURE_HTML = b"""<!DOCTYPE html>
<html lang="en">
<head><title>E2E Health Clinic Portal</title></head>
<body>
  <h1>Welcome Patient Portal</h1>
  <form method="GET" action="/submit">
    <input type="text" name="patient_dob" placeholder="DOB" />
    <button type="submit">Check</button>
  </form>
  <div>We use cookies. <button id="accept-cookies">Accept All</button></div>
</body>
</html>"""


class _FixtureHandler(http.server.BaseHTTPRequestHandler):
    def do_GET(self) -> None:
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        # Deliberately omit Secure, HttpOnly, SameSite, HSTS, CSP to produce real findings/alerts
        self.send_header("Set-Cookie", "e2e_session=demo123; Path=/")
        self.end_headers()
        self.wfile.write(FIXTURE_HTML)

    def log_message(self, format: str, *args: object) -> None:
        return


class _ThreadingHTTPServer(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True


def _wait_http_ok(url: str, timeout: float = 25.0) -> None:
    deadline = time.time() + timeout
    while time.time() < deadline:
        try:
            r = httpx.get(url, timeout=2.0)
            if r.status_code == 200:
                return
        except Exception:
            pass
        time.sleep(0.4)
    raise RuntimeError(f"Service at {url} did not become ready within {timeout}s")


def _spawn_backend(env: dict[str, str], log_file: Path) -> subprocess.Popen[str]:
    with open(log_file, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            [
                str(PYTHON_EXE),
                "-m",
                "uvicorn",
                "app.main:app",
                "--host",
                "127.0.0.1",
                "--port",
                "8000",
            ],
            cwd=str(BACKEND_DIR),
            env=env,
            stdout=lf,
            stderr=subprocess.STDOUT,
            text=True,
        )
    _wait_http_ok("http://127.0.0.1:8000/api/v1/health", timeout=30.0)
    return proc


def _spawn_frontend(log_file: Path) -> subprocess.Popen[str]:
    npm_cmd = "npm.cmd" if os.name == "nt" else "npm"
    with open(log_file, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(
            [npm_cmd, "run", "preview", "--", "--host", "127.0.0.1", "--port", "5173"],
            cwd=str(FRONTEND_DIR),
            stdout=lf,
            stderr=subprocess.STDOUT,
            text=True,
        )
    _wait_http_ok("http://127.0.0.1:5173", timeout=30.0)
    return proc


def _kill_proc_tree(proc: subprocess.Popen[str]) -> None:
    if os.name == "nt":
        subprocess.run(
            ["taskkill", "/PID", str(proc.pid), "/T", "/F"],
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            check=False,
        )
    else:
        proc.terminate()
    try:
        proc.wait(timeout=5)
    except Exception:
        pass


async def run_all_scenarios() -> None:
    fixture_server = _ThreadingHTTPServer(("127.0.0.1", 19001), _FixtureHandler)
    fixture_thread = threading.Thread(target=fixture_server.serve_forever, daemon=True)
    fixture_thread.start()

    with tempfile.TemporaryDirectory() as tmp:
        tmp_path = Path(tmp)
        env = os.environ.copy()
        env["APP_ENV"] = "development"
        env["DATABASE_PATH"] = str(tmp_path / "e2e.sqlite")
        env["SCANS_DIR"] = str(tmp_path / "scans")
        env["EVIDENCE_DIR"] = str(tmp_path / "evidence")
        env["REPORTS_DIR"] = str(tmp_path / "reports")
        env["LOGS_DIR"] = str(tmp_path / "logs")
        env["ALLOW_PRIVATE_IP_TARGETS"] = "true"
        env["ALLOWED_TARGET_PORTS"] = "80,443,19001"
        env["CORS_ORIGINS"] = "http://127.0.0.1:5173"
        env["WORKER_MODE"] = "embedded"

        subprocess.run([str(ALEMBIC_EXE), "upgrade", "head"], cwd=str(BACKEND_DIR), env=env, check=True)

        backend_proc = _spawn_backend(env, tmp_path / "uvicorn.log")
        frontend_proc = _spawn_frontend(tmp_path / "vite.log")
        try:
            async with async_playwright() as p:
                browser = await p.chromium.launch(headless=True)
                context = await browser.new_context(viewport={"width": 1440, "height": 960})
                page = await context.new_page()
                page.on("pageerror", lambda err: print(f"[PAGEERROR] {err}", file=sys.stderr))
                page.on("console", lambda msg: print(f"[CONSOLE {msg.type}] {msg.text}", file=sys.stderr) if msg.type == "error" else None)

                # Check Dashboard loads cleanly when empty (zero 'Unable to load workspace data')
                await page.goto("http://127.0.0.1:5173/", wait_until="networkidle")
                await page.get_by_text("System: Local API OK").wait_for(timeout=10000)
                body_text = await page.locator("body").inner_text()
                assert "Unable to load workspace data" not in body_text, f"Dashboard error: {body_text}"
                print("[PASS] Initial Dashboard loaded cleanly with empty DB & Local API OK")

                # SCENARIO 1: Project creation
                await page.get_by_role("link", name="Projects & Scope").click()
                await page.get_by_placeholder("e.g., Northstar Patient Portal").fill("E2E Clinic Portal")
                await page.get_by_placeholder("https://portal.example.org").fill("http://127.0.0.1:19001")
                await page.get_by_placeholder("portal.example.org, auth.example.org").fill("127.0.0.1")
                await page.get_by_label("Written authorization confirmed for this project target and scope").check()
                await page.get_by_role("button", name="Create Project").click()
                await page.get_by_text("E2E Clinic Portal").wait_for(timeout=10000)
                print("[PASS] Scenario 1: Project created and listed cleanly")

                # SCENARIO 2: Scan creation & execution
                await page.get_by_role("button", name="Configure Scan").first.click()
                await page.get_by_role("button", name="Start Compliance Assessment").click()
                await page.get_by_role("button", name="Begin Assessment").click()
                try:
                    await page.get_by_text("Assessment Complete", exact=False).wait_for(timeout=45000)
                except Exception:
                    scans_dbg = httpx.get("http://127.0.0.1:8000/api/v1/scans", timeout=5.0).text
                    dash_dbg = httpx.get("http://127.0.0.1:8000/api/v1/dashboard/summary", timeout=5.0).text
                    exec_body = await page.locator("body").inner_text()
                    raise RuntimeError(
                        f"Scan did not reach Assessment Complete.\nEXEC_BODY={exec_body[:600]}\nSCANS={scans_dbg[:600]}\nDASH={dash_dbg[:600]}"
                    )
                print("[PASS] Scenario 2: Real scan executed and completed via UI + backend")

                # SCENARIO 3: Dashboard reflects real scan & findings & alerts
                await page.get_by_role("link", name="Dashboard").click()
                await page.wait_for_timeout(1500)
                dash_body = await page.locator("body").inner_text()
                if "Projects & Scans" not in dash_body:
                    dash_dbg = httpx.get("http://127.0.0.1:8000/api/v1/dashboard/summary", timeout=5.0).text
                    raise RuntimeError(
                        f"Dashboard missing Projects & Scans.\nDASH_BODY={dash_body[:1000]}\nAPI_DASH={dash_dbg[:600]}"
                    )
                assert "Unable to load workspace data" not in dash_body, dash_body
                await page.get_by_text("Projects & Scans").wait_for(timeout=10000)
                await page.get_by_text("1 / 1").wait_for(timeout=10000)
                assert "Recent Security Alerts" in dash_body
                print("[PASS] Scenario 3: Dashboard displays real scan metrics, findings, and recent alerts")

                # SCENARIO 4: Alerts generation, acknowledge/resolve, reload persistence
                await page.get_by_role("link", name="Security Alerts").click()
                await page.get_by_role("button", name="Resolve").first.wait_for(timeout=10000)
                await page.get_by_role("button", name="Resolve").first.click()
                await page.get_by_text("RESOLVED", exact=True).first.wait_for(timeout=10000)
                await page.reload(wait_until="networkidle")
                await page.get_by_text("RESOLVED", exact=True).first.wait_for(timeout=10000)
                print("[PASS] Scenario 4: Alerts generated, resolved, and persisted across reload")

                # SCENARIO 5: Notifications unread count, mark all read, reload persistence
                await page.get_by_role("button", name="View notifications").click()
                await page.get_by_text("Notifications (", exact=False).wait_for(timeout=5000)
                await page.get_by_role("button", name="Mark all read").click()
                await page.get_by_text("Notifications (0 unread)").wait_for(timeout=5000)
                await page.reload(wait_until="networkidle")
                await page.get_by_role("button", name="View notifications").click()
                await page.get_by_text("Notifications (0 unread)").wait_for(timeout=5000)
                await page.get_by_role("button", name="View notifications").click()
                print("[PASS] Scenario 5: Notifications created, marked read, and persisted across reload")

                # SCENARIO 7: Reports generation and export endpoints
                await page.get_by_role("link", name="Reports").click()
                await page.get_by_role("button", name="Generate Report").click()
                await page.get_by_role("button", name="Download PDF").wait_for(timeout=15000)
                reports_data = httpx.get("http://127.0.0.1:8000/api/v1/reports", timeout=5.0).json()
                assert len(reports_data) >= 1
                rep_id = reports_data[0]["id"]
                for fmt in ("pdf", "xlsx", "json", "csv"):
                    dl = httpx.get(
                        f"http://127.0.0.1:8000/api/v1/reports/{rep_id}/download?format={fmt}",
                        timeout=5.0,
                    )
                    assert dl.status_code == 200 and len(dl.content) > 0, f"Failed {fmt} download"
                print("[PASS] Scenario 7: Report generated and PDF/XLSX/JSON/CSV downloads verified")

                # SCENARIO 6: Retest + Backend Restart + History Persistence
                await page.get_by_role("link", name="Scan History").click()
                await page.get_by_role("button", name="Retest").first.click()
                await page.get_by_text("Assessment Complete", exact=False).wait_for(timeout=45000)

                # Restart backend server completely to verify SQLite persistence
                backend_proc.terminate()
                backend_proc.wait(timeout=10)
                backend_proc = _spawn_backend(env, tmp_path / "uvicorn_restarted.log")

                await page.get_by_role("link", name="Scan History").click()
                await page.reload(wait_until="networkidle")
                rows = await page.locator("tbody tr").count()
                assert rows >= 2, f"Expected >= 2 persisted scans after backend restart, found {rows}"
                print("[PASS] Scenario 6: Multiple historical scans persisted cleanly across backend restart")

                # Also confirm Governance control dropdown is populated cleanly (was empty in broken screenshot!)
                await page.get_by_role("link", name="Manual Evidence & DSAR").click()
                await page.get_by_text("Manual Governance, Evidence & DSAR Tracking").wait_for(timeout=10000)
                ctrl_options = await page.get_by_label("Compliance Control").locator("option").count()
                assert ctrl_options >= 40, f"Expected >= 40 control options in Governance dropdown, got {ctrl_options}"
                print(f"[PASS] Governance control dropdown populated with {ctrl_options} controls cleanly")

                await browser.close()
        finally:
            _kill_proc_tree(frontend_proc)
            _kill_proc_tree(backend_proc)
            fixture_server.shutdown()


if __name__ == "__main__":
    try:
        asyncio.run(run_all_scenarios())
    except Exception as exc:
        print(f"E2E FAILED: {exc}", file=sys.stderr)
        sys.exit(1)
