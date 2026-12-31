# AiDefine Ads Intelligence · ChatGPT Ads

[English](README.md) · **Laboratorio gratuito per media buyer** · Beta pubblica 0.2.1

**Daresti il via ad altri 100 €?** La campagna raggiunge gli obiettivi di CPA e volume. Il cliente fissa un tetto di 100 € per il test e accetta una perdita massima di 40 € sulla spesa aggiuntiva. L’extra è ancora da approvare. Quanto proponi? Quanto puoi spendere già oggi?

<details>
<summary>Verifica la tua decisione</summary>

Puoi proporre fino a **40 €**. La spesa aggiuntiva autorizzata oggi è **0 €**. Se il test da 100 € non generasse alcun ritorno, supereresti di 60 € la perdita massima. Se il cliente approva 40 €, ferma il test a quella cifra o prima se si interrompe la misurazione.

Il caso ti è stato utile? Premi **Star** su GitHub per ritrovare il laboratorio alla prossima revisione del budget.

</details>

[Apri il quaderno gratuito](https://mikemiconi.github.io/aidefine-ads-intelligence/quaderno.html) · [Prova su Hugging Face](https://huggingface.co/spaces/aidefine/chatgpt-ads-lab) · [Scarica la skill](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip)

Per la sfida dei 100 € seleziona **Caso 15 · Advanced** nel menu «Esercizio». Puoi ottenere 90/100 e commettere un errore critico. Il quaderno ti mostra la scelta da rivedere e conserva il primo voto fino alla ricarica.

## Come funziona

La skill include **16 casi simulati di ChatGPT Ads** per Codex, ChatGPT e Claude.ai. Python calcola gli indicatori e applica i limiti concordati. Tu decidi cosa proporre al cliente, chi deve approvare la spesa e quando fermare il test. Puoi esercitarti senza account pubblicitari e senza spendere.

[Codex con Skills.sh](#installazione-con-skillssh-in-codex) · [ChatGPT](docs/installation.md#chatgpt) · [Claude.ai](docs/installation.md#claudeai-nel-browser) · [Progetto completo e impronte digitali](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/tag/v0.2.1)

Con **Teach me**, dopo l’esempio scrivi la consegna obbligatoria di avvio e stop. Se manca un controllo, riscrivi la consegna per intero. Dopo la conferma chiedi **Test me** su un caso inedito. Per un esame diretto senza aiuti usa una nuova conversazione. [Guida e criteri](docs/lab/handoff.md).

[Installazione](docs/installation.md) · [Capacità verificate](docs/capabilities.md) · [Prove eseguite](docs/test-execution.md)

## Installazione con skills.sh in Codex

Apri la [scheda ads-decision](https://skills.sh/mikemiconi/aidefine-ads-intelligence/ads-decision) oppure esegui questi comandi in un nuovo progetto con Node.js, Git e Python 3.11 o successivo.

```sh
npx skills add mikemiconi/aidefine-ads-intelligence --skill ads-decision -a codex
python3 -I -B .agents/skills/ads-decision/scripts/analyze.py doctor
```

Scegli l’installazione nel progetto. Apri la cartella in una nuova sessione Codex, seleziona `$ads-decision` e chiedi `Test me 04 Classic, in italiano`. Il comando `doctor` controlla il motore offline. Per provare l’intero percorso, rispondi alle cinque domande e verifica che ricevi il punteggio.

Il [client di skills.sh](https://skills.sh/docs/faq) può segnalare l’installazione per i conteggi aggregati. Per disattivare la telemetria imposta `DISABLE_TELEMETRY=1` per il comando di installazione. Il laboratorio non invia le risposte degli esercizi.

## Prima prova

Per iniziare dal browser, [rispondi al cliente](https://mikemiconi.github.io/aidefine-ads-intelligence/#demo). Non servono account o file. Per provare solo la skill **in Codex**, estrai la cartella `ads-decision` in `.agents/skills/` in un nuovo progetto. All’avvio scegli **Teach me** per vedere un esempio o **Test me** per decidere in autonomia.

La skill include **16 casi sintetici**. In Classic, Test me chiede cinque scelte da 20 punti. In Advanced valuta sette dimensioni, compreso il confronto tra fonti. La domanda C riguarda il CPA di Ads. Un voto alto può accompagnarsi a un **errore critico** se proponi una spesa oltre il limite o senza approvazione. Teach me spiega un esempio senza voto.

[Guida alla versione 0.2.0](docs/migration-v0.2.0.md) · [Risultati dei test](TEST_REPORT.md) · [Matrice dei casi con soluzioni](docs/validation-matrix.md)

**In ChatGPT** apri una chat ordinaria, premi **+**, cerca **AiDefine** e seleziona **AiDefine Ads Intelligence**. Chiedi di eseguire `doctor` e avviare il laboratorio. Controlla la [guida di installazione](docs/installation.md) se hai già una versione precedente.

**[In Claude.ai nel browser](docs/installation.md#claudeai-nel-browser)** carica [ads-decision.zip](https://github.com/mikemiconi/aidefine-ads-intelligence/releases/download/v0.2.1/ads-decision.zip) da **Plugin → Aggiungi → Carica plugin**. In una nuova chat scrivi «Avvia la skill ads-decision in italiano». Con `Teach me 01` inizi l’esempio guidato.

**In Codex**, se hai scaricato il progetto completo, estrailo in una cartella nuova. Apri **la radice del progetto** e scrivi `$ads-decision start`. Per cominciare senza installare nulla, apri il [lab italiano](docs/lab/README.it.md), il [quaderno](workbook/chatgpt-ads.it.pdf) oppure il [report dimostrativo](examples/it/report.pdf). Il laboratorio accompagna [ChatGPT Ads — Dalle conversazioni ai clienti](https://www.amazon.it/dp/B0HKJSNCQY) di Michele Miconi.

Per una copia offline del quaderno, esegui `python3 -B scripts/render_review.py Quaderno-interattivo.html` nella cartella del progetto.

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

## Stato della versione 0.2.1

- Funzionano file CSV, TSV, JSON, ZIP, XLSX con dipendenze facoltative e i quattro casi originari del Field Lab v0.3. I [report di esempio](examples/en/report.html) sono sintetici.
- Gli adattatori delle piattaforme sono provati con risposte simulate. Serve un host autorizzato per collegare account. [Integrazioni](docs/connectors.md) · [Fonti](docs/research/platform-capabilities.md).
- READ è la modalità iniziale. PREPARE produce una proposta. WRITE è disabilitata. Nessun invio, modifica o acquisto.
- [Architettura](docs/architecture.md) · [Migrazione](docs/migration.md) · [Dati e diritti](docs/datasets.md) · [Licenze](docs/licences.md) · [Sviluppi](docs/roadmap.md).

Questa è una beta a scopo didattico. Non dimostra efficacia didattica su persone, ritorni economici futuri o compatibilità con ogni account. AiDefine è un progetto indipendente.

## Licenza

Il codice e le istruzioni della skill sono distribuiti con [licenza MIT](LICENSE), anche per riuso commerciale. Consulta [i diritti sugli altri contenuti](NOTICE.md). Puoi [proporre un caso inventato](CONTRIBUTING.md). Non inserire dati reali nelle segnalazioni pubbliche.
