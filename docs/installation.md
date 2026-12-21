# Installazione e verifica · Installation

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
2. In una **chat ordinaria** premi **+**, cerca **AiDefine**, seleziona **AiDefine Ads Intelligence** e verifica che il nome compaia nel messaggio. Scrivi «Esegui doctor, indicami versione ed esito e avvia il laboratorio in italiano». Per questa versione il risultato atteso è `0.1.1rc2`. Se mancano i file o Python, interrompi la prova e usa i comandi locali.
3. Scegli **Test me** per vedere un caso, oppure **Teach me** per un esempio guidato. Prima di rispondere controlla che siano visibili dati, soglie e opzioni da A a E. In un riquadro di testo scorri fino all’ultima opzione. Dopo i cinque codici la correzione riporta 20 punti per ciascuna risposta corretta. Un voto parziale non autorizza alcuna spesa.

Nel profilo provato il solo comando digitato nella chat temporanea non ha caricato la skill. Anche una selezione esplicita nella chat temporanea ha segnalato file assenti. Il percorso sopra ha funzionato nella chat ordinaria. Un archivio allegato come file resta separato dall’installazione. La presenza dei moduli facoltativi dipende dall’ambiente.

[Guida ufficiale ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Guida Codex](https://developers.openai.com/codex/skills). Verifica del 21 dicembre 2026.

## English quick setup

Extract the full development archive into a fresh directory and open its root in Codex. Alternatively extract only the skill ZIP under a fresh project's `.agents/skills`. Confirm a single `ads-decision/SKILL.md`, then select the skill and request `$ads-decision start`. The commands above run from the installed skill directory. Eligible ChatGPT workspaces can use Plugins → Skills → Add → Upload from your computer. In a regular ChatGPT chat choose **+**, search for AiDefine and select **AiDefine Ads Intelligence**. Ask for the doctor check and start the lab. Expect version `0.1.1rc2`. In the tested account a temporary chat could not access the native package. For practice use `python3 -B scripts/practice.py show 02 --lang en` and submit all five codes with `grade 02 CODE_A CODE_B CODE_C CODE_D CODE_E --lang en` in place of `show 02 --lang en`. Replace the five placeholders with your choices. Use the local CLI if skills or execution are unavailable.

## Source and optional packages

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[excel,pdf,qa]'
.venv/bin/python scripts/build.py dist/first --site
```

Optional dependencies require a permitted package source. No installation is needed for delimited files, JSON, Markdown, HTML, CSV reports and legacy cases on a Python installation with timezone data. Add the zones extra where needed. On Windows use the environment's Python executable and set `$env:PYTHONPATH = "src"` in PowerShell. No installation into the user's global Codex directory is required. Source templates are in `skill/`. Edit source and rebuild to a fresh destination. The builder includes only approved release trees. Keep private data outside all release trees.
