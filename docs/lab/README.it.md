# AiDefine Ads Field Lab

**Esercitati sulla prima decisione di budget in ChatGPT Ads.** Un laboratorio gratuito per media buyer sviluppato in Italia da AiDefine. Tutte le campagne sono inventate. Puoi risolvere il primo caso qui, senza account, installazioni o acquisto del libro.

[English](README.md) · [Otto esercizi](../../workbook/cases.it.md) · [Quaderno da stampare](../../workbook/chatgpt-ads.it.pdf) · [Il libro](#il-libro)

## Autorizzeresti altri 60 €?

Il cliente ha speso **240 €** per promuovere un evento. Nel gestionale vede 18 iscritti con il tag della campagna e ti chiede di aggiungere oggi 60 €.

| Che cosa puoi verificare | Risultato |
|---|---:|
| Clic sugli annunci | 146 |
| Sessioni GA4 | 88 |
| Iscrizioni confermate con il tag della campagna | 18 |
| Evento configurato nel report pubblicitario | Solo visualizzazione di pagina |
| Iscrizioni attribuite agli annunci | — |

Prenditi un minuto. Scrivi tre righe al cliente. **Quanto autorizzi oggi? Quale dato ti fa decidere? Che cosa controlli per primo?**

<details>
<summary><strong>Scopri la decisione e il motivo</strong></summary>

**Oggi 0 € extra. Prima verifica la misurazione.** Il report registra le visualizzazioni di pagina. Il trattino lascia sconosciuto il numero di iscrizioni attribuite. Le 18 iscrizioni del gestionale non possono sostituirlo. Dividere 240 € per 18 risponderebbe a una domanda diversa.

Prima di rivalutare il budget, chiedi a chi segue la misurazione di ricostruire il percorso di un’iscrizione di prova, dalla conferma del modulo alla ricezione dell’evento. Verifica che compaia una volta sola e che il report misuri le iscrizioni confermate della campagna e del periodo corretti. Recupera poi il totale attribuito.

**E se il report indicasse 0?** Con l’evento corretto verificato per tutto il periodo e i report allineati, sarebbe uno zero misurato. Mantieni il budget e controlla il percorso di iscrizione. In entrambi i casi il costo per iscrizione attribuita resta non calcolabile.

[Esamina i dati sintetici](../../fixtures/measurement_missing.json) · [Confronta i quattro casi di misurazione](../../docs/offline.it.md)

</details>

## Cambia un solo dettaglio

**Cinque minuti con Olmo** · [Apri l’esercizio guidato](../../workbook/cases.it.md#olmo) oppure usa le pagine 1 e 2 del quaderno. Dedica un minuto alla lettura, due alla decisione, uno alla soluzione e l’ultimo a riscrivere il messaggio al cliente.

Poi prova le quattro coppie. Prima di aprire le soluzioni, chiediti **«Se la verifica desse l’esito migliore possibile, potrei autorizzare il test?»**

| Coppia | L’unico dettaglio che cambia |
|---|---|
| Salice | Il costo massimo per iscrizione ammessa scende di 1 €. |
| Indaco | L’ultimo codice di iscrizione si ripete. |
| Vela | Un clic si sposta indietro di un minuto. |
| Quarzo | Il numero minimo di iscrizioni ammesse scende di un’unità. |

- **Su carta** · [Quaderno in italiano](../../workbook/chatgpt-ads.it.pdf) oppure [PDF in inglese](../../workbook/chatgpt-ads.en.pdf). Le soluzioni iniziano a pagina 5.
- **Su GitHub** · [Leggi gli esercizi e apri le singole soluzioni](../../workbook/cases.it.md). Non devi installare nulla.
- **Con GPT, facoltativo** · Prima decidi in autonomia. Copia [l’esempio completo di Salice 1A](../../prompts/salice.it.txt) in una nuova conversazione oppure compila i due spazi nel [prompt riutilizzabile](../../prompts/template.it.txt). Usa soltanto dati inventati. Confronta la risposta con la soluzione.
- **Con Python o Codex, facoltativo** · [Prova quattro casi separati sulla misurazione](../../docs/offline.it.md). Il programma Python usa conteggi aggregati. Gli otto casi del quaderno richiedono di controllare singole righe e hanno una propria chiave di correzione.

## Il libro

Il laboratorio affianca [*ChatGPT Ads — Dalle conversazioni ai clienti*](https://www.amazon.it/dp/B0HKJSNCQY) di Michele Miconi. Prova Indaco e Quarzo dopo il capitolo 15 sulla misurazione, Salice dopo il capitolo 16 sui KPI e Vela dopo il capitolo 17 sulla rilettura di un test. Usa la scheda finale per scrivere chi effettuerà il prossimo controllo, quando e con quale effetto sulla decisione.

## Limiti

AiDefine ha creato i dati sintetici per questa raccolta di dicembre 2026. Finestre di attribuzione, vincoli e tetti di spesa sono inventati per le esercitazioni. Non descrivono le impostazioni predefinite della piattaforma o i risultati di inserzionisti reali. L’attribuzione da sola non dimostra quante iscrizioni in più abbia generato la pubblicità.

Il quaderno e gli esempi Python funzionano offline. La versione inglese dei prompt è una traduzione. Non abbiamo misurato l’apprendimento di media buyer reali. Gli eventuali servizi di intelligenza artificiale hanno requisiti di accesso propri. Il laboratorio non si collega ad account pubblicitari e non può modificare la spesa. È un progetto indipendente di AiDefine, senza affiliazione o approvazione da parte di OpenAI.

[Proponi un caso inventato](../../CONTRIBUTING.md) · [Dipendenze e crediti](../../docs/licences.md)
