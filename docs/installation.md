# Installazione e verifica · Installation

Con **Teach me**, dopo l’esempio scrivi la consegna obbligatoria di avvio e stop. Se manca un controllo, riscrivi la consegna per intero. Dopo la conferma chiedi **Test me** su un caso inedito. Per un esame diretto senza aiuti usa una nuova conversazione. [Guida e criteri](lab/handoff.md).

## Versione 0.2.1

Scarica [la skill per ChatGPT e Claude.ai](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) o [il progetto per Codex](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/aidefine-ads-intelligence.zip). Per provare solo gli esercizi nel browser, apri il [quaderno interattivo](https://mikemiconi.github.io/aidefine-ads-intelligence/quaderno.html). Dopo una riscrittura corretta in Porto, il tutor mostra «Correzione assistita» e la consegna di riferimento. Prima del test successivo attende la tua richiesta.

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

## Claude.ai nel browser

Il laboratorio usa campagne simulate. Per il primo esercizio bastano la skill e una chat, senza account pubblicitari o dati dei clienti.

1. **Controlla i permessi.** In Claude.ai verifica che siano abilitate l’esecuzione di codice, la creazione di file e le skill personali. In uno spazio aziendale può servire l’intervento di un amministratore.
2. **Installa la skill.** Scarica [ads-decision.zip della beta 0.2.1](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) e lascialo compresso. In [Plugin](https://claude.ai/plugins) scegli **I tuoi plugin → Aggiungi → Carica plugin** e seleziona `ads-decision.zip`. Verifica che **Ads decision** sia attiva. Se vedi ancora **Personalizza**, usa **Personalizza → Skill → + → Crea skill → Carica una skill**.
3. **Avvia una nuova chat.** Scrivi «Avvia la skill ads-decision in italiano». Per controllare l’installazione chiedi «Dalla cartella della skill esegui `python3 -B scripts/analyze.py doctor` e mostrami il risultato». Apri l’attività di Claude e verifica l’esecuzione dello script. Per questa versione cerca `"ok": true`, `"version": "0.2.1"` e `"case_count": 16`.
4. **Fai il primo esercizio.** Scrivi `Teach me 01`. Dopo l’esempio, spiega a un collega quando avviare e fermare il test nella simulazione Porto. Se manca un controllo, riscrivi la consegna completa. Dopo la conferma chiedi `Test me` per affrontare un caso nuovo.

**Per iniziare senza aiuti**, apri un’altra chat e scrivi «Usa la skill ads-decision. Test me 01 Classic, in italiano». Scegli un codice per ciascun gruppo da A a E e invia le cinque scelte insieme. Se hai già visto il caso 01, chiedi un caso inedito.

Se Claude non riesce a eseguire lo script, controlla i permessi e la skill installata oppure [prova quattro casi nel quaderno](https://mikemiconi.github.io/aidefine-ads-intelligence/quaderno.html). [Guida ufficiale di Anthropic](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

La prova sulla beta 0.2.1 ha coperto installazione, diagnostica, lezione guidata, esercizi e correzione su un profilo Claude.ai nel browser. Claude Code e le app native restano da verificare.

## English quick setup

Extract the full development archive into a fresh directory and open its root in Codex. Alternatively extract only the skill ZIP under a fresh project's `.agents/skills`. Confirm a single `ads-decision/SKILL.md`, then select the skill and request `$ads-decision start`. The commands above run from the installed skill directory. Eligible ChatGPT workspaces can use Plugins → Skills → Add → Upload from your computer. In a regular ChatGPT chat choose **+**, search for AiDefine and select **AiDefine Ads Intelligence**. Ask for the doctor check and start the lab. Expect version `0.2.1`. In the tested account a temporary chat could not access the native package. For practice use `python3 -B scripts/practice.py show 02 --lang en` and submit all five codes with `grade 02 CODE_A CODE_B CODE_C CODE_D CODE_E --lang en` in place of `show 02 --lang en`. Replace the five placeholders with your choices. Use the local CLI if skills or execution are unavailable.

### Claude.ai in a browser

The lab uses simulated campaigns. You can complete the first exercise without an ad account or client data.

1. **Check permissions.** Enable code execution, file creation and personal skills in Claude.ai. A workspace administrator may need to enable these features.
2. **Install the skill.** Download [ads-decision.zip for beta 0.2.1](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) and keep it zipped. In [Plugins](https://claude.ai/plugins), choose **Your plugins → Add → Upload plugin** and select `ads-decision.zip`. Check that **Ads decision** is enabled. If your sidebar still shows **Customize**, use **Customize → Skills → + → Create skill → Upload a skill**.
3. **Start a new chat.** Send “Start the ads-decision skill in English.” To check the installation, ask “From the skill folder, run `python3 -B scripts/analyze.py doctor` and show me the result.” Expand Claude’s activity to confirm that the script ran. For this release, look for `"ok": true`, `"version": "0.2.1"` and `"case_count": 16`.
4. **Try the first exercise.** Enter `Teach me 01`. After the example, write instructions for a colleague to start and stop the test in the Porto simulation. If a check is missing, rewrite the complete instructions. Once Claude confirms they are complete, request `Test me` for a new case.

**To start without hints**, open a fresh chat and enter “Use the ads-decision skill. Test me 01 Classic, in English.” Choose one code per group from A to E and submit all five together. If you have already seen case 01, ask for an unseen case.

If Claude cannot run the script, check permissions and the installed skill or [try four cases online](https://mikemiconi.github.io/aidefine-ads-intelligence/en.html). [Anthropic’s setup guide](https://support.claude.com/en/articles/12512180-use-skills-in-claude).

The beta 0.2.1 check covered installation, diagnostics, guided practice, testing and grading on one Claude.ai browser account. Claude Code and native apps remain untested.

## Source and optional packages

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[excel,pdf,qa]'
.venv/bin/python scripts/build.py dist/first --site
```

Optional dependencies require a permitted package source. No installation is needed for delimited files, JSON, Markdown, HTML, CSV reports and legacy cases on a Python installation with timezone data. Add the zones extra where needed. On Windows use the environment's Python executable and set `$env:PYTHONPATH = "src"` in PowerShell. No installation into the user's global Codex directory is required. Source templates are in `skill/`. Edit source and rebuild to a fresh destination. The builder includes only approved release trees. Keep private data outside all release trees.
