# Backlog di progetto — lavori rinviati

Problemi del **progetto** individuati durante il lavoro e consapevolmente
rinviati. Non è una lista di idee: ogni voce è un problema osservato, con
l'evidenza che lo ha mostrato.

L'evidenza è la parte che conta. Quasi tutte queste cose si trovano una volta,
dentro un'analisi che non è ripetibile a costo zero, e riscoprirle costa più che
scriverle.

Stato al **27 agosto 2026**: nessuna voce. Il repository non ha ancora codice.

## Come funziona

Due file, perché non tutto quello che rallenta una persona è un problema del
progetto:

| File                  | Cosa contiene                                                     | Nel repo            |
| --------------------- | ----------------------------------------------------------------- | ------------------- |
| `backlog.md` (questo) | problemi di codice, dati, infrastruttura: valgono per chiunque    | **committato**      |
| `backlog.local.md`    | problemi della propria macchina, del proprio account, di sessione | **ignorato da git** |

**Il criterio è uno solo: se il problema sparisce cambiando computer o account, è
personale.** Uno strumento che non funziona sulla propria distribuzione, un file
temporaneo da cancellare, una credenziale scaduta: personali. Un test che non
esiste, una migrazione incompleta, un segreto sbagliato in produzione: di
progetto. Nel dubbio: un collega, leggendo la voce, ci troverebbe qualcosa da
fare?

Per crearsi il proprio: `cp docs/backlog.local.template.md docs/backlog.local.md`.
È in `.gitignore`, quindi resta sulla propria macchina.

## Regole

- **Niente valori sensibili.** Questo file è committato: nessuna credenziale,
  stringa di connessione, token o percorso a un file che le contiene. I *nomi*
  delle risorse servono a ritrovarle e vanno bene; i loro *valori* mai. Se una
  voce non si può scrivere senza, va in `backlog.local.md`.
- **Ogni voce porta la sua evidenza:** cosa è stato osservato, dove, con quale
  comando o misura. Una voce che dice solo «da migliorare» non vale il posto che
  occupa.
- **Una voce si cancella quando il problema non esiste più**, non quando è stato
  aggirato una volta. Se diventa una issue, la voce resta con il numero accanto
  finché la issue non è chiusa.
- Prima di segnalare qualcosa come nuovo, si controlla qui: la stessa cosa non va
  aperta due volte sotto due descrizioni diverse.
- I capitoli si aggiungono quando servono a ordinare le voci, non prima.

## Modello di una voce

```markdown
### Titolo breve e concreto

Cosa è stato osservato, dove, e con quale comando o misura. Numeri quando ci
sono: «2.414 messaggi scartati, il 90,5% di ogni run», non «molti messaggi».

**Come si è visto:** il comando o la query, per intero.

**Cosa costa:** l'effetto pratico oggi, non l'ipotesi peggiore.

**Cosa servirebbe:** l'intervento, se è già chiaro. Se non lo è, si scrive che
non lo è — è comunque un'informazione.
```
