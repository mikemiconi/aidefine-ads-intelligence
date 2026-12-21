# Migrazione alla v0.2.0

## Prima di aprire un esercizio

Conserva la vecchia cartella. Estrai la nuova distribuzione in una cartella separata e verifica con doctor la versione 0.2.0 e la presenza di 16 casi. L’installazione non trasferisce dati personali o progressi. Registra versione, modalità, ID e assistenza ricevuta se vuoi confrontare due tentativi. I quattro ID originari mantengono le stesse osservazioni. I campi didattici aggiuntivi, inclusi modello last_click, finestra 7d_click e stato di maturazione, sono ipotesi dichiarate nel pacchetto sintetico. Non costituiscono impostazioni predefinite per un cliente.

Classic conserva cinque gruppi A–E da 20 punti. C ora chiede il CPA nativo di Ads, anche in presenza di un problema esterno. **Cambia la correzione del caso 02**. Un voto della release precedente non è direttamente confrontabile. Advanced aggiunge confronto delle fonti e idoneità della proposta. Le sette scelte valgono rispettivamente 15, 10, 20, 15, 15, 15 e 10 punti. La posizione delle opzioni è stabile per versione, modalità e caso. Ogni ripetizione resta un ripasso.

## Esempio dopo la prova

Nel caso 02, 240 € e 12 conferme attribuite danno un CPA Ads di 20 €. Il confronto dei periodi fallisce. Con STRICT la decisione è INVESTIGATE, con 0 € proponibili e 0 € autorizzati. Non si può ricostruire il numero di eventi nell’intervallo di scarto. Il caso 04 cambia solo il fuso GA4 e ammette una proposta di 60 €. La demo di analisi usa limiti diversi.

## Compatibilità

- Il CLI originale mantiene i campi `attributed` e `cpa_minor` subordinati alla comparabilità decisionale. Il nuovo `platform_cpa.value` è in unità monetarie maggiori. Conserva lo stato e la qualità insieme al numero. Un valore mancante è distinto da uno zero misurato.
- `python3 -B scripts/analyze.py case 02 --policy-profile STRICT` restituisce [lo schema 2.0](../src/aidefine_ads/decision.schema.json). Dal progetto usa la directory `.agents/skills/ads-decision`. La riconciliazione espone il dettaglio dei controlli, le fonti e l'azione richiesta. Per intervalli con orari usa estremi ISO semiaperti, specificando l’offset nelle ore ambigue. Per le date il giorno finale è incluso salvo `bounds=half_open`.
- Sugli export il vecchio campo `profile` conserva la funzione di presentazione. Il campo separato `measurement_profile` attiva i nuovi vincoli. Gli export senza il nuovo profilo mantengono la decisione commerciale esistente e aggiungono il CPA nativo. Per le regole di configurazione consulta [i profili](../skill/references/policy-profiles.md). Fornisci solo dati aggregati autorizzati, già ricondotti allo stesso tenant, account e campagna. Una selezione da riga di comando in conflitto con la configurazione viene rifiutata. Un export non può impostare la policy.
- Il risultato contiene sempre 0 € autorizzati. La correzione segnala separatamente l’esecuzione non autorizzata, il superamento del limite o una proposta bloccata. Nessun punteggio rimuove un errore critico.

## English summary

The original four IDs and five-code Classic format remain. C now asks for native Ads CPA. Previous case 02 scores use another rubric. Record the version and mode. Advanced uses A–G with a separate safety assessment. Preserve nulls and inspect status, quality and authorization. The legacy decision CPA in minor units remains distinct from the native CPA in major units. The new JSON fields are additive. Existing exports retain their decision rules unless an explicit trusted measurement profile or scope is supplied. No command grants permission to spend.
