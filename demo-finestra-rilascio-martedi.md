# Demo: finestra di rilascio con IBM DevOps Deploy — solo martedì 8:00–18:00

## Obiettivo
Mostrare come usare il Calendar / Maintenance Blackout di IBM DevOps Deploy
(ex UrbanCode Deploy) per garantire che i deploy su un ambiente possano
avvenire **esclusivamente** il martedì, dalle 8:00 alle 18:00.

## Il concetto chiave da spiegare al pubblico
Il calendario di IBM DevOps Deploy non modella "finestre aperte" (una
allow-list): modella **blackout window**, cioè intervalli in cui i deploy
sono bloccati. Non c'è un modo diretto per dire "apri solo qui" — bisogna
ragionare al contrario: si blocca tutto il tempo tranne la finestra che si
vuole lasciare libera. Il risultato netto è equivalente a un'allow-list,
ottenuto per complemento.

Percorso UI: **Application > Environments > [ambiente] > Calendar > Add
Blackout**. Il blackout è impostato per singola coppia
applicazione/ambiente: se servono più ambienti va ripetuto per ciascuno.

## Passo 1 — finestre di blackout necessarie
Finestra da lasciare aperta: martedì 08:00–18:00, ricorrente ogni settimana.
Tutto il resto va bloccato:

| # | Giorno    | Da    | A     | Ricorrenza  |
|---|-----------|-------|-------|-------------|
| 1 | Lunedì    | 00:00 | 24:00 | Settimanale |
| 2 | Martedì   | 00:00 | 08:00 | Settimanale |
| 3 | Martedì   | 18:00 | 24:00 | Settimanale |
| 4 | Mercoledì | 00:00 | 24:00 | Settimanale |
| 5 | Giovedì   | 00:00 | 24:00 | Settimanale |
| 6 | Venerdì   | 00:00 | 24:00 | Settimanale |
| 7 | Sabato    | 00:00 | 24:00 | Settimanale |
| 8 | Domenica  | 00:00 | 24:00 | Settimanale |

Se la tua versione supporta la selezione multipla di giorni della settimana
in un'unica regola di ricorrenza, puoi accorpare le righe 1 e 4-8 (tutti i
giorni tranne martedì, full-day) in una sola blackout ricorrente su
[Lun, Mer, Gio, Ven, Sab, Dom]. Altrimenti crea una entry per ciascun
giorno, come in tabella.

## Passo 2 — procedura da mostrare live
1. Vai su **Applications** e apri l'applicazione target.
2. Tab **Environments**, seleziona l'ambiente (es. "Production").
3. Tab **Calendar** (in alcune versioni "Maintenance Blackout").
4. Clicca **Add Blackout**.
5. Compila la prima entry (es. Lunedì full-day):
   - Name: `Blocco-Lunedi`
   - Start: prossimo lunedì, 00:00
   - End: stesso giorno, 23:59 (o 24:00 se disponibile)
   - Recurrence: Weekly, giorno = Monday, nessuna data di fine
6. Salva, poi ripeti per le righe 2-8 della tabella (`Blocco-Martedi-Mattina`,
   `Blocco-Martedi-Sera`, `Blocco-Mercoledi`, ...).
7. A fine configurazione, la vista calendario dell'ambiente mostra
   graficamente un'unica fascia libera: martedì 8-18.

## Passo 3 — verifica durante la demo
- Prova a schedulare un deploy mercoledì alle 10:00 (fuori finestra) → il
  sistema lo blocca, mostrando il blackout attivo.
- Prova lo stesso deploy per martedì alle 10:00 → il deploy parte
  regolarmente.
- Mostra la vista calendario dell'ambiente per far vedere visivamente la
  fascia libera.

## Messaggio da lasciare al pubblico
È un pattern comune anche in altri strumenti (change freeze, deployment
windows): spesso lo strumento fa definire cosa è vietato, non cosa è
permesso, quindi la finestra di rilascio va sempre derivata per complemento.

## Da verificare prima della demo live
- Le etichette dei menu ("Calendar" vs "Maintenance Blackout") variano tra
  le versioni 7.x e 8.x di IBM DevOps Deploy: verificale nel tuo ambiente
  specifico prima di presentare.
- Verifica se la tua versione supporta la selezione multi-giorno in
  un'unica regola settimanale (riduce il numero di entry da creare in
  demo).

## Riferimenti
- [Scheduling deployments — IBM Documentation](https://www.ibm.com/docs/en/devops-deploy/8.0.0?topic=deploying-scheduling-deployments)
- [Modify a given maintenance blackout — IBM Documentation](https://www.ibm.com/docs/en/devops-deploy/8.1.2?topic=resource-modify-given-maintenance-blackout)
- [Management of maintenance blackouts — HCL/OpenText](https://help.hcl-software.com/devops/deploy/8.1.2/user/topics/managing_maintenance_blackout.html)
