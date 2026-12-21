# AiDefine Ads Intelligence

**ChatGPT Ads · Laboratorio gratuito per media buyer · Skill per Codex**

[Prova quattro casi online](https://mikemiconi.github.io/aidefine-ads-intelligence/) · [Scarica la skill](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.1.1-rc.2/ads-decision.zip) · [Progetto completo](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.1.1-rc.2/aidefine-ads-intelligence.zip) · [Versione e impronte digitali](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/tag/v0.1.1-rc.2)

[English](README.md) · [Installazione](docs/installation.md) · [Capacità verificate](docs/capabilities.md) · [Prove eseguite](docs/test-execution.md)

**Posso investire altri 60 € su ChatGPT Ads?** Il laboratorio gratuito di AiDefine permette di esercitarsi su questa domanda. Il nuovo motore legge anche export aggregati autorizzati, controlla il perimetro di misurazione e calcola i KPI in Python. La skill `ads-decision` spiega il risultato, esplicita ciò che manca e prepara un eventuale test da sottoporre a una persona.

## Prima prova

Per iniziare dal browser, [rispondi al cliente](https://mikemiconi.github.io/aidefine-ads-intelligence/#demo). Non servono account o file. Per provare solo la skill estrai la cartella `ads-decision` in `.agents/skills/` in un nuovo progetto. All’avvio scegli **Teach me** per vedere un esempio o **Test me** per decidere in autonomia.

**Come si svolge la prova.** In Test me scegli un codice per ciascun gruppo da A a E. Python assegna 20 punti per ognuno dei cinque criteri. Valuta decisione, evidenza, CPA utilizzabile, prossimo controllo e gestione del budget. Se rispondi a parole, conferma le cinque scelte prima della correzione. Gli esempi guidati sono senza voto. Il punteggio descrive la risposta al caso e non certifica la competenza professionale.

**In ChatGPT** apri una chat ordinaria, premi **+**, cerca **AiDefine** e seleziona **AiDefine Ads Intelligence**. Chiedi di eseguire `doctor` e avviare il laboratorio. Controlla la [guida di installazione](docs/installation.md) se hai già una versione precedente.

Estrai il progetto in una cartella nuova. Apri **la radice del progetto** in Codex e scrivi `$ads-decision start`. Per cominciare senza installare nulla, apri il [lab italiano](docs/lab/README.it.md), il [quaderno](workbook/chatgpt-ads.it.pdf) oppure il [report dimostrativo](examples/it/report.pdf). Il laboratorio accompagna [ChatGPT Ads — Dalle conversazioni ai clienti](https://www.amazon.it/dp/B0HKJSNCQY) di Michele Miconi.

Con Python 3.11 o superiore, dalla cartella del progetto su macOS o Linux, puoi eseguire la stessa prova direttamente.

```sh
python3 -B field_lab.py fixtures/measurement_missing.json
export PYTHONPATH=src
python3 -B -m aidefine_ads doctor
python3 -B -m aidefine_ads validate data/synthetic/demo.json --config data/synthetic/policy.json
python3 -B -m aidefine_ads analyze data/synthetic/demo.json --config data/synthetic/policy.json --out reports/prima-prova
```

Il file HTML si apre in locale. Il JSON conserva anche formule, valori mancanti, soglie, evidenze e limiti. I tre casi fittizi producono un test con tetto di 20 EUR e approvazione umana, una verifica dell’evento, e un rinvio con zero misurato. L’importo aggiuntivo autorizzato è sempre zero. Le soglie della demo non vanno applicate a un cliente.

## Export reali

Usa solo dati aggregati autorizzati privi di identificativi personali. Tienili fuori dal progetto. Convalida il file prima di decidere.

```sh
PYTHONPATH=src python3 -B -m aidefine_ads validate /percorso/export.csv --tenant cliente_A
```

Un rapporto reale richiede un file di configurazione distinto. Consulta [schema, soglie ed esempi](docs/usage.md). Se mancano definizione, finestra, valuta, evento verificato o dati consolidati, chiarisci il perimetro. Il CRM resta separato dall’attribuzione pubblicitaria. Un costo per azione non calcolabile resta tale.

## Stato della versione candidata 0.1.1-rc.2

- Funzionano file CSV, TSV, JSON, ZIP, XLSX con dipendenze facoltative e i quattro casi originari del Field Lab v0.3. I [report di esempio](examples/en/report.html) sono sintetici.
- Gli adattatori delle piattaforme sono provati con risposte simulate. Serve un host autorizzato per collegare account. [Integrazioni](docs/connectors.md) · [Fonti](docs/research/platform-capabilities.md).
- READ è la modalità iniziale. PREPARE produce una proposta. WRITE è disabilitata. Nessun invio, modifica o acquisto.
- [Architettura](docs/architecture.md) · [Migrazione](docs/migration.md) · [Dati e diritti](docs/datasets.md) · [Licenze](docs/licences.md) · [Sviluppi](docs/roadmap.md).

Questa è una versione locale di valutazione. Non dimostra efficacia didattica su persone, ritorni economici futuri o compatibilità con ogni account. AiDefine è un progetto indipendente.

## Licenza

Il codice e le istruzioni della skill sono distribuiti con [licenza MIT](LICENSE), anche per riuso commerciale. Consulta [i diritti sugli altri contenuti](NOTICE.md). Puoi [proporre un caso inventato](CONTRIBUTING.md). Non inserire dati reali nelle segnalazioni pubbliche.
