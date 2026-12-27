# Avvio e stop · Start and stop

## Italiano

1. Apri una nuova chat con la skill e scrivi `Teach me 01`. Dopo l’esempio trovi Porto, una breve simulazione separata. Il punteggio dei 16 casi resta invariato.
2. Scrivi in parole tue le istruzioni per un collega. Distingui proposta, extra disponibile oggi e firma. Spiega come controllare all’avvio che una singola iscrizione confermata venga registrata una sola volta in Ads. Specifica quando fermarti manualmente per importo e quando farlo in anticipo se la misurazione si guasta.
3. Il tutor confronta le frasi esplicite con i sette campi. Python calcola il limite e verifica i campi. Se leggi RETRY, riscrivi la consegna completa. Al superamento dopo un errore vedrai «Correzione assistita» e il testo di riferimento completo di Python. Il primo tentativo riuscito non ha questa etichetta. PASS chiude l’allenamento senza autorizzare spese.
4. Chiedi un caso nuovo con `Test me`. La scheda non ripete gli aiuti. Se vuoi misurare il punto di partenza, avvia direttamente Test me in una nuova conversazione. Le correzioni già lette restano nella cronologia della stessa chat.

Ogni fonte riporta il proprio intervallo con fuso orario. Le date inclusive includono entrambi gli estremi. In un intervallo [a, b) l’istante b è escluso. Una fonte assente resta tale.

## English

Start with `Teach me 01 in English`. After the example, write a complete handoff for Porto. Include the maximum proposal, spend available now and approval. Explain how to check exactly one confirmed Ads registration at launch. Name the manual stop amount and the independent response to tracking failure. Rewrite the entire instruction after RETRY. After PASS request an unseen test. The next card carries no coaching prompts. A fresh chat can take a standalone exam.

A successful rewrite after RETRY carries the label “Assisted correction” followed by the full Python reference. A successful first attempt has no such label.

## Technical boundary

The tutor maps explicit statements to a fixed vocabulary. Python validates the supplied fields and computes the lowest ceiling. It does not interpret prose. The gate applies to the guided transition inside that conversation. There is no cross-chat lock, user profile, spending permission or change to the standalone `show` command. The reviewer command and field order are in the [skill reference](../../skill/references/handoff.md). The workbook and four-case website remain independent practice tools.

The tutor supplies `--assisted` on a rewrite after a RETRY in the same rehearsal. This flag changes only the label on a successful review. It cannot grant a pass, alter a budget or add hints to the next card.
