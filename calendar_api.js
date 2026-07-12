#!/usr/bin/env node
/*
 * Versione Node.js di calendar_api.py: stessa API, stessa logica, stesso
 * demo.html (le due implementazioni sono intercambiabili — usa quella che
 * preferisci in base allo stack della tua landing page).
 *
 * Solo moduli nativi di Node (http/fs/url) + fetch globale (Node >= 18):
 * nessuna dipendenza npm da installare.
 *
 * Avvio:
 *   node calendar_api.js [--port 8765]
 *
 * Endpoint
 *
 *   GET  /api/plan?year=2026&month=7
 *        -> piano delle finestre di blackout (dry-run, nessuna chiamata a UCD)
 *
 *   POST /api/apply
 *        body JSON: {
 *          "year": 2026, "month": 7,
 *          "server": "https://ucd.example.com:8443",
 *          "app": "MyApp", "env": "Production",
 *          "token": "..."
 *        }
 *        -> applica davvero i blackout via REST su IBM DevOps Deploy
 *
 *   GET  /  -> serve demo.html (stessa cartella)
 *
 * CORS aperto (Access-Control-Allow-Origin: *) per semplicita' di demo:
 * non usarlo cosi' com'e' in produzione, e non digitare il token davanti
 * al pubblico durante la presentazione.
 */
const http = require("http");
const fs = require("fs");
const path = require("path");

const OPEN_WEEKDAY = 2; // martedi (Date#getDay(): domenica = 0)
const OPEN_START_HOUR = 8;
const OPEN_END_HOUR = 18;

// TODO: CONFERMA questo endpoint per la tua versione 8.2 (vedi
// configure_calendar.py per le istruzioni: udclient help oppure Network
// tab del browser).
const BLACKOUT_ENDPOINT_TEMPLATE = (server, app, env) =>
  `${server.replace(/\/+$/, "")}/rest/deploy/application/${app}/environment/${env}/maintenanceBlackout`;

function monthBounds(year, month) {
  const start = new Date(year, month - 1, 1, 0, 0, 0, 0);
  const end = new Date(year, month, 1, 0, 0, 0, 0); // primo istante del mese dopo
  return [start, end];
}

function addDays(d, n) {
  const copy = new Date(d);
  copy.setDate(copy.getDate() + n);
  return copy;
}

function openWindows(start, end) {
  const windows = [];
  let day = new Date(start);
  while (day < end) {
    if (day.getDay() === OPEN_WEEKDAY) {
      const openStart = new Date(day);
      openStart.setHours(OPEN_START_HOUR, 0, 0, 0);
      const openEnd = new Date(day);
      openEnd.setHours(OPEN_END_HOUR, 0, 0, 0);
      windows.push([openStart, openEnd]);
    }
    day = addDays(day, 1);
  }
  return windows;
}

function blackoutWindows(start, end) {
  const opens = openWindows(start, end);
  const blackouts = [];
  let cursor = new Date(start);
  for (const [openStart, openEnd] of opens) {
    if (cursor < openStart) blackouts.push([new Date(cursor), new Date(openStart)]);
    if (openEnd > cursor) cursor = new Date(openEnd);
  }
  if (cursor < end) blackouts.push([cursor, new Date(end)]);
  return blackouts;
}

function pad(n) {
  return String(n).padStart(2, "0");
}

