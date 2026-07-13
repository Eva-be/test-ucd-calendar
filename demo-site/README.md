# Demo site — DevOps Pipeline z/OS

Mini-sito statico (HTML/CSS puri, nessuna dipendenza) da mostrare prima della demo live.

## Come aprirlo in locale

Opzione più semplice — apri direttamente il file nel browser:

```
open demo-site/index.html        # macOS
xdg-open demo-site/index.html    # Linux
```

Oppure, per avere URL puliti e link relativi coerenti, servilo con un piccolo web server:

```
cd demo-site
python3 -m http.server 8000
```

e apri `http://localhost:8000`.

## Struttura

- `index.html` — panoramica con il diagramma della pipeline (fasi cliccabili)
- `flusso-generico.html` — le stesse fasi spiegate senza gergo tecnico
- `pipeline-tecnica.html` — dettaglio tecnico step-by-step, con i tool coinvolti
- `personalizzazioni.html` — le 4 personalizzazioni fatte per questo progetto (masticatore, SSO, calendario, approvazione esterna)
- `glossario.html` — sigle e termini
- `assets/style.css` — foglio di stile condiviso (supporta tema chiaro/scuro automatico)

La pagina delle personalizzazioni rimanda anche a `../demo.html` e
`../demo-finestra-rilascio-martedi.md`, già presenti nel repository, come esempio
concreto e interattivo della finestra di rilascio del martedì.
