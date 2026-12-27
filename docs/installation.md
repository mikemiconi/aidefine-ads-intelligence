# Installazione e verifica · Installation

Con **Teach me**, dopo l’esempio scrivi la consegna obbligatoria di avvio e stop. Se manca un controllo, riscrivi la consegna per intero. Dopo la conferma chiedi **Test me** su un caso inedito. Per un esame diretto senza aiuti usa una nuova conversazione. [Guida e criteri](lab/handoff.md).

## Versione 0.2.1

Scarica [la skill per ChatGPT](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) o [il progetto per Codex](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/aidefine-ads-intelligence.zip). Per provare solo gli esercizi nel browser, apri il [quaderno interattivo](https://mikemiconi.github.io/aidefine-ads-intelligence/quaderno.html). Dopo una riscrittura corretta in Porto, il tutor mostra «Correzione assistita» e la consegna di riferimento. Prima del test successivo attende la tua richiesta.

In chat chiedi `Test me 04 Classic` e rispondi con cinque codici. Se vuoi riprovare, invia di nuovo tutti e cinque i codici nello stesso contesto e chiedi il confronto col primo tentativo. Non trattare una soluzione già vista come una prova indipendente.

Per riprodurre da terminale la correzione del caso 04, dalla cartella della skill, dopo l’esercizio esegui le due righe seguenti.

```sh
python3 -B scripts/practice.py grade 04 A3 B4 C3 D4 E3
python3 -B scripts/practice.py grade 04 A3 B4 C3 D4 E2 --first "A3 B4 C3 D4 E3"
```

Il primo voto qui è dichiarato tramite i codici del tentativo originale. L’opzione `--first` non legge una cronologia esterna. Usala solo con lo stesso caso, lingua e modalità.

## Codex

1. **ZIP del progetto**. Estrai `aidefine-ads-intelligence.zip` in una nuova cartella. Apri in Codex la cartella che contiene `README.it.md` e `.agents`. Nel test locale `skills/list` ha trovato la skill dalla radice. Una sottocartella senza confine Git non l’ha rilevata.
2. **Solo skill**. In alternativa prepara un progetto vuoto, crea `.agents/skills` ed estrai `ads-decision.zip` lì. Il percorso finale deve essere `.agents/skills/ads-decision/SKILL.md`. Evita doppie cartelle e omonimi installati globalmente. Conserva la versione precedente in un progetto separato.
3. Apri una nuova conversazione. Seleziona `$ads-decision` fra le skill e scrivi `$ads-decision start`. Per controllare la versione chiedi di eseguire `doctor` nella cartella della skill. Se il modello predefinito rifiuta l’avvio, seleziona per la sessione un modello disponibile con il tuo account.
4. Per una verifica indipendente vai nella cartella che contiene SKILL.md ed esegui i comandi sotto. Si può usare il terminale senza una connessione pubblicitaria.

```sh
python3 -I -B scripts/analyze.py doctor
python3 -B scripts/practice.py show 02
python3 -B scripts/analyze.py validate demo/demo.json --config demo/policy.json
python3 -B scripts/analyze.py analyze demo/demo.json --config demo/policy.json --out prova-locale
```

Il primo comando verifica l’ambiente locale. Il secondo mostra soltanto la scheda. Scegli un codice per gruppo. Per correggere la risposta usa `python3 -B scripts/practice.py grade 02 CODE_A CODE_B CODE_C CODE_D CODE_E` sostituendo i cinque segnaposto con le tue scelte. Per un esempio già svolto usa `python3 -B scripts/practice.py teach 01`. L’ultimo genera tre decisioni diverse. Una cartella di destinazione già esistente viene rifiutata. Usa un altro nome. Per tornare alla versione precedente riapri il progetto originale.

## ChatGPT

1. Se disponibile nel tuo spazio, apri **Plugin → Skill → Aggiungi skill → Carica dal computer** e scegli `ads-decision.zip`. Sostituisci una copia omonima di tua proprietà solo se intendi aggiornarla. Nella scheda installata verifica che sia presente `scripts/practice.py`.
2. In una **chat ordinaria** premi **+**, cerca **AiDefine**, seleziona **AiDefine Ads Intelligence** e verifica che il nome compaia nel messaggio. Scrivi «Esegui doctor, indicami versione ed esito e avvia il laboratorio in italiano». Per questa versione il risultato atteso è `0.2.1`. Se mancano i file o Python, interrompi la prova e usa i comandi locali.
3. Scegli **Test me** o **Teach me**. In Classic completa i gruppi A–E. Per sette gruppi A–G chiedi **Test me Advanced**. La correzione è in Python e segnala gli errori critici indipendentemente dal voto. Per vedere tutti i calcoli dopo la prova esegui `python3 -B scripts/analyze.py case 02`. [Novità e migrazione](migration-v0.2.0.md).

Nel profilo provato il solo comando digitato nella chat temporanea non ha caricato la skill. Anche una selezione esplicita nella chat temporanea ha segnalato file assenti. Il percorso sopra ha funzionato nella chat ordinaria. Un archivio allegato come file resta separato dall’installazione. La presenza dei moduli facoltativi dipende dall’ambiente.

[Guida ufficiale ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Guida Codex](https://developers.openai.com/codex/skills). Verifica del 21 dicembre 2026.

## English quick setup

Extract the full development archive into a fresh directory and open its root in Codex. Alternatively extract only the skill ZIP under a fresh project's `.agents/skills`. Confirm a single `ads-decision/SKILL.md`, then select the skill and request `$ads-decision start`. The commands above run from the installed skill directory. Eligible ChatGPT workspaces can use Plugins → Skills → Add → Upload from your computer. In a regular ChatGPT chat choose **+**, search for AiDefine and select **AiDefine Ads Intelligence**. Ask for the doctor check and start the lab. Expect version `0.2.1`. In the tested account a temporary chat could not access the native package. For practice use `python3 -B scripts/practice.py show 02 --lang en` and submit all five codes with `grade 02 CODE_A CODE_B CODE_C CODE_D CODE_E --lang en` in place of `show 02 --lang en`. Replace the five placeholders with your choices. Use the local CLI if skills or execution are unavailable.

## Source and optional packages

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[excel,pdf,qa]'
.venv/bin/python scripts/build.py dist/first --site
```

Optional dependencies require a permitted package source. No installation is needed for delimited files, JSON, Markdown, HTML, CSV reports and legacy cases on a Python installation with timezone data. Add the zones extra where needed. On Windows use the environment's Python executable and set `$env:PYTHONPATH = "src"` in PowerShell. No installation into the user's global Codex directory is required. Source templates are in `skill/`. Edit source and rebuild to a fresh destination. The builder includes only approved release trees. Keep private data outside all release trees.
