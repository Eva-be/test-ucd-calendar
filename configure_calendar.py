#!/usr/bin/env python3
"""
Genera (e opzionalmente applica via REST API) le finestre di blackout
necessarie per lasciare aperta ai deploy la sola finestra "martedi 8-18"
per il mese indicato, su IBM DevOps Deploy (ex UrbanCode Deploy).

Il calendario di IBM DevOps Deploy modella solo blackout (bloccati), non
finestre aperte: lo script calcola quindi il complementare della finestra
desiderata e lo accorpa in intervalli contigui (invece di una entry per
ogni singolo giorno bloccato), riducendo il numero di chiamate API.

USO

  1) Dry-run: stampa solo il piano, nessuna chiamata API.

       python3 configure_calendar.py --year 2026 --month 7

  2) Applicazione reale via REST:

       python3 configure_calendar.py --year 2026 --month 7 --apply \
           --server https://ucd.example.com:8443 \
           --app "MyApp" --env "Production" \
           --token "$UCD_TOKEN"

PRIMA DI USARE --apply (versione target: IBM DevOps Deploy 8.2)

La risorsa REST per i blackout si chiama "maintenanceBlackout" (non solo
"blackout"), ma il path esatto puo' comunque variare. Il modo piu' rapido
e affidabile per confermarlo sul TUO server 8.2, prima della demo, e' uno
dei due:

  A) udclient (client CLI ufficiale, scaricabile dal server su
     https://<server>/cli/udclient.jar):

       udclient -weburl https://<server>:<porta> \
           -username <user> -password <pass> \
           help | grep -i -E "blackout|calendar"

     Ti stampa i comandi esatti generati live dalla tua installazione:
     zero ambiguita' di versione.

  B) Crea UN blackout a mano dalla UI (Application > Environments >
     [ambiente] > Calendar > Add Blackout), apri gli strumenti
     sviluppatore del browser (F12) > tab Network mentre lo salvi, trova
     la request POST/PUT verso /rest/... e usa "Copy as cURL" per vedere
     URL, metodo, header e payload esatti.

  Poi aggiorna BLACKOUT_ENDPOINT_TEMPLATE e build_payload() qui sotto di
  conseguenza.
"""
import argparse
import calendar
import datetime as dt
import sys

OPEN_WEEKDAY = 1  # martedi (lunedi = 0)
OPEN_START_HOUR = 8
OPEN_END_HOUR = 18

# TODO: CONFERMA questo endpoint per la tua versione 8.2 (vedi istruzioni
# sopra: udclient help oppure Network tab). "maintenanceBlackout" e' il
# nome noto della risorsa REST in IBM DevOps Deploy, ma il path completo
# (nesting sotto environment, query params, ecc.) va verificato.
BLACKOUT_ENDPOINT_TEMPLATE = (
    "{server}/rest/deploy/application/{app}/environment/{env}/maintenanceBlackout"
)


def month_bounds(year: int, month: int):
    start = dt.datetime(year, month, 1)
    days_in_month = calendar.monthrange(year, month)[1]
    end = start + dt.timedelta(days=days_in_month)  # primo istante del mese dopo
    return start, end


def open_windows(start: dt.datetime, end: dt.datetime):
    windows = []
    day = start
    while day < end:
        if day.weekday() == OPEN_WEEKDAY:
            windows.append((
                day.replace(hour=OPEN_START_HOUR),
                day.replace(hour=OPEN_END_HOUR),
            ))
        day += dt.timedelta(days=1)
    return windows


def blackout_windows(start: dt.datetime, end: dt.datetime):
    """Finestre bloccate = complementare delle finestre aperte, accorpate."""
    opens = open_windows(start, end)
    blackouts = []
    cursor = start
    for open_start, open_end in opens:
        if cursor < open_start:
            blackouts.append((cursor, open_start))
        cursor = max(cursor, open_end)
    if cursor < end:
        blackouts.append((cursor, end))
    return blackouts


def fmt(d: dt.datetime) -> str:
    return d.strftime("%Y-%m-%d %H:%M")


def build_payload(name: str, start: dt.datetime, end: dt.datetime) -> dict:
    return {
        "name": name,
        "start": start.strftime("%Y-%m-%dT%H:%M:%S"),
        "end": end.strftime("%Y-%m-%dT%H:%M:%S"),
    }


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--year", type=int, required=True)
    parser.add_argument("--month", type=int, required=True)
    parser.add_argument("--apply", action="store_true", help="Esegue davvero le chiamate REST (default: dry-run)")
    parser.add_argument("--server", help="Es. https://ucd.example.com:8443")
    parser.add_argument("--app", help="Nome applicazione")
    parser.add_argument("--env", help="Nome ambiente")
    parser.add_argument("--token", help="Token/Bearer per l'autenticazione")
    args = parser.parse_args()

    start, end = month_bounds(args.year, args.month)
    windows = blackout_windows(start, end)

    print(f"Finestra aperta ai deploy: ogni martedi {OPEN_START_HOUR}:00-{OPEN_END_HOUR}:00")
    print(f"Blackout da creare per {args.year}-{args.month:02d}: {len(windows)} finestre (accorpate)\n")
    for i, (s, e) in enumerate(windows, 1):
        print(f"  {i:2d}. {fmt(s)}  ->  {fmt(e)}")

    if not args.apply:
        print("\n(dry-run: nessuna chiamata API eseguita. Aggiungi --apply per creare i blackout.)")
        return

    missing = [flag for flag, val in (("--server", args.server), ("--app", args.app), ("--env", args.env), ("--token", args.token)) if not val]
    if missing:
        sys.exit(f"Per --apply servono anche: {', '.join(missing)}")

    import requests  # import qui per non richiederlo in modalita' dry-run

    session = requests.Session()
    session.headers["Authorization"] = f"Bearer {args.token}"
    url = BLACKOUT_ENDPOINT_TEMPLATE.format(server=args.server.rstrip("/"), app=args.app, env=args.env)

    print()
    for i, (s, e) in enumerate(windows, 1):
        name = f"Blocco-auto-{i:02d}-{s.strftime('%Y%m%d%H%M')}"
        payload = build_payload(name, s, e)
        resp = session.post(url, json=payload)
        status = "OK" if resp.ok else f"ERRORE {resp.status_code}: {resp.text[:200]}"
        print(f"  [{i:2d}/{len(windows)}] {name}: {status}")


if __name__ == "__main__":
    main()
