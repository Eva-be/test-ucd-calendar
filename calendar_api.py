#!/usr/bin/env python3
"""
Espone via HTTP la logica di configure_calendar.py, cosi' una landing page
della demo puo' generare/applicare il piano dei blackout con una fetch()
dal browser, invece di lanciare lo script da terminale.

Avvio:
    python3 calendar_api.py [--port 8765]

Endpoint

  GET  /api/plan?year=2026&month=7
       -> piano delle finestre di blackout (dry-run, nessuna chiamata a UCD)

  POST /api/apply
       body JSON: {
         "year": 2026, "month": 7,
         "server": "https://ucd.example.com:8443",
         "app": "MyApp", "env": "Production",
         "token": "..."
       }
       -> applica davvero i blackout via REST su IBM DevOps Deploy e
          ritorna l'esito di ogni chiamata

  GET  /  -> serve demo.html (landing page di esempio, stessa cartella)

CORS e' aperto (Access-Control-Allow-Origin: *) per semplicita' di demo:
non usarlo cosi' com'e' in produzione, e non esporre --token nel browser
di fronte al pubblico durante la presentazione.
"""
import argparse
import json
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlparse, parse_qs

from configure_calendar import (
    month_bounds,
    blackout_windows,
    fmt,
    build_payload,
    BLACKOUT_ENDPOINT_TEMPLATE,
    OPEN_WEEKDAY,
    OPEN_START_HOUR,
    OPEN_END_HOUR,
)

STATIC_DIR = Path(__file__).parent


def plan_payload(year: int, month: int) -> dict:
    start, end = month_bounds(year, month)
    windows = blackout_windows(start, end)
    return {
        "year": year,
        "month": month,
        "open_weekday": OPEN_WEEKDAY,
        "open_start_hour": OPEN_START_HOUR,
        "open_end_hour": OPEN_END_HOUR,
        "windows": [{"start": fmt(s), "end": fmt(e)} for s, e in windows],
    }


def apply_windows(year: int, month: int, server: str, app: str, env: str, token: str) -> dict:
    import requests

    start, end = month_bounds(year, month)
    windows = blackout_windows(start, end)
    url = BLACKOUT_ENDPOINT_TEMPLATE.format(server=server.rstrip("/"), app=app, env=env)

    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {token}"

    results = []
    for i, (s, e) in enumerate(windows, 1):
        name = f"Blocco-auto-{i:02d}-{s.strftime('%Y%m%d%H%M')}"
        payload = build_payload(name, s, e)
        try:
            resp = session.post(url, json=payload, timeout=15)
            results.append({
                "name": name,
                "start": fmt(s),
                "end": fmt(e),
                "ok": resp.ok,
                "status_code": resp.status_code,
                "detail": None if resp.ok else resp.text[:300],
            })
        except requests.RequestException as exc:
            results.append({
                "name": name,
                "start": fmt(s),
                "end": fmt(e),
                "ok": False,
                "status_code": None,
                "detail": str(exc),
            })
    return {"url": url, "results": results}


class Handler(BaseHTTPRequestHandler):
    def _send_json(self, status: int, payload: dict):
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _serve_static(self, filename: str, content_type: str):
        path = STATIC_DIR / filename
        if not path.exists():
            self.send_response(404)
            self.end_headers()
            return
        body = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_OPTIONS(self):
        self.send_response(204)
        self.send_header("Access-Control-Allow-Origin", "*")
        self.send_header("Access-Control-Allow-Methods", "GET, POST, OPTIONS")
        self.send_header("Access-Control-Allow-Headers", "Content-Type")
        self.end_headers()

    def do_GET(self):
        parsed = urlparse(self.path)
        if parsed.path == "/api/plan":
            qs = parse_qs(parsed.query)
            try:
                year = int(qs["year"][0])
                month = int(qs["month"][0])
            except (KeyError, ValueError, IndexError):
                self._send_json(400, {"error": "parametri year/month mancanti o non validi"})
                return
            self._send_json(200, plan_payload(year, month))
            return

        if parsed.path in ("/", "/demo.html"):
            self._serve_static("demo.html", "text/html; charset=utf-8")
            return

        self.send_response(404)
        self.end_headers()

    def do_POST(self):
        parsed = urlparse(self.path)
        if parsed.path != "/api/apply":
            self.send_response(404)
            self.end_headers()
            return

        length = int(self.headers.get("Content-Length", 0))
        try:
            body = json.loads(self.rfile.read(length) or b"{}")
            year = int(body["year"])
            month = int(body["month"])
            server = body["server"]
            app = body["app"]
            env = body["env"]
            token = body["token"]
        except (KeyError, ValueError, json.JSONDecodeError):
            self._send_json(400, {"error": "body JSON non valido: servono year, month, server, app, env, token"})
            return

        self._send_json(200, apply_windows(year, month, server, app, env, token))

    def log_message(self, format, *args):
        pass  # silenzia il log di default: usiamo l'output della demo stessa


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--port", type=int, default=8765)
    args = parser.parse_args()

    httpd = ThreadingHTTPServer(("0.0.0.0", args.port), Handler)
    print(f"Calendar API in ascolto su http://localhost:{args.port}")
    print(f"Landing page di esempio: http://localhost:{args.port}/")
    httpd.serve_forever()


if __name__ == "__main__":
    main()
