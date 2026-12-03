# 🤖 folderIntelligence

*[English](README.md) · Italiano*

Parla con le tue cartelle: trova file duplicati, **comprende il contenuto** di documenti,
PDF (anche scansionati), immagini, Office, audio e video, li cerca per significato e li
organizza. Tutto con AI locale (llama.cpp dentro l'app e/o Ollama): nessun dato lascia il Mac.

## Installazione

```bash
cd ~/Progetti/folder-intelligence
python3 -m venv .venv
.venv/bin/pip install -e ".[dev]"     # oppure: .venv/bin/pip install -r requirements.txt
```

AI locale (opzionale, consigliata):

```bash
pip install llama-cpp-python # motore dentro l'app per testo e ricerca (vedi "Motori AI")
ollama pull gemma4:e4b       # il modello che capisce le richieste (alternative: qwen3.5:4b, qwen2.5:14b)
ollama pull qwen2.5:7b       # riassunti durante l'indicizzazione (llama.cpp riusa gli stessi file)
ollama pull bge-m3
ollama pull qwen3.5:9b       # immagini: serve `ollama serve` attivo
```

Modelli usati (tutti opzionali, configurabili con `--model`, `--vision-model`, `--embed-model`):

| Ruolo | Default | Serve per |
|---|---|---|
| testo | `gemma4:e4b` (con Ollama) | risposte alle domande, router delle richieste; si cambia nelle Impostazioni |
| visione | `qwen3.5:9b` | descrivere foto, screenshot, scansioni, fotogrammi video |
| embedding | `bge-m3` | ricerca per significato (multilingue) |

Strumenti di sistema usati se presenti: `tesseract` (OCR), `pdftotext`/`pdftoppm` (poppler),
`ffprobe`/`ffmpeg`, `sips`, `textutil`, `mdls`/`mdfind` (Spotlight).
Senza AI tutto funziona lo stesso: si usano regole, OCR e ricerca testuale.

## Lingue

Interfaccia, risposte e contenuti generati dall'AI (titoli, descrizioni, tag) sono in **italiano** o
**inglese**. La lingua è quella di macOS; si cambia con `--lang it|en` o `FI_LANG`. I comandi si
possono scrivere in entrambe le lingue; la ricerca trova anche documenti scritti nell'altra lingua
(gli embedding bge-m3 sono multilingua e la query viene espansa in italiano e inglese).
Le API scelgono la lingua per richiesta con l'header `Accept-Language` (o `?lang=`).

Tutto il testo che dipende dalla lingua sta in file YAML in `src/folder_intelligence/locales/`, mai nel codice:

- `languages.yaml`: lingue supportate e lingua di default;
- `messages/<lingua>.yaml`: ogni testo dell'app per chiave neutra (`_("duplicates.keep", path=…)`, plurali
  come `{one, other}`);
- `vocab/<lingua>.yaml`: il **vocabolario interno**, cioè le parole che i comandi riconoscono
  (`vocab.words("duplicates.words")`, `vocab.alt("search.verbs")`, `vocab.table("dates.months")`). Tutte le
  lingue sono riconosciute insieme, quindi funzionano anche le frasi miste italiano/inglese;
- `prompts/instructions.yaml` (in inglese, che i modelli locali seguono meglio) e
  `prompts/examples/<lingua>.yaml` (esempi di ogni lingua, uniti).

Per aggiungere una lingua: aggiungila a `languages.yaml` e crea i suoi file `messages`, `vocab` e
`prompts/examples`. `tests/test_i18n.py`, `tests/test_vocab.py` e `tests/test_prompts.py` segnalano chiavi
mancanti, segnaposto diversi e testi non più usati (`python -m folder_intelligence.i18n_extract --missing <lingua>`).

## Uso

### Chat interattiva

```bash
./start_chat.sh                          # chat su ~/Downloads
.venv/bin/python __main__.py ~/Desktop   # chat su un'altra cartella
folder-intelligence ~/Desktop            # se installato con pip install -e .
```

```
Tu › trovami i duplicati
Trovati 3 gruppi di duplicati in ~/Downloads (4 copie, 12.3 MB recuperabili):
[1] foto_vacanza.jpg — 4.1 MB × 2 (immagini)
    ✅ tengo:  foto_vacanza.jpg
    🚮 copia: foto_vacanza copia.jpg
Tu › cancella i duplicati
Sposterò nel Cestino 4 copie (12.3 MB) … Confermi? (sì/no)
Tu › sì
✅ 4 file spostati nel Cestino.
Tu › annulla l'ultima operazione
🔙 Ripristinati 4 file nella posizione originale.
```

La chat è a **pannelli**: conversazione a sinistra, box **Attività** a destra (sotto, se il
terminale è stretto). Ogni richiesta diventa un'attività: se dura più di ~1,5 s passa in
**background** e puoi continuare a scrivere; il box ne mostra fase, avanzamento, file in
lavorazione e tempo. Al termine il risultato compare nella conversazione (con eventuale
selettore di conferma). `attività` elenca quelle in corso, `ferma 3` interrompe la #3,
Ctrl+C ferma l'ultima, Ctrl+D o `esci` chiude (chiedendo conferma se ci sono attività).
`--classic` avvia la chat semplice senza pannelli.

