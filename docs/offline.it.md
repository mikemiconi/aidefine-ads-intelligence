# ChatGPT Ads · Verifica la misurazione

[Inizio](../README.it.md) · [English](offline.md) · [Otto esercizi del quaderno](../workbook/cases.it.md)

## Quattro report, una domanda

Investiresti altri 60 € nella campagna simulata? Ogni report mostra 240 € di spesa, 146 clic sugli annunci, 88 sessioni GA4 e 18 iscrizioni confermate con il tag della campagna. Clic e sessioni misurano fenomeni diversi. Il tag indica come il gestionale ha classificato un’iscrizione. Serve ancora una prova dell’attribuzione pubblicitaria.

Il cliente richiede **almeno 10 iscrizioni confermate attribuite** e **al massimo 25 € per iscrizione attribuita**. Per il test successivo occorrono un’approvazione umana e un **tetto di 60 €**. I file JSON esprimono gli importi in centesimi. Leggi i casi [A](../fixtures/measurement_missing.json), [B](../fixtures/measurement_zero.json), [C](../fixtures/measurement_verified.json) e [D](../fixtures/measurement_mismatch.json) prima di controllare le risposte.

## Esegui il controllo in locale

Apri il terminale nella cartella estratta. Basta Python 3.9 o successivo con la libreria standard. Esegui un comando per volta. Per il programma Python non occorrono account, connessione, pacchetti aggiuntivi o chiavi API.

```sh
python3 field_lab.py fixtures/measurement_missing.json
python3 field_lab.py fixtures/measurement_zero.json
python3 field_lab.py fixtures/measurement_verified.json
python3 field_lab.py fixtures/measurement_mismatch.json
```

<details>
<summary>Confronta il ragionamento con i quattro risultati</summary>

| Caso | Esito Python | Prova e prossima azione |
|---|---|---|
| A | MEASURE FIRST | È configurato solo `page_view`. Il conteggio attribuito è `null`. Verifica che una conferma di prova produca esattamente un evento `registration_confirmed`, poi recupera il conteggio attribuito. Nessun aumento. |
| B | HOLD | L’evento corretto è verificato e le iscrizioni attribuite sono **0**. Manca un denominatore valido per il CPA. Sospendi l’aumento e controlla il percorso dalla pagina di arrivo alla conferma. |
| C | BOUNDED TEST | **12** iscrizioni attribuite. 240 € ÷ 12 = **20 €**. Entrambe le soglie sono rispettate. Chiedi approvazione umana per un massimo di 60 € extra. Verifica gli eventi all’avvio. Ferma il test al tetto o se la misurazione si guasta. |
| D | INVESTIGATE | Il report riporta 12, ma GA4 usa UTC e gli altri due report usano Europe/Rome. Allinea gli intervalli e richiedi di nuovo i dati prima del confronto. Il programma sospende il calcolo del CPA. |

</details>

## Verifica il programma

```sh
python3 -m unittest discover -s tests -v
```

I [test](../tests/test_field_lab.py) controllano le regole Python. Il [programma](../field_lab.py) confronta campagna, date, fuso orario ed evento. Riceve riepiloghi sintetici. Per esercitarti sulle finestre dei singoli clic e sui codici duplicati usa il quaderno. La sola attribuzione non dimostra l’effetto incrementale della campagna.

## Esercizio facoltativo con Codex

Apri la cartella estratta come progetto. Se trovi la [skill locale](installation.md), prova questa richiesta.

> $ads-decision Usa solo fixtures/measurement_missing.json. Esegui il programma Python locale. Indica decisione, evidenza con i campi rilevanti e prossima azione. Riporta il CPA solo se lo mostra il programma. Non cambiare file e non usare account, strumenti esterni o servizi pubblicitari.

Se la skill non è disponibile puoi comunque eseguire i comandi qui sopra. Python applica le regole. Codex può aiutarti a spiegare il risultato. I test automatici non verificano il caricamento della skill o la qualità di una risposta dell’IA. Il quaderno e i quattro controlli locali funzionano anche senza Codex.