function fmt(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())} ${pad(d.getHours())}:${pad(d.getMinutes())}`;
}

function isoLocal(d) {
  return `${d.getFullYear()}-${pad(d.getMonth() + 1)}-${pad(d.getDate())}T${pad(d.getHours())}:${pad(d.getMinutes())}:${pad(d.getSeconds())}`;
}

function buildPayload(name, start, end) {
  return { name, start: isoLocal(start), end: isoLocal(end) };
}

function planPayload(year, month) {
  const [start, end] = monthBounds(year, month);
  const windows = blackoutWindows(start, end);
  return {
    year,
    month,
    open_weekday: OPEN_WEEKDAY,
    open_start_hour: OPEN_START_HOUR,
    open_end_hour: OPEN_END_HOUR,
    windows: windows.map(([s, e]) => ({ start: fmt(s), end: fmt(e) })),
  };
}

async function applyWindows(year, month, server, app, env, token) {
  const [start, end] = monthBounds(year, month);
  const windows = blackoutWindows(start, end);
  const url = BLACKOUT_ENDPOINT_TEMPLATE(server, app, env);

  const results = [];
  let i = 0;
  for (const [s, e] of windows) {
    i += 1;
    const name = `Blocco-auto-${pad(i)}-${s.getFullYear()}${pad(s.getMonth() + 1)}${pad(s.getDate())}${pad(s.getHours())}${pad(s.getMinutes())}`;
    const payload = buildPayload(name, s, e);
    try {
      const resp = await fetch(url, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          Authorization: `Bearer ${token}`,
        },
        body: JSON.stringify(payload),
      });
      const ok = resp.ok;
      const detail = ok ? null : (await resp.text()).slice(0, 300);
      results.push({ name, start: fmt(s), end: fmt(e), ok, status_code: resp.status, detail });
    } catch (err) {
      results.push({ name, start: fmt(s), end: fmt(e), ok: false, status_code: null, detail: String(err) });
    }
  }
  return { url, results };
}

function sendJson(res, status, payload) {
  const body = JSON.stringify(payload);
  res.writeHead(status, {
    "Content-Type": "application/json",
    "Access-Control-Allow-Origin": "*",
    "Content-Length": Buffer.byteLength(body),
  });
  res.end(body);
}

function serveStatic(res, filename, contentType) {
  const filePath = path.join(__dirname, filename);
  fs.readFile(filePath, (err, body) => {
    if (err) {
      res.writeHead(404);
      res.end();
      return;
    }
    res.writeHead(200, { "Content-Type": contentType, "Content-Length": body.length });
    res.end(body);
  });
}

function readBody(req) {
  return new Promise((resolve, reject) => {
    let data = "";
    req.on("data", (chunk) => (data += chunk));
    req.on("end", () => resolve(data));
    req.on("error", reject);
  });
}

const server = http.createServer(async (req, res) => {
  const url = new URL(req.url, `http://${req.headers.host}`);

  if (req.method === "OPTIONS") {
    res.writeHead(204, {
      "Access-Control-Allow-Origin": "*",
      "Access-Control-Allow-Methods": "GET, POST, OPTIONS",
      "Access-Control-Allow-Headers": "Content-Type",
    });
    res.end();
    return;
  }

  if (req.method === "GET" && url.pathname === "/api/plan") {
    const year = Number(url.searchParams.get("year"));
    const month = Number(url.searchParams.get("month"));
    if (!year || !month) {
      sendJson(res, 400, { error: "parametri year/month mancanti o non validi" });
      return;
    }
    sendJson(res, 200, planPayload(year, month));
    return;
  }

  if (req.method === "GET" && (url.pathname === "/" || url.pathname === "/demo.html")) {
    serveStatic(res, "demo.html", "text/html; charset=utf-8");
    return;
  }

  if (req.method === "POST" && url.pathname === "/api/apply") {
    try {
      const raw = await readBody(req);
      const body = JSON.parse(raw || "{}");
      const { year, month, server: ucdServer, app, env, token } = body;
      if (!year || !month || !ucdServer || !app || !env || !token) {
        sendJson(res, 400, { error: "body JSON non valido: servono year, month, server, app, env, token" });
        return;
      }
      const result = await applyWindows(Number(year), Number(month), ucdServer, app, env, token);
      sendJson(res, 200, result);
    } catch (err) {
      sendJson(res, 400, { error: `body JSON non valido: ${err.message}` });
    }
    return;
  }

  res.writeHead(404);
  res.end();
});

const portArgIndex = process.argv.indexOf("--port");
const port = portArgIndex !== -1 ? Number(process.argv[portArgIndex + 1]) : 8765;

server.listen(port, () => {
  console.log(`Calendar API in ascolto su http://localhost:${port}`);
  console.log(`Landing page di esempio: http://localhost:${port}/`);
});