Sotto il box Attività c'è l'**📅 Agenda**: le cose da fare aggiunte dalla chat ("ricordami di pagare
l'affitto domani", "aggiungi all'agenda rinnovare la patente il 20 dicembre"), in ordine di data —
scadute in rosso, quelle di oggi evidenziate, poi le prossime, poi quelle senza data; le ultime fatte
compaiono in grigio. Ogni richiesta di promemoria va in agenda (restano note solo le frasi informative
come "ricordati che …"); **senza data, la scadenza è tra 6 ore**. Date e orari capiti in italiano e
inglese: oggi/domani/dopodomani, giorni della settimana, "tra 3 giorni", "il 20 novembre", "20/12",
"2026-12-20", "alle 15", "alle 15:30". Ogni voce diventa anche un **evento nel Calendario di macOS**
(calendario "folderIntelligence", creato al primo uso; 30 minuti con avviso 15 minuti prima, o tutto il
giorno se non c'è l'ora; "fatto" lo segna con ✓, "elimina promemoria" lo cancella). macOS chiede il
permesso una volta (Privacy e sicurezza → Automazione). `FI_CALENDAR=<nome>` sceglie un altro
calendario, `FI_CALENDAR=off` lo disattiva. "fatto 2" segna la #2 come fatta, "riapri 2" la
riapre, "elimina promemoria 2" la toglie. Salvata cifrata (`agenda.enc`); API: `GET/POST /agenda`,
`PATCH/DELETE /agenda/{id}`.

I **risultati delle ricerche** vanno in **box nella colonna di destra**, sotto Attività e Agenda, senza
coprire la chat: ogni ricerca aggiunge un box e i precedenti restano (gli ultimi 5). Il box attivo è espanso
(prima i 3 più pertinenti, poi per cartella, con l'anteprima del passaggio trovato), gli altri mostrano le
prime righe. **F4** passa dalla chat ai box, **Tab/⇧Tab** cambiano box, **Esc** torna alla chat, **Ctrl+W** chiude
un box. **Mouse**: click su un box o un file per selezionarlo, doppio click per aprirlo, rotellina per scorrere; click sul titolo di un riquadro (▾/▸) per ridurlo o riaprirlo, **✕** ferma un processo in corso o chiude un box dei risultati, **⏸/▶** mette in pausa o riprende l'indicizzazione automatica, un click nella conversazione torna alla chat, un click su una risposta (Sì/No) risponde, un click su un comando utile esegue il tasto o scrive la frase nella riga di input. In basso a destra il box **💡 Comandi utili** mostra i tasti e le frasi utili in quel momento. Dentro un box: Invio apre il file, spazio lo mostra in **Quick Look**, **Ctrl+F** lo mostra nel Finder,
**Ctrl+P** copia il percorso, **Ctrl+D** fa una domanda su quel file. Le lettere non sono mai comandi: quello che
scrivi va nella chat (i filtri a parole agiscono sul box selezionato). Risultati nel Finder, ricerche salvate,
riconoscimento dei volti e nomi delle persone partono solo se li chiedi tu con parole tue: il router AI non
può mai aggiungerli a un piano. **Raffinare parlando**: "solo i pdf", "del 2024", "togli quelli in Downloads",
"ordina per data", "mostrali tutti". **Risultati nel Finder**: "metti i risultati nel Finder" / "etichetta
questi risultati come Bollette" aggiunge un'**etichetta del Finder** (nessun file spostato; default) oppure
crea una **cartella di alias** (si sceglie nelle impostazioni, cartella `~/Risultati`). Così la ricerca viene
anche salvata: i file nuovi che corrispondono si aggiungono col servizio in background. "salva questa
ricerca come Viaggi", "ricerche salvate", "apri la ricerca Viaggi", "ricerche recenti", "togli l'etichetta
Bollette". API: `GET /results/search` (filtri), `POST /results/finder`, `GET/POST /searches`,
`POST /searches/{nome}/run`, `DELETE /searches/{nome}`.

Il box **🌙 Indicizzazione automatica** nella colonna di destra mostra il servizio in background (spento / in pausa / al lavoro, con avanzamento), per ogni cartella sorvegliata quanti file sono già compresi dall'AI (barra, % e numero) e gli ultimi giri. A chat aperta l'indice lo tiene la chat e il servizio si mette in pausa: lo stesso lavoro lo fa allora la chat, quando non c'è nulla in corso e non scrivi da un minuto (stesse condizioni: attiva, alimentazione, Mac non impegnato), e si ferma dopo il file in corso appena scrivi.

**Lettura di foto e documenti.** Immagini e pagine scansionate passano dall'**OCR** (di default Apple Vision:
il motore di "Testo attivo" di macOS, sul Neural Engine; Tesseract come riserva; volendo un modello OCR locale
come `glm-ocr`). Se l'OCR trova un documento (scontrino, bolletta, estratto conto, schermata con testo) va al
**modello per i documenti** (`qwen3-vl:8b` se installato), che estrae anche i **campi**: tipo, data, importo,
valuta, emittente, numero. Le foto vanno al modello visivo generale. I campi rendono precise le ricerche:
"solo i pdf", "sopra 100 €", "tra 50 e 100 euro". I PDF digitali mantengono le **colonne delle tabelle**
(`a | b | c`); con `docling` installato (`pip install .[tables]`) i PDF con tabelle diventano tabelle
Markdown nella fase di comprensione. I modelli si scelgono in Impostazioni → *Modelli e lettura*; cambiare il
modello di ricerca ricalcola i vettori in background (la ricerca per parole continua a funzionare). I modelli
che llama.cpp non sa caricare (es. Qwen3.5) vanno a Ollama da soli.

**Persone e animali nelle foto.** Ogni foto riceve etichette della scena, numero di persone e animali
(Apple Vision, circa 0,05 s a foto, senza modelli di linguaggio): funzionano "foto con almeno 2 persone",
"foto di animali", "foto del mio cane", e le parole della scena diventano cercabili ("spiaggia", "montagna"). Le foto senza testo **non** vengono descritte dal modello visivo per default: capire una foto richiede ~0,45 s invece di ~15 s (Impostazioni → *Descrivi le foto con l'AI* per riattivarlo); documenti fotografati, scontrini e schermate passano ancora dal modello.
Il **riconoscimento dei volti** si attiva solo se lo chiedi ("attiva il riconoscimento dei volti", o le
Impostazioni): OpenCV YuNet + SFace (open source, ~40 MB, scaricati al primo uso e verificati con SHA-256)
trovano la stessa persona in più foto; gli animali si raggruppano con le impronte di Apple (sperimentale).
L'app non dà nomi da sola: chiede "chi è il gruppo 4?", rispondi "il gruppo 4 è Marco Rossi" e il nome viene
cercato nei **Contatti** del Mac (macOS chiede il permesso). Poi: "foto di Marco", "foto con Marco e Giulia",
"mostrami il gruppo 2" (volti in Quick Look). Impronte e nomi restano nell'indice cifrato; "cancella i dati
dei volti" li elimina tutti.

**Le richieste le interpreta il modello.** Ogni frase va al router AI (gemma4:e4b di default) insieme al
contesto della conversazione: la ricerca attiva con i primi risultati, gli altri box, l'ultima risposta, una
domanda sì/no in sospeso, il tuo nome. Così i seguiti ("un documento che sia recente?", "è un pdf?", "solo
quelle sopra 100 €") continuano la ricerca attiva e un argomento nuovo ("e la patente?") ne apre un'altra; se il
modello sceglie un filtro ma la frase non ne contiene, diventa una ricerca nuova. Le parole chiave servono solo
per sì/no/esci/aiuto e come riserva quando l'AI non c'è. Le azioni sui tuoi file o dati (etichette, ricerche
salvate, volti, nomi) proposte dal modello chiedono sempre prima: "Metto l'etichetta del Finder «X» su 6 file…
Procedo? (sì/no)". Misurato su frasi vere con contesto: 18/18, e 9/10 su frasi mai viste. Su 40 frasi vere (8 che
continuano una ricerca): gemma4:e4b 40/40 in ~0,3 s, qwen2.5:14b 40/40 in ~1,7 s, qwen3.5:4b 38/40 in ~0,7 s
con metà memoria.

**Duplicati ovunque.** "trova i duplicati" confronta insieme Downloads, Scrivania, Documenti, iCloud Drive
(file scaricati), le cartelle sorvegliate e la cartella di lavoro: un PDF salvato sia in Downloads sia in
Documenti viene trovato, e si tiene la copia nel posto più ordinato. Se nomini una cartella cerca solo lì. I
documenti con **stesso nome ma contenuto diverso** nella stessa cartella ("contratto.pdf", "contratto (1).pdf")
si vedono solo se li chiedi ("mostrami le versioni dei file"), mai proposti per il Cestino. Una cartella proposta
dal router AI vale solo se l'hai nominata tu nella frase. App e `node_modules` sono esclusi. I file solo su iCloud (non
scaricati) non si possono confrontare.

**Rinomina intelligente**: "rinomina i file con nomi strani" rinomina i nomi che non dicono niente (IMG_1234,
DOC_19884, scan0001, "ChatGPT Image …") in base al contenuto capito: "2025-02-05 Bolletta luce gennaio Enel.pdf",
solo se il contenuto è stato capito davvero (le foto senza testo restano come sono). "rinomina questi risultati", "rinomina tutti i file in Downloads". I file
restano nella loro cartella; anteprima vecchio → nuovo, conferma e "annulla l'ultima operazione".

**Modifiche ad app chiusa.** macOS tiene un registro delle modifiche ai file (FSEvents) anche quando l'app non
è aperta. L'app vi salva un segnalibro (cifrato, `watch.enc`); all'avvio chiede "cosa è cambiato da allora"
nelle cartelle sorvegliate e in quelle con file indicizzati, legge i file nuovi o modificati (passo veloce) e
toglie quelli cancellati, poi lo dice con una riga. Mentre è aperta (e nel servizio in background) ricontrolla
il registro ogni minuto. Una cartella appena sorvegliata viene letta per intero una volta; se macOS ha perso
una parte della storia, la cartella viene ricontrollata con il solito confronto per dimensione e data.

**Completamento delle cartelle (Tab).** Tab completa i nomi delle cartelle che l'app conosce (sorvegliate,
standard, con file indicizzati, dentro quella di lavoro) e, all'avvio, quelle trovate scansionando in background
i nomi delle cartelle della home (mai i file; 4 livelli di default, saltando cartelle nascoste, ~/Library,
pacchetti delle app e cartelle di codice; solo in memoria). Ricerca per prefisso con un trie, errori di
battitura tollerati dopo "in"/"cartella" (Levenshtein), prima le cartelle più usate. Impostazioni → *Cartelle
della home nel completamento*. Una cartella scritta solo per nome ("la cartella Private") si trova allo stesso modo.

