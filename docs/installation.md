# Installazione e verifica · Installation

## Codex

1. **ZIP del progetto**. Estrai `aidefine-ads-intelligence.zip` in una nuova cartella. Apri in Codex la cartella che contiene `README.it.md` e `.agents`. Nel test locale `skills/list` ha trovato la skill dalla radice. Una sottocartella senza confine Git non l’ha rilevata.
2. **Solo skill**. In alternativa prepara un progetto vuoto, crea `.agents/skills` ed estrai `ads-decision.zip` lì. Il percorso finale deve essere `.agents/skills/ads-decision/SKILL.md`. Evita doppie cartelle e omonimi installati globalmente. Conserva la versione precedente in un progetto separato.
3. Apri una nuova conversazione. Seleziona `$ads-decision` fra le skill e scrivi `$ads-decision start`. Per la prova numerica chiedi di eseguire `scripts/field_lab.py` sul caso demo e di mostrare evidenze e comando. Una risposta plausibile senza traccia non dimostra l’esecuzione.
4. Per una verifica indipendente vai nella cartella che contiene SKILL.md ed esegui i comandi sotto. Si può usare il terminale senza una connessione pubblicitaria.

```sh
python3 -I -B scripts/analyze.py doctor
python3 -B scripts/field_lab.py fixtures/measurement_zero.json
python3 -B scripts/analyze.py validate demo/demo.json --config demo/policy.json
python3 -B scripts/analyze.py analyze demo/demo.json --config demo/policy.json --out prova-locale
```

Il primo comando verifica l’ambiente locale. Il secondo deve restituire HOLD. L’ultimo genera tre decisioni diverse. Una cartella di destinazione già esistente viene rifiutata. Usa un altro nome. Per tornare alla versione precedente riapri il progetto originale.

## ChatGPT

Se il workspace abilita il caricamento delle skill, apri **Plugins → Skills → Add → Upload from your computer**, seleziona **ads-decision.zip** e attendi il controllo. Scegli la skill e chiedi una demo sintetica. Verifica che il runtime possa eseguire Python e leggere le risorse. Se il caricamento o l’esecuzione sono assenti, usa il terminale locale e condividi solo un riepilogo autorizzato. Allegare un archivio a una chat non equivale a installare la skill. L’upload su ChatGPT non è stato provato.

[Guida ufficiale ChatGPT](https://help.openai.com/en/articles/20001066-skills-in-chatgpt) · [Guida Codex](https://developers.openai.com/codex/skills). Verifica del 21 dicembre 2026.

## English quick setup

Extract the full development archive into a fresh directory and open its root in Codex. Alternatively extract only the skill ZIP under a fresh project's `.agents/skills`. Confirm a single `ads-decision/SKILL.md`, then select the skill and request `$ads-decision start`. The commands above run from the installed skill directory. Eligible ChatGPT workspaces can use Plugins → Skills → Add → Upload from your computer. Confirm Python execution separately. Use the local CLI if skills or execution are unavailable.

## Source and optional packages

```sh
python3 -m venv .venv
.venv/bin/python -m pip install '.[excel,pdf,qa]'
.venv/bin/python scripts/build.py dist/first --site
```

Optional dependencies require a permitted package source. No installation is needed for delimited files, JSON, Markdown, HTML, CSV reports and legacy cases on a Python installation with timezone data. Add the zones extra where needed. On Windows use the environment's Python executable and set `$env:PYTHONPATH = "src"` in PowerShell. No installation into the user's global Codex directory is required. Source templates are in `skill/`. Edit source and rebuild to a fresh destination. The builder includes only approved release trees. Keep private data outside all release trees.