**Dove cerca**: la ricerca guarda **ovunque** per default (tutte le cartelle indicizzate + Spotlight nella
home, non dentro ~/Library); se nomini una cartella ("… in Documenti") cerca solo lì. "Mi chiamo …" viene ricordato come proprietario dei file: il tuo nome non fa da filtro nelle ricerche (è in quasi tutti i tuoi documenti). Le domande di seguito come "è un'immagine o un pdf?" filtrano gli ultimi risultati.

**Banco di prova**: `folder-intelligence --bench-init ~/Campioni` scrive `bench.json` con i file della
cartella; aggiungi le risposte giuste (kind, date, amount, issuer, words), poi `folder-intelligence --bench
~/Campioni` confronta le combinazioni (attuale, OCR Apple, riassunti Qwen3.5, qwen3-vl per i documenti,
glm-ocr) con un indice temporaneo: risposte giuste per campo e secondi per file. Nulla esce dal Mac.

**Impostazioni** (`impostazioni`, o F3): le cartelle da indicizzare in automatico in background, quando
farlo (le cartelle si scelgono nella finestra "Scegli cartella" di macOS, che parte dalla home; inattivo da 2–30 minuti, solo con l'alimentazione collegata, solo se il Mac non sta facendo altro —
misurato sul carico medio della CPU), il modello per i riassunti, gli eventi nel Calendario, la lingua e la
memoria MCP. Attivando "Indicizza in background" si installa il LaunchAgent; ogni modifica si salva subito
(`settings.enc`, cifrato). "indicizza Documents in automatico" aggiunge una cartella direttamente dalla
chat. Il servizio poi scansiona da solo le cartelle sorvegliate: i file nuovi o modificati (anche dal
Finder) diventano cercabili, quelli cancellati escono dall'indice, e segue la comprensione con l'AI.
API: `GET/PUT /settings`, `POST/DELETE /settings/folders`, `POST /settings/background`. Le variabili
d'ambiente `FI_*` hanno sempre la precedenza.

Per rileggere la conversazione: **rotellina/trackpad**, PagSu/PagGiù o ⇧↑/⇧↓; Esc o Fine tornano
in fondo. Se arrivano risultati mentre stai leggendo più in alto, la vista resta ferma e compare
l'avviso "● nuovi messaggi". Poiché l'app cattura il mouse per la rotellina, premi
**Ctrl+T** (o F2) per **selezionare testo**: il mouse torna al terminale (trascina, ⌘C) e lo schermo
**resta fermo** (Terminale di macOS annulla la selezione a ogni ridisegno; gli aggiornamenti arrivano
all'uscita); Ctrl+T o Esc riattivano la rotellina. **Ctrl+Y** copia negli appunti l'ultima risposta. `--no-mouse` non cattura
mai il mouse.

Nella chat:
- **Tab** completa cartelle (`~/Doc` → `~/Documents/`, anche con spazi: `Foto\ Vacanze/`) e comandi (`trov` → `trovami i duplicati`);
- **↑/↓** scorrono i comandi precedenti (cifrati, anche tra sessioni); il suggerimento grigio dalla
  cronologia si accetta con **→**, **Tab** o Ctrl+E;
- `aiuto` mostra le 6 richieste più usate, `aiuto completo` tutti i comandi;
- le conferme (indicizzare, spostare nel Cestino, organizzare) si danno con un **selettore**:
  ←/→ (o la lettera iniziale) per scegliere, **Invio** per confermare, Esc per annullare; nel frattempo
  la riga di input sparisce, così scrivendo non si conferma mai per sbaglio. Per le modifiche ai file
  l'opzione preselezionata è "No";
- la barra di stato mostra al massimo 3 scorciatoie, quelle utili in quel momento;
- durante scansioni e classificazione compare una barra di avanzamento (🔍 ricerca file → 🧬 confronto contenuti → 🤖 classificazione).

Comandi (linguaggio naturale, scrivi `aiuto` in chat):

| Frase | Cosa fa |
|---|---|
| `analizza la cartella Downloads`, `analizza ~/Desktop` | scansione e riepilogo |
| `trovami i duplicati` | elenco gruppi di file identici |
| `cancella i duplicati` | sposta le copie nel **Cestino** (con conferma) |
| `trova foto simili` · `trova elementi simili` · `ci sono documenti quasi uguali?` | gruppi di file **simili ma non identici** (solo suggerimenti, nulla viene toccato) |
| `classifica i file`, `che file ci sono?` | categorie (regole + AI sul contenuto) |
| `organizza i file`, `organizza in ~/Archivio` | sposta in cartelle per categoria (con conferma) |
| `mostrami i 10 file più grandi` | file più ingombranti (istantaneo) |
| `indicizza la cartella` | legge e comprende il contenuto di ogni file |
| `cosa contiene IMG_2041.HEIC?` | spiega cosa c'è in un file |
| `cosa contiene la cartella Documents, fammi un riassunto` | panoramica di temi, tipi di documenti, periodi |
| `cerca la ricevuta dell'hotel`, `trova i documenti sulla macchina` | ricerca per nome, contenuto e significato |
| `quanto ho pagato l'hotel a Roma?` | risposta dai tuoi documenti, con fonti |
| `esporta il report in json/csv/md` | salva un report |
| `annulla l'ultima operazione` | ripristina i file spostati |
| `mostra lo storico` | audit di tutte le modifiche ai file |
| `annulla operazione 2`, `annulla operazione <id>` | ripristina un'operazione specifica |
| `ricordami di pagare l'affitto venerdì`, `cosa devo fare?`, `fatto 2`, `elimina promemoria 2` | **agenda**: cose da fare con data facoltativa, sotto il box Attività |
| `ricordati che le bollette vanno in Documents/Casa`, `cosa ricordi?` | memoria persistente (note) |
| `vai in ~/Documents` | cambia cartella di lavoro |

Le frasi vengono interpretate dall'AI locale (vedi 'Come capisce le richieste').

### Motori AI (strategy pattern)

Il codice parla solo con una facciata (`ai.AIEngine`); sotto, ogni capacità usa un **motore**
intercambiabile (`engines/`):

| Motore | Testo / router | Embedding | Immagini | Note |
|---|---|---|---|---|
| `llamacpp` | ✅ | ✅ | — | dentro l'app (llama-cpp-python, GPU Metal); JSON vincolato da grammatica |
| `ollama` | ✅ | ✅ | ✅ | servizio esterno `ollama serve` |
| `mlx` | predisposto | predisposto | predisposto | non ancora implementato |

Predefinito (`auto`): **testo e embedding con llama.cpp** se installato e se il modello è
disponibile, **immagini con Ollama**. Per scegliere: `--engine llamacpp|ollama|mlx|auto`,
`--vision-engine …`, `--embed-engine …` (o `FI_ENGINE`, `FI_VISION_ENGINE`, `FI_EMBED_ENGINE`).

llama.cpp **riusa i modelli già scaricati con Ollama** (`qwen2.5:14b`, `qwen2.5:7b`, `bge-m3`:
nessun nuovo download) oppure un file `.gguf` qualsiasi (`--model ~/modelli/x.gguf`). I modelli
salvati da Ollama nel formato a tensori separati (es. `qwen3.5:9b`) non sono leggibili da llama.cpp:
per questo le immagini restano su Ollama. Gli embedding sono identici a quelli di Ollama
(similarità 1.0), quindi l'indice esistente resta valido.

Memoria: i modelli si caricano al primo uso e si liberano dopo 10 minuti di inattività
(`FI_LLAMA_IDLE`). Se Ollama tiene in memoria la stessa copia del modello, viene liberata
(Ollama la ricarica da solo se serve); se la GPU è piena, llama.cpp libera i modelli di Ollama e
riprova una volta (`FI_LLAMA_FREE_OLLAMA=0` per disattivare). Altre opzioni: `FI_LLAMA_CTX`
(contesto, 8192), `FI_LLAMA_BATCH` (2048), `FI_LLAMA_FLASH_ATTN` (1).

Installazione: `pip install llama-cpp-python` (si compila con Metal in qualche minuto).

**Indicizzazione con poca memoria** (< 32 GB, o `FI_LOW_MEMORY=1`) e motori diversi per testo e
immagini: i file vengono analizzati a blocchi di 16 (`FI_PHASE_BATCH`): prima le letture visive
del blocco (modello di testo scaricato), poi la comprensione (modello visivo scaricato). I due
modelli grandi non stanno mai in memoria insieme; il costo è qualche secondo di ricarica per blocco.

**Aggiungere un motore:** crea `engines/<nome>.py` con una sottoclasse di `EngineStrategy`
(`generate_json`, `chat`, `describe_image`, `embed`, `available`) e registrala in
`engines/__init__.py`. `GET /status` mostra quale motore serve ogni capacità.

## Come capisce le richieste (router AI)

Ogni frase passa da un **router**: l'AI locale riceve l'elenco dei comandi (raggruppati in
analisi, ricerca, organizzazione, memoria, sistema, con i loro argomenti) e restituisce un **piano**
di 1-4 passi, vincolato da uno schema JSON. Esempi:

| Frase | Piano |
|---|---|
| `indicizza Documents e poi trova i documenti simili` | `index ~/Documents` → `similar ~/Documents (documents)` |
| `quanto spazio sprecano i doppioni nei download? poi esporta un report csv` | `duplicates ~/Downloads` → `export csv` |
| `ho fatto casino, rimetti tutto come prima` | `undo` |
| `che differenza c'è tra jpg e png?` | nessun comando: risponde l'AI |
| `rinomina tutte le foto con la data` | nessun comando: spiega che non può e cosa può fare |

Garanzie:
- comandi inesistenti e argomenti non validi vengono scartati; l'AI non può inventare comandi;
- al massimo **un** comando che modifica file per richiesta, sempre **per ultimo**, sempre con conferma;
- se un passo chiede una conferma (es. "prima devo indicizzare: procedo?") il piano si ferma e
  riprende dopo il "sì"; una nuova richiesta lo annulla;
- un passo senza cartella usa quella del passo precedente;
- scorciatoie senza AI (immediate): sì/no, esci, aiuto, annulla, vai in…, cronologia;
- se il motore AI non è disponibile o non risponde entro 25s si usano le regole a parole chiave.

Opzioni: `--router rules` (solo parole chiave), `--router-model qwen2.5:7b` (più veloce, meno preciso; funziona con qualsiasi motore;
anche `FI_ROUTER_MODEL`). API: `POST /route {"message": …}` mostra il piano **senza** eseguirlo;
`POST /chat` lo esegue e restituisce `data.route` e i risultati di ogni passo in `data.steps`.
Nuovi comandi entrano automaticamente nel catalogo del router: basta `description`, `group`, `params`.

## Modalità batch (senza chat)

```bash
python3 __main__.py ~/Downloads --duplicates                 # elenca duplicati
python3 __main__.py ~/Downloads --full-scan                  # classificazione completa
python3 __main__.py ~/Downloads --dedupe                     # dry-run rimozione duplicati
python3 __main__.py ~/Downloads --dedupe --apply             # esegue (Cestino)
python3 __main__.py ~/Downloads --organize --target ~/Archivio --apply
python3 __main__.py ~/Downloads --export csv -o report.csv
python3 __main__.py ~/Documents --index                      # indicizza i contenuti
python3 __main__.py ~/Documents --search "polizza auto"
python3 __main__.py ~/Documents --ask "quando scade l'affitto?"
python3 __main__.py --history                                # audit delle modifiche
python3 __main__.py --undo                                   # annulla l'ultima operazione
python3 __main__.py --undo 3f2a9c                            # annulla un'operazione specifica (id o n°)
```

Opzioni: `--no-ai`, `--no-vision`, `--model`, `--vision-model`, `--embed-model`, `--ollama-url`,
`--ai-limit N`, `--index-limit N`, `--memory json|inmemory|lightrag`.

## Comprensione dei contenuti (document intelligence)

`indicizza` analizza ogni file con il primo **estrattore** adatto, poi l'AI ne ricava
categoria, titolo, descrizione, tag, data e importo; infine calcola l'embedding.
Il risultato va nell'indice locale `~/.folder_intelligence/index.db` (SQLite + FTS5),
aggiornato in modo incrementale (rianalizza solo i file cambiati).

| Tipo | Come viene letto |
|---|---|
| testo, codice, CSV, JSON, email | lettura diretta |
| PDF | `pdftotext`; se scansionato → OCR (`pdftoppm` + `tesseract`) + modello visivo |
| Word/Excel/PowerPoint/OpenDocument | XML interno (nessuna dipendenza) |
| .doc, .rtf, .html, .webarchive | `textutil` (macOS) |
| immagini (anche HEIC) | `sips` → OCR `tesseract` + descrizione col modello visivo |
| audio/video | `ffprobe` (durata, tag, GPS) + fotogramma descritto dal modello visivo |
| archivi zip/tar | elenco dei file contenuti |
| qualsiasi file | metadati Spotlight (`mdls`: provenienza download, autore…) + `file` |

La **ricerca** fonde quattro segnali (reciprocal rank fusion): testo (FTS5, ignora accenti),
significato (embedding, con query espansa dall'AI in sinonimi), Spotlight (`mdfind`) e nome file.
Ogni risultato dice *perché* è stato trovato.

**Servizio document-intelligence esterno (opzionale).** Se configuri
`FI_DOCINTEL_URL` (es. `http://localhost:18081`) e `FI_DOCINTEL_TOKEN`, PDF e immagini passano
prima dal servizio (OCR Tesseract + layout docling + modello visivo); se non risponde si usano
gli estrattori locali.

## Prestazioni e cartelle iCloud

- La scansione legge **solo i metadati** (nome, dimensione, data): migliaia di file in decimi di secondo.
  Il contenuto viene letto solo quando serve (duplicati, indicizzazione).
- **Date nelle ricerche** ("estratto conto del 31/03/2024", "marzo 2024", "03-2024") fanno da filtro, non
  da parole qualsiasi: restano solo i documenti di quella data — scritta nel testo ("31/03/2024" cercata
  come frase), rilevata dall'AI, o nel nome del file.
- I comandi con una cartella esplicita ("indicizza Documents") la rendono la cartella di lavoro, così il
  "cerca …" successivo cerca lì. Se la cartella corrente non è indicizzata, ricerca e domande usano le
  altre cartelle indicizzate e lo dicono.
- **Indicizzazione in due tempi.** `indicizza` fa prima un **passo veloce** su tutti i file (testo,
  OCR, embedding: ~0,1 s a file, es. 711 documenti in 76 s) e annuncia subito "ricerca pronta"; poi la
  **comprensione con l'AI** (riassunti con `qwen2.5:7b`, `FI_INDEX_MODEL`; immagini col modello visivo;
  secondi per file) si fa subito solo fino a 10 file o con `indicizza in profondità`; altrimenti continua da
  sola quando la chat è ferma o il Mac è inattivo. `indicizza veloce` la salta. `--index-limit N` limita i
  file. I file non cambiati (stessa dimensione e data) non vengono mai riletti, e quelli spostati o
  rinominati nel Finder conservano la loro analisi. Dati, codice ed email non aspettano l'AI: le email
  prendono oggetto, mittente e data dall'intestazione, dati e codice si cercano così come sono.
- **Ricerca per foto.** Trascina un'immagine nella chat ("dove si trova questa foto?", "trova foto simili a …"):
  la stessa foto, le copie (ridotte, ricompresse, convertite), i ritagli e le versioni ruotate o fotografate,
  poi le foto con contenuto simile. Firme visive (dHash + griglia di colori 16×16 + proporzioni, con ritagli
  adattati) verificate con OpenCV ORB + RANSAC nei casi incerti; tecniche e soglie vengono dall'estensione
  Chrome image-finder, con controlli geometrici più severi e una protezione per le immagini quasi uniformi.
  Le firme stanno nell'indice cifrato e si calcolano in background.
- **Audio e video cercabili.** Nella comprensione con l'AI il parlato viene trascritto in locale con Whisper
  (`mlx-whisper`, GPU Apple, `whisper-large-v3-turbo`, lingua riconosciuta da sola; primi 30 minuti per file):
  "il vocale dove si parla del processo" lo trova per quello che viene detto. Impostazioni → *Trascrizione di
  audio e video*. Audio e video già indicizzati tornano in coda una volta.
- **Una sola lingua nell'indice: l'inglese.** Titoli, descrizioni, tag, campi dei documenti e descrizioni
  delle foto sono scritti in inglese qualunque sia la lingua dell'utente; la ricerca aggiunge da sé gli
  equivalenti inglesi delle parole (per testo e per significato), così una richiesta in italiano li trova.
- I file che non sono documenti non vengono mai letti: librerie e backup di app (backup della Rubrica
  `.abbu`, librerie Foto/Lightroom…) sono trattati come pacchetti; schede contatto, file di lock e
  frammenti interni con nomi-identificativo sono saltati.
- **Servizio in background** (`folder-intelligence --install-background`): un LaunchAgent che completa
  la comprensione quando il Mac è **in carica e inattivo** da `FI_IDLE_MINUTES` minuti (default 5), con
  priorità bassa (`taskpolicy -b`, I/O a bassa priorità). Si ferma appena usi il Mac o apri la chat (un
  lock garantisce che un solo processo scriva l'indice cifrato; la chat chiede al servizio di salvare e
  aspetta qualche secondo). Alla riapertura la chat dice cosa ha completato ("🌙 Mentre non usavi l'app
  ho compreso N file"). `--background-status`, `--uninstall-background`. Nei log solo conteggi.
- Ricerca ("cerca"): un documento compare solo se è davvero pertinente — nel testo devono esserci
  quasi tutte le parole cercate (2 su 2-3, metà oltre; articoli e forme elise come "dell'" ignorati)
  e la somiglianza di significato deve superare 0.53 (`FI_SEMANTIC_MIN`; misurato: pertinenti
  0.55–0.71, estranei ≤ 0.50). Se niente è pertinente risponde "nessun file pertinente" e dice
  quanti file non sono ancora stati letti. Le domande ("chiedi") usano criteri più larghi: le fonti
  le sceglie poi il modello.
- Elementi simili (`similarity.py`), solo suggerimenti:
  - **foto**: impronta visiva dHash 64 bit (immagine ridotta a 9×8 con `sips`, legge anche HEIC/RAW);
    simili se differiscono di ≤9 bit ("molto simili" ≤5, "vagamente simili" ≤13). Trova foto
    ridimensionate, ricompresse (es. inviate su WhatsApp), convertite, raffiche. Impronte salvate
    nell'indice cifrato: la seconda ricerca è istantanea. Suggerisce di tenere la più grande.
  - **documenti**: testo dall'indice (serve "indicizza"), confronto su gruppi di 5 parole: stesso testo
    in formati diversi (pdf/docx), bozze contenute nella versione finale. Suggerisce il più recente.
  - **versioni dal nome** nella stessa cartella: `preventivo.pdf` / `preventivo v2.pdf` / `… FINALE` /
    `… (1)`; le numerazioni (`estratto_1`, `_2`) non sono considerate versioni.
  - API: `POST /commands/similar {"path": "~/Pictures", "args": {"kind": "images|documents|all",
    "strictness": "strict|normal|loose"}}` → job in background, risultato in `result.data.groups`.
- Pacchetti macOS (`.rtfd`, `.pages`, `.numbers`, `.key`, `.app`, librerie Foto…) sono trattati come un
  file unico e mai aperti: spostarne il contenuto li romperebbe.
- Duplicati: dimensione → hash dei primi 64KB → SHA-256 completo, in parallelo.
  - **contenuto identico byte per byte** (non "simile": foto ridimensionate o PDF risalvati non sono duplicati);
  - hardlink e cloni APFS (`cp -c`, "Duplica" del Finder su APFS) sono segnalati ma **non** contati come
    spazio recuperabile, perché non occupano spazio in più;
  - originale da tenere: nome senza segni di copia (`foto 2`, `(1)`, `copia`, `Copia di…`), poi fuori da
    Download/Scrivania, poi il più vecchio;
  - prima di cestinare ogni copia viene **ricontrollato** che originale e copia esistano e siano ancora
    identici (i file possono essere cambiati dal Finder dopo la scansione); scansioni più vecchie di 2 minuti
    vengono rifatte;
  - "cancella tutto"/"eliminali" valgono come rimozione duplicati solo come frase secca: "cancella tutti i
    file pdf" **non** viene interpretato come rimozione duplicati.
- I file **solo su iCloud** (non scaricati) non vengono mai letti, per non forzarne il download.
- Ogni lettura ha un **timeout**: un file bloccato dalla sincronizzazione viene saltato e segnalato,
  non ferma più l'app. **Ctrl+C** interrompe l'operazione in corso.

## Privacy e cifratura

Tutto ciò che l'app salva è **cifrato a riposo con AES-256-GCM**; la chiave master (256 bit,
casuale) sta nel **Portachiavi di macOS** (servizio `folder-intelligence`). Cartella dati
`~/.folder_intelligence` con permessi 0700, file 0600.

| Dato | File | Protezione |
|---|---|---|
| indice dei contenuti (testi, OCR, descrizioni, embedding) | `index.db.enc` | DB SQLite cifrato per intero, usato solo in memoria |
| memoria/note | `memory.enc` | cifrata |
| audit delle modifiche | `audit.jsonl` | ogni riga cifrata e autenticata (manomissioni rilevate) |
| cronologia comandi (↑/↓) | `history.enc` | ogni voce cifrata |
| stato sincronizzazione MCP | `mcp_state.enc` | cifrato |

I vecchi file in chiaro vengono migrati automaticamente e sovrascritti prima della cancellazione.
I file temporanei (immagini convertite, pagine PDF renderizzate) sono in una cartella 0700
rimossa all'uscita. I report esportati (`esporta …`) sono invece in chiaro, perché li chiedi tu.

Limiti onesti: chi usa la tua sessione macOS sbloccata può leggere il Portachiavi; su SSD/APFS
la sovrascrittura non garantisce la distruzione fisica dei vecchi blocchi (FileVault la copre).

## Memoria MCP (local-memory)

Dopo ogni `indicizza`, la comprensione dei file viene registrata nella memoria MCP condivisa
(`local-memory`, `http://127.0.0.1:8000`, namespace `files:folder-intelligence`), sostituendo
la versione precedente (`supersedes`). Poiché quella memoria è **condivisa con tutti gli agenti**
(alcuni inviano il contesto a modelli cloud) e non è cifrata da questa app, ci sono 3 modalità:

| `--mcp-mode` / `FI_MCP_MODE` | Cosa finisce nella memoria MCP |
|---|---|
| `sealed` (default) | un inventario per cartella: quanti file per categoria/tipo e periodo. Nessun nome, titolo, testo o sottocartella |
| `summary` | anche una voce per file: titolo, tipo, data, descrizione e tag, ripuliti da email, IBAN, CF, telefoni, targhe, numeri lunghi (i nomi propri possono restare) |
| `off` | niente |

## Sicurezza

- Nessuna cancellazione definitiva: i duplicati vanno nel Cestino (`~/.Trash`).
- Ogni operazione mostra prima il piano e chiede conferma (in batch serve `--apply`).
- **Audit interno**: ogni modifica è registrata in `~/.folder_intelligence/audit.jsonl` (append-only,
  una riga cifrata per evento, scrittura con lock + fsync). Per ogni file: origine, destinazione, dimensione,
  data di modifica e SHA-256 (se noto), più la fonte (`cli`/`chat`/`api`). Gli annullamenti sono eventi a loro
  volta: lo storico non viene mai riscritto. Si può annullare **qualsiasi** operazione, anche in parte
  (es. se un file era sparito dal Cestino, lo si ripristina dopo). File modificati dopo lo spostamento
  vengono ripristinati e segnalati.
- File nascosti, symlink, `.git`, `node_modules` e bundle macOS (`.app`, `.photoslibrary`) vengono ignorati.
- L'originale tenuto in ogni gruppo è quello senza "copia"/"(1)" nel nome, poi il più vecchio.

## App per Mac

Un'app nella barra dei menu con una barra di ricerca flottante, come Spotlight: premi **⌃⌥Spazio** da
qualsiasi app (si cambia nelle Impostazioni), scrivi o chiedi, scegli il file.

```bash
mac/build.sh             # crea mac/build/Folder Intelligence.app, collegata al .venv di questo progetto
mac/build.sh --install   # la copia anche in ~/Applicazioni e aggiorna Finder › Servizi
```

- **Il motore è un processo figlio dell'app** (`folder-intelligence --app`): righe JSON su standard
  input/output, nessuna porta di rete, nemmeno locale. Precarica il modello AI e indicizza le cartelle
  sorvegliate mentre l'app è ferma. Se apri la chat nel terminale, l'app le lascia l'indice e lo
  riprende quando la chiudi.
- **Mentre scrivi**: risultati immediati dall'indice (nomi, titoli, testo; niente modello AI). **↵**
  chiede all'assistente (router AI, tutti i comandi della chat); le modifiche ai file chiedono sempre un
  sì, e per quelle il pulsante predefinito è No.
- **Integrazione col Mac**: anteprime vere, **spazio** per Quick Look, **⌘↵** mostra nel Finder,
  **⌘1–9** apre un fotogramma, trascini un risultato in Mail o nel Finder, trascini sul pannello una foto
  per trovarne le copie o una cartella per cercarci dentro, **Finder › Servizi › Chiedi a Folder
  Intelligence**, una notifica quando una richiesta lunga finisce a pannello chiuso, apertura al login.
- **Foto e persone** (barra dei menu, suggerimenti del pannello, o trascina una foto sul pannello):
  cerca con una foto o con un suo pezzo (trascina un rettangolo sopra; trova copie, ritagli e la foto
  da cui è stata ritagliata) e le persone nelle tue foto: attiva il riconoscimento dei volti, scrivi chi
  è ogni volto ("Chi è?"), clicca una persona per vedere le sue foto, o cerca «foto di Marco» nel
  pannello. I volti restano cifrati nell'indice; i due modelli OpenCV si scaricano una volta, la prima.
- Il disegno è un foglio provino da fotografo: i risultati sono stampe numerate, quella scelta si
  solleva dal foglio; la modalità scura è la camera oscura (`DESIGN.md`).
- Messaggi del motore: `~/Library/Logs/Folder Intelligence/engine.log` (solo l'ultimo avvio).

## API per l'app Mac

```bash
folder-intelligence --serve                 # http://127.0.0.1:8765 · documentazione interattiva su /docs
```

- In ascolto solo su `127.0.0.1`. Ogni endpoint (tranne `/health`) richiede
  `Authorization: Bearer <token>`; il token è in `~/.folder_intelligence/api_token` (permessi 0600).
- Lo schema OpenAPI (`/openapi.json`) può generare il client Swift (es. `swift-openapi-generator`).
- Le modifiche passano dagli stessi piani, conferme e audit della CLI.

| Metodo | Endpoint | Uso |
|---|---|---|
| GET | `/health`, `/status` | stato server, AI disponibile |
| POST | `/scans` `{path, duplicates, classify, index}` | avvia scansione/indicizzazione in background → `job` |
| GET · DELETE | `/scans/{id}` | avanzamento (`phase`, `done`, `total`, `fraction`, `detail`) · annulla |
| GET | `/commands` | tutti i comandi della chat, con parametri ed endpoint |
| POST | `/commands/{name}` `{path, target, args, wait}` | esegue **qualsiasi comando** come job; risposta completa se finisce entro `wait` secondi, altrimenti `202` |
| GET · DELETE | `/jobs` · `/jobs/{id}` | elenco/stato/risultato (testo + dati strutturati) · interrompe |
| POST | `/jobs/{id}/confirm` `{confirm}` | risponde alle conferme (`needs_confirmation`): spostamenti, indicizzazione |
| GET | `/jobs/events` | Server-Sent Events: avanzamento in tempo reale di tutti i job |
| GET | `/search?q=&path=` | ricerca ibrida (con `matched_by`) |
| POST | `/ask` `{question, path}` | risposta dai documenti con fonti |
| GET | `/describe?path=` · `/index/stats` | analisi di un file · stato indice |
| GET | `/summary?path=` | riepilogo cartella |
| GET | `/files?path=&category=&q=&sort=&limit=&offset=` | elenco file paginato |
| GET | `/duplicates?path=` | gruppi di duplicati |
| GET | `/folders?path=` · `/complete?text=` | navigazione cartelle · autocompletamento |
| POST | `/plans` `{kind: dedupe\|organize, path, target?}` | crea un piano (anteprima) |
| POST · DELETE | `/plans/{id}/apply` · `/plans/{id}` | esegue · scarta il piano |
| GET | `/operations` · `/operations/{id}` | audit delle modifiche |
| POST | `/operations/{id}/undo` · `/undo` | ripristina un'operazione · l'ultima |
| POST | `/chat` `{message, session_id?}` | chat (con `pending` quando serve conferma) |
| GET · POST | `/memory` | memoria |
| GET | `/export?path=&format=json\|md\|csv` | download report |

Ogni comando della chat ha la sua API: `POST /commands/largest {"path": "~/Documents", "args": {"n": 10}}`,
`/commands/search {"args": {"query": "polizza auto"}}`, `/commands/dedupe` (→ `needs_confirmation`,
poi `POST /jobs/{id}/confirm {"confirm": true}`), ecc. Il campo `result.data` contiene i dati
strutturati (elenchi di file, gruppi di duplicati, piani, risultati di ricerca…).

Esempio:

```bash
T=$(cat ~/.folder_intelligence/api_token)
curl -s -X POST -H "Authorization: Bearer $T" -H 'content-type: application/json' \
     -d '{"path":"~/Downloads"}' localhost:8765/scans
```

## Aggiungere un comando (skill)

Ogni comando è una classe in `src/folder_intelligence/commands/` (un file per comando),
caricata automaticamente. Puoi metterne anche in `~/.folder_intelligence/commands/`.

```python
# src/folder_intelligence/commands/free_space.py
from .. import shell
from ..i18n import N_, _
from .base import Command


class FreeSpaceCommand(Command):
    name = "free_space"
    group = "sistema"                                       # analisi | ricerca | organizzazione | memoria | sistema
    description = N_("Mostra lo spazio libero sul disco")   # usata dal router AI e da 'aiuto' (tradotta)
    examples = (N_("quanto spazio libero ho?"),)            # mostrati in 'aiuto' e dati al router
    keywords = ("spazio libero", "disco pieno", "free space", "disk full")  # riserva senza AI, ogni lingua
    priority = 30                                           # più basso = valutato prima

    async def run(self, ctx, intent):
        res = await shell.run(["df", "-h", str(ctx.directory)])   # comandi di sistema: sempre lista, mai shell
        return _("Spazio sul disco:") + "\n" + res.stdout
```

Poi aggiungi le traduzioni dei nuovi testi in `locales/en.json` (il test te li elenca).

Dentro `run` hai `ctx` con: `ctx.directory`, `await ctx.get_scan()`, `await ctx.get_duplicates(scan)`,
`ctx.ai` (facciata dei motori AI: `generate_json`, `chat`, `describe_image`, `embed`), `ctx.intelligence`
(analisi/indice/ricerca), `ctx.memory`, `ctx.pending` (piano da confermare → passa dall'audit),
`ctx.progress`, `ctx.cancel`. Il router AI conosce il comando da `description`, `examples`, `group`
e `params`: non serve altro per farlo usare nelle frasi libere.

Allo stesso modo un nuovo tipo di file si supporta con una classe in `extractors/`
(sottoclasse di `Extractor` con `extensions` e `async extract(path, ctx)`).

## Architettura

```
src/folder_intelligence/
  commands/      un file per comando della chat (plugin) + registro (base.py, __init__.py)
  engines/       motori AI intercambiabili (strategy): llamacpp, ollama, mlx
  extractors/    un file per tipo di contenuto (plugin): pdf, image, office, media, docintel…
  locales/       traduzioni (en.json); i18n.py: _(), lingua di macOS/--lang/Accept-Language
  agenda.py      cose da fare con data (cifrate), mostrate nel pannello
  dates.py       date in linguaggio naturale (it/en): filtri di ricerca, scadenze
  router.py      dalla frase al piano di comandi (AI + regole di riserva)
  similarity.py  foto e documenti simili
  intelligence.py pipeline di comprensione, ricerca ibrida, domande (RAG locale)
  crypto.py      AES-256-GCM, chiave nel Portachiavi macOS
  history.py     cronologia comandi cifrata
  mcp_memory.py  registrazione nella memoria MCP (sealed/summary/off)
  privacy.py     rimozione dati personali dai testi in uscita
  index.py       indice SQLite FTS5 + embedding
  ai.py          facciata AIEngine: un motore per testo, visione, embedding
  shell.py       comandi di sistema sicuri (mdfind, mdls, ffprobe, tesseract…)
  threads.py     I/O con timeout in thread daemon (cartelle iCloud/rete)
  plugins.py     caricamento automatico dei plugin
  models.py      FileInfo, DuplicateGroup, ScanResult
  scanner.py     scansione metadati + duplicati su richiesta
  classifier.py  categorie, RuleClassifier, FileClassifier
  organizer.py   piani organize/dedupe, apply, undo (per operazione)
  audit.py       registro append-only delle modifiche ai file
  completion.py  autocompletamento cartelle/comandi (CLI e API)
  api.py         API HTTP FastAPI per l'app Mac
  memory.py      Strategy: inmemory | json (default) | lightrag (con fallback)
  exporter.py    report JSON / Markdown / CSV
  intents.py     normalizzazione frasi ed estrazione percorsi
  assistant.py   sessione: il `ctx` passato ai comandi
  cli.py         argparse, chat classica, batch, avvio dell'interfaccia a pannelli
  tui.py         chat a pannelli con box Attività (prompt_toolkit full-screen)
  jobs.py        attività in background condivise da chat e API
  selector.py    selettore sì/no con le frecce (chat classica)
tests/           pytest
```

Variabili d'ambiente: `FI_LANG`, `FI_ENGINE`, `FI_ROUTER_MODEL`, `FI_OLLAMA_URL`, `FI_OLLAMA_MODEL`, `FI_VISION_MODEL`, `FI_EMBED_MODEL`,
`FI_DOCINTEL_URL`, `FI_DOCINTEL_TOKEN`, `FI_MCP_MODE`, `FI_MCP_URL`, `FI_MCP_NAMESPACE`, `FI_MASTER_KEY`, `FI_DEBUG`, `FI_HOME` (default `~/.folder_intelligence`), `FI_TRASH`, `FI_API_TOKEN`.

## Test

```bash
.venv/bin/python -m pytest
```

## Licenza

MIT — vedi [LICENSE](LICENSE).
