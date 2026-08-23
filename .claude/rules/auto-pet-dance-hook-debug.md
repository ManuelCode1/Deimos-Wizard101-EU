# Auto Pet — sessione di debug multi-giorno (iniziata 2026-08-21)

Segnalazione utente: "l'autopet non funziona" / "non preme le freccette".
Investigazione live con `DEIMOS_COMBAT_DEBUG=1`, istrumentazione temporanea
in `src/auto_pet.py` (log `[PET-DBG]`/`[PET-DANCE-DUMP]`, ancora presente
nel codice — vedi "Stato dell'istrumentazione" in fondo). Quattro bug
distinti trovati finora, due risolti, uno risolto solo in parte
(hang), uno ancora aperto (obiettivo principale: far premere le
frecce al bot da solo).

## Bug #1 — RISOLTO e verificato live (2026-08-21)

`nomnom()` (`src/auto_pet.py`) cercava il popup NPC-range del sigillo
chiamato `'Dance Game'` — il client (italiano, ma qui il testo interno era
comunque diverso, non una traduzione) mostra `'Just dance!'`. Non
matchava mai, quindi il bot restava bloccato per sempre PRIMA ancora di
aprire la finestra di sfamamento, senza nessun errore/log (nessuna
istrumentazione esisteva ancora a quel punto). Fix: 3 occorrenze di
`'Dance Game'` → `'Just dance!'` in `nomnom()`.

## Bug #2 — RISOLTO e verificato live (2026-08-21)

`dancedance()` aspettava che il testo del box azione diventasse
esattamente `"<center>Go!"` per capire quando parte un turno. Il client
italiano cicla tra `'<center>Segui le frecce...'` → `'<center>Via!'` →
`'<center>Fatto!'` — non mostra mai la stringa inglese. Stessa classe di
bug della localizzazione italiana già documentata altrove nel progetto
(`.claude/rules/running-and-debugging.md`). Fix: 2 occorrenze di
`"<center>Go!"` → `"<center>Via!"` in `dancedance()`.

**Effetto combinato dei fix #1+#2**: il bot ora rileva correttamente
apertura del minigioco e transizioni di round. Prima di questi fix il
flusso restava bloccato per sempre alla primissima attesa, quindi
l'auto-pet non faceva letteralmente nulla. Ora avanza — se il giocatore
gioca il minigioco a mano, il bot rileva il completamento e sfama il pet
normalmente invece di restare bloccato.

## Bug #3 — APERTO: DanceGameMovesHook non si attiva (PatternFailed)

`DanceGameMovesHook` (`src/dance_game_hook.py`) cerca il pattern di 7 byte
`\x48\x8B\xF8\x48\x39\x70\x10` in `WizardGraphicalClient.exe` per agganciare
il punto dove il gioco legge la mossa corrente, e scriverla in un buffer
leggibile (`read_current_dance_game_moves()`). Il pattern fallisce con
`PatternFailed` — la patch KingsIsle più recente ha ricompilato quella
funzione e i 7 byte non esistono più nel modulo.

**Ricerca fuzzy statica (tools/diagnostics/_probe_dance_hook_pattern.py,
2026-08-22): fallita per motivo opposto a quello atteso.** Non zero
risultati ma **60+ risultati** anche con un solo byte jolly — il pattern
è un idioma generico del compilatore MSVC per l'accesso a un
`std::string` con controllo SSO (`mov rdi,rax; mov rax,[rax+X];
cmp [rax+18],8; ...`), compare ovunque nel modulo. Non è mai stato un
pattern realmente unico da solo — evidentemente nella build precedente
"funzionava" per coincidenza/contesto che ora è cambiato. Una ricerca
fuzzy a byte singolo/doppio non può disambiguare da sola: serve contesto
dinamico (quale occorrenza esegue DAVVERO mentre il minigioco gira).

**Tentativo di bypassare l'hook leggendo la UI direttamente (2026-08-22/23,
in corso).** Invece di riparare l'hook, si è provato a leggere la mossa
mostrata a schermo senza memoria di gioco:

1. Dump dell'albero finestre sotto `wndControls` (path:
   `['WorldView','PetGameSplash','','PetGameDance','wndControls']`):
   trovato `wndMoveBkg/imgMove` — un controllo immagine, `name()` fisso,
   `maybe_text()` sempre `None`/`''`. La mossa è un'icona/texture, non
   testo leggibile via `maybe_text()`.
2. Scansione byte-diff (before/after) dello struct di `imgMove`
   (`window.base_address`, 0x600 byte) round per round, stesso schema già
   usato con successo altrove nel progetto per l'offset di
   `hanging_effects` (vedi `.claude/rules/combat-config-dsl.md`). **Unico
   candidato ricorrente finora**: offset relativo 587 (rispetto alla base
   di `imgMove`) — round 1: `0→4`, round 2: `4→0`. Toggle pulito e
   stabile su 2 sole osservazioni, ma **solo 2 valori visti finora** (0 e
   4), non i 4 attesi per le 4 direzioni (`_dance_moves_transtable =
   "abcd"→"WDSA"`). Non ancora correlato con la freccia realmente
   mostrata a schermo (nessuna conferma visiva dell'utente finora) — può
   essere il flag giusto che ha mostrato solo 2 delle 4 direzioni in 2
   round, oppure un flag interno non correlato (es. animazione/hover) che
   coincide per caso.
3. Scansione anche dell'oggetto `PetGameDance` (livello sopra
   `wndControls`, path `dance_game_action_textbox_path[:3]`, 0x800 byte):
   trovati diff a offset 224-231 e altri, ma sembrano byte di un float
   (pattern a 4 byte ripetuto due volte, coerente con un timer/contatore
   di animazione), non un piccolo intero ciclico — nessun candidato
   pulito trovato qui finora.

**Prossimo passo reale per chiudere il bug #3** (nessuno dei due ancora
fatto):
- **Opzione A (più economica)**: raccogliere più round con
  **correlazione a occhio dell'utente** — l'utente guarda lo schermo e
  comunica in tempo reale quale freccia appare ad ogni round, mentre il
  log cattura lo snapshot; verificare se offset 587 (o un altro trovato
  nel frattempo) assume 4 valori distinti coerenti con le 4 frecce
  osservate.
- **Opzione B (più robusta, più invasiva)**: sessione con
  `tools/diagnostics/_hw_watchpoint.py` — breakpoint hardware di
  scrittura su `imgMove.base_address + 587` (ora che abbiamo un
  candidato concreto, il problema "non ho un indirizzo da guardare" del
  breakpoint hardware è risolto) mentre il minigioco gira dal vivo, per
  vedere quale istruzione scrive lì e ricostruire il pattern di hook
  corretto da quell'istruzione (non più dal pattern originale, ormai
  troppo generico).

## Bug #4 — trovato live, NON risolto: `dancedance()` va in hang se il minigioco finisce prima di 5 round

`dancedance()` fa `for round_index in range(5):` incondizionato — assume
sempre 5 round reali. Osservato live (2026-08-23): dopo il round 2, il
testo del box azione è rimasto `''` (stringa vuota) per 170+ secondi
consecutivi — il minigioco/la finestra probabilmente si erano già
chiusi/conclusi (rewards screen, o l'utente aveva finito i round
disponibili), ma il ciclo `while (_cur_text := await
action_window.maybe_text()) != "<center>Via!":` continua a interrogare
un testo che non tornerà mai `"<center>Via!"`, bloccando per sempre.
L'utente ha dovuto disabilitare manualmente "Auto Pet" per uscirne.

Fix non ancora scritto. Andrebbe aggiunto un controllo tipo "se
`action_window`/`pet_feed_window_visible_path` non è più visibile, esci
dal ciclo invece di continuare ad aspettare" — stesso pattern già usato
altrove nel progetto (`StallWatchdog` in `src/teleport_math.py`,
`safe_wait_for_zone_change` vs `wait_for_zone_change` bare) per lo stesso
tipo di attesa-senza-timeout. Non ancora implementato: priorità minore
rispetto al bug #3 (l'utente può comunque uscire disabilitando il
toggle), ma è un vero baco, non solo un sintomo del #3.

## Sessione breakpoint hardware (2026-08-23, dopo l'analisi video)

Correlazione video↔log confermata con timestamp precisi (video registrato
dall'utente, `ffmpeg` per estrarre fotogrammi + fogli di contatto):
round 1=giù, round 2=sinistra, round 3=destra, round 4=su. **L'offset 587
di `imgMove` non regge**: `0→4` passando da giù a sinistra, ma resta
fermo a 4 sia per destra che per su — non è un encoding a 4 valori
pulito, quasi certamente un flag non correlato alla direzione.

Esteso `tools/diagnostics/_hw_watchpoint.py` con `watch_addresses()` (fino
a 4 indirizzi simultanei su Dr0-Dr3, con lettura di Dr6 per capire quale
slot ha scattato) e integrato direttamente in `dancedance()`
(`src/auto_pet.py`) via `loop.run_in_executor` — niente script esterno,
per evitare un doppio-hook in conflitto con quello già attivo di Deimos
sullo stesso processo.

**Primo tentativo (offset 587/588 di `imgMove`): fallito per rumore.**
Scatta 60/60 hit dalla STESSA istruzione (`0x7FF65E3818EB`,
`mov [rdi+0x24B], al`) in ~2.6s, ogni round, PRIMA ancora che il round
arrivi a "Via!" — è un flag riscritto ~20-25 volte al secondo (un
refresh di rendering generico), non legato alla direzione. Il buffer di
`max_hits` si esaurisce su questo rumore e i bersagli veri non hanno mai
la possibilità di scattare. Rimosso dal watch.

**Secondo tentativo (solo `txtAction` pointer+lunghezza a `base+584`/
`base+600`, i campi che `Window.maybe_text()` legge davvero — vedi
`window.py:179-213`): scatta pulito e ripetibile, 3-4 hit per round,
sempre dalla stessa istruzione (`0x7FF65CE2549E`).** Disassemblato a
mano (capstone non installato nel venv): la sequenza è chiaramente
un'assegnazione di stringa generica (`cmp rsi,8` = controllo capacità
SSO, `mov [rcx+0x10], r14` = scrive la lunghezza, poi `call` a una
routine di copia, poi terminatore nullo a 16 bit). **I registri catturati
confermano che i 3 hit per round corrispondono esattamente a
`<center>Via!` (12 caratteri), `<center>Fatto!` (14) e
`<center>Segui le frecce...` (26)** — cioè questa è la routine generica
"imposta il testo di QUALSIASI controllo testo", riusata per tutti e tre
gli stati. Tecnicamente un successo (breakpoint hardware confermato
affidabile end-to-end, con tanto di disassemblato leggibile), ma inutile
per il bug #3: la freccia è un'icona/texture su `imgMove`, un meccanismo
completamente diverso da questo assegnamento di testo, quindi questa
pista non porta al campo che cerchiamo.

**Stato**: la tecnica del breakpoint hardware è validata e funziona bene
quando punti al bersaglio giusto - il problema rimasto è che non abbiamo
ancora trovato QUALE campo/routine imposta davvero l'icona/direzione.
Nessun candidato "silenzioso, cambia esattamente una volta a round,
4 valori distinti" è stato trovato in `imgMove` o `PetGameDance` nei
primi 0x600/0x800 byte scansionati. Prossimo passo realistico se si
continua: o (a) scansionare oltre 0x600/0x800 byte nello struct, o (b)
seguire la `call` catturata sopra con un disassemblatore vero
(`pip install capstone`, non fatto) per vedere se la funzione CHIAMANTE
di questa routine di testo imposta ANCHE l'icona nelle righe vicine
(pattern comune: una funzione "avvia nuovo round" che chiama sia
"imposta testo" sia "imposta icona" una dopo l'altra) - richiederebbe
leggere l'indirizzo di ritorno dallo stack (RSP è già catturato nei
log) per risalire al chiamante.

## Sessione con disassemblatore vero (2026-08-23, stesso giorno, dopo il breakpoint sullo stack)

Il fix del timing (leggere lo stack SINCRONAMENTE nell'istante dell'hit,
dentro `watch_addresses()` in `_hw_watchpoint.py`, non più in modo
asincrono dopo — lo stack è transitorio e viene sovrascritto appena il
thread riprende) ha funzionato: candidati di chiamante reali e stabili
catturati con `mov dword [rdx], N` per N=0,1,2 su tre indirizzi quasi
identici (`0x7FF65D650020`/`0x7FF65D650090`/`0x7FF65D6500F0`, distanziati
di ~0x70-0xD0 byte).

Installato `capstone` in modo effimero (`uv run --with capstone ...`,
NON aggiunto alle dipendenze del progetto) per un disassemblato vero
invece di decodifica a mano - molto più affidabile. Con questo si è
mappata la catena completa, **tutta leggibile via letture statiche di
memoria, senza bisogno di altri round giocati dal vivo**:

1. **Le tre funzioni "SetState" trovate** (`0x7FF65D650020`=stato 1,
   `0x7FF65D650090`=stato 0, `0x7FF65D6500F0`=stato 2) sono i setter
   della macchina a stati di fase del round (quasi certamente
   Fatto!=0, Segui le frecce...=1, Via!=2, coerente con l'ordine ciclico
   osservato). Ognuna: (a) mette in coda l'indice di stato + una durata
   float specifica per stato su un oggetto a `[rcx+0x928]` (coda) e
   `[rcx+0x964]` (durata) - `rcx` è quasi certamente `PetGameDance`
   stesso (offset 0x838 controllato all'ingresso corrisponde a un flag
   già visto altrove), poi (b) chiamano tutte una funzione condivisa
   `0x7FF65D652190` ("applica lo stato in coda").

2. **`0x7FF65D652190` (applica-stato) decodificata**: legge l'indice di
   stato appena accodato da `[rcx+0x928][r8*4]` (`r8` = contatore letto
   da `[rcx+0x940]`), lo confronta con un valore precedente da
   `[rcx+0x908]`, e usa il risultato (`0` o `4`, via `cmove`) come
   indice `rbx` in **due tabelle separate** di puntatori a 8 byte
   (`[rip-relativo + rbx*8 + 0x31caff8]` e `+0x31cb020`, offset diversi
   di soli 0x28 byte - probabilmente tabelle parallele: stringhe e
   qualcos'altro). La prima tabella alimenta una chiamata che poi
   raggiunge `[rdi+0x650]` (con ogni probabilità il puntatore a
   `txtAction`) tramite una vtable-call (`call [rax+0x160]`) - questo
   È il percorso che assegna il testo, confermato collegandosi
   esattamente alla routine `0x7FF65CE2549E` già trovata prima.
   La seconda tabella alimenta `call 0x7FF65E36F7E0`.

3. **`0x7FF65E36F7E0` decodificata**: si è rivelata una funzione di
   formattazione stringhe GENERICA (sostituzione di placeholder `|`,
   concatenazione con logica SSO identica a quella vista nel bug #3
   originale) - quasi certamente un `Localize(templateId, argomenti...)`
   condiviso da tutto il client, non specifico all'icona/direzione.
   **Vicolo cieco**: non porta alla freccia, è un ramo diverso della
   plumbing di localizzazione generica.

**Conclusione di questa sessione**: la macchina a stati delle 3 fasi
(Segui/Via/Fatto) è ormai completamente mappata, ma NESSUNO dei rami
seguiti finora tocca la direzione/icona - `rbx` nella tabella-lookup
codifica solo la FASE (0-2, con 4 come fallback), non la freccia (che ha
4 valori possibili). La direzione deve essere scelta e letta da un posto
completamente diverso (probabilmente all'avvio del round, prima che
questa macchina a stati entri in gioco - es. un RNG chiamato una volta a
inizio round che scrive il valore scelto in un campo non ancora
identificato), e serve un'altra sessione di indagine per trovarlo (o
guardare il chiamante DI PIÙ ALTO LIVELLO che invoca `SetState(1)` per
la prima volta in un round, non quello già esplorato qui).

## Ultimo tentativo: breakpoint di ESECUZIONE sul chiamante (2026-08-23, stesso giorno)

Per risalire con certezza (non euristica) al vero chiamante di
`SetState(1)` (l'entrata della fase "Segui le frecce..."), si è aggiunto
a `_hw_watchpoint.py` la cattura sincrona dei byte di stack
(`capture_stack_bytes`, letti DENTRO il loop di watch, prima di
`ContinueDebugEvent` - leggerli dopo, lato async, sarebbe stato troppo
tardi: lo stack è transitorio) e si è usato un breakpoint di
**esecuzione** (non scrittura) sull'indirizzo di ingresso di
`SetState(1)` (`0x7FF65D650020`). Su una `call`, `[RSP]` all'ingresso
della funzione è garantito essere l'indirizzo di ritorno - nessuna
euristica di scansione necessaria.

**Trovato il vero chiamante, in modo affidabile (4/4 hit identici)**:
`0x7FF65DFD6281`. Disassemblato (lettura statica pura, senza bisogno di
breakpoint, una volta noto l'indirizzo): si è rivelato parte del
**dispatcher di messaggi generico del motore** - itera una lista di
observer/handler (chiamate vtable su una linked list), e più sotto
confronta letteralmente la stringa `"MSG_Command"` (visibile nei byte
come `movabs rcx, 0x6d6d6f435f47534d` + confronti successivi) - un
sistema di eventi generico usato in tutto il client, non specifico al
minigioco della danza. La catena di chiamate, invece di restringersi
verso la risposta, si è dissolta in infrastruttura sempre più generica.

**ATTENZIONE - trovato un bug reale nel tooling diagnostico stesso**: il
breakpoint di ESECUZIONE ha prodotto 4 hit con registri (inclusi RSP)
BIT-PER-BIT IDENTICI in meno di 10ms - segno chiaro che l'esecuzione non
avanzava mai oltre l'istruzione trappolata (per un breakpoint hardware di
tipo EXECUTE, a differenza di uno WRITE, il resume deve gestire
correttamente l'avanzamento oltre l'istruzione o si rischia di
ritriggerarsi sulla stessa istruzione all'infinito - non implementato
correttamente in `_set_hw_breakpoints_on_thread`/`watch_addresses` per
`COND_EXECUTE`). **Il client Wizard101 si è chiuso inaspettatamente
subito dopo questa cattura** (`ClientClosedError` nei log immediatamente
dopo). Non è stato possibile stabilire con certezza se il bug del
breakpoint abbia causato la chiusura o sia stata una coincidenza, ma la
correlazione temporale è sospetta abbastanza da NON riprovare breakpoint
di tipo EXECUTE senza prima sistemare l'avanzamento post-hit. I
breakpoint di tipo WRITE usati nel resto della sessione non hanno mai
mostrato questo problema (il trap avviene DOPO la scrittura, RIP è già
sull'istruzione successiva, nessun rischio di ri-trigger).

## Secondo crash, dopo il fix del bug di re-trigger (2026-08-23, stesso giorno) — cambio di diagnosi

Corretto il bug del breakpoint EXECUTE (Resume Flag non impostato, causa
di re-trigger infinito) in `_hw_watchpoint.py`, validato con un
self-test dedicato su notepad.exe usa-e-getta (1 solo hit per 1 sola
chiamata, confermato). Ridotto il rischio al minimo: bersaglio
chirurgico singolo (`0x7FF65DFD627E`, l'istruzione `call [rax+0x18]`
già identificata via disassemblato), `max_hits=1`, timeout breve.

**Il client si è chiuso di nuovo, comunque**, questa volta mentre il
breakpoint era armato e in attesa (nessun hit mai registrato prima
della disconnessione - log: `Client '' disconnected` ~5.5s dopo
l'armamento, nessuna riga "HW watch got" prima). Il bug del re-trigger
era escluso (fix già applicato e validato), quindi la causa non può
essere quella.

**Nuova diagnosi, più probabile**: non è (solo) un bug nel codice di
watch, è **il client stesso di Wizard101 che reagisce alla presenza di
un debugger hardware** (`DebugActiveProcess` + registri Dr0-Dr7) -
plausibilmente un controllo anti-cheat che rileva i registri di debug
hardware (la tecnica di iniezione più comune per i cheat nei giochi) e
disconnette il client come misura di sicurezza, indipendentemente da
cosa si stia effettivamente osservando. Due chiusure consecutive
correlate all'attacco del debugger (una col bug, una senza) è un
pattern troppo forte per essere solo il mio codice.

**Conclusione: i breakpoint hardware (`_hw_watchpoint.py`,
`DebugActiveProcess`) NON vanno più usati contro il client di gioco
reale.** Il rischio non è più "bug da correggere" ma "il gioco stesso
reagisce all'attacco del debugger" - una categoria di rischio diversa e
non aggirabile con più attenzione al codice. Qualsiasi indagine futura
sul bug #3 dovrà usare tecniche che non richiedano `DebugActiveProcess`
(es. scansioni byte-diff statiche più ampie, o accettare che il
gioco automatico delle frecce resti fuori portata con gli strumenti
attuali).

## Scansione statica allargata con prova decisiva (2026-08-23, stesso giorno) — nessun campo regge nemmeno qui

Dopo aver escluso i breakpoint hardware, tornati alla tecnica sicura
(byte-diff prima/dopo, nessun debugger) ma allargata fino a 0x1200 byte
per `PetGameDance` (prima si fermava a 0x800, PRIMA della zona
0x838-0x964 scoperta via disassemblato). **Trovato e corretto anche un
mio bug di pulizia**: nel rimuovere il codice del breakpoint avevo
lasciato un riferimento a `_hw_watch_future` non più definito
(`NameError`), che faceva crashare `auto_pet_loop` al primo round —
un'intera registrazione video da 3 minuti dell'utente sprecata per
questo prima di trovarlo e sistemarlo.

Con il fix vero, sessione da 5 round tutta pulita, nessun crash. Le
frecce nel video erano visibili solo per una frazione di secondo
(non ai secondi interi campionati prima) - individuate con un rilevatore
automatico del colore (script Python/Pillow, non a occhio) sulla zona
del cerchio icona, poi confermate a piena risoluzione: **round1=destra,
round2=sinistra, round3=destra, round4=sinistra**.

Avere DUE coppie della stessa direzione ripetuta ha permesso il test
decisivo: un campo che codifica davvero la direzione deve dare lo
STESSO valore alle due occorrenze della stessa freccia. Nessuno dei
campi che cambiano ogni round lo fa - es. offset 960-962 di `imgMove`:
round1 (destra) → `(48,14,41)`, round3 (destra) → `(84,102,221)`,
valori completamente diversi nonostante la stessa freccia. Lo stesso
vale per tutti gli altri offset osservati (587, 593, 600-602, ecc.) -
tutti "rumore" che cambia ad ogni round indipendentemente dalla
direzione ripetuta o no.

**Conclusione, con prova diretta stavolta (non solo assenza di
segnale)**: la direzione non è leggibile come un valore stabile in
nessuno dei campi scansionati, nemmeno nella zona allargata. O il gioco
la ricalcola/offusca deliberatamente ad ogni round (plausibile,
trattandosi di un minigioco anti-cheat-sensibile), o vive in una zona di
memoria non ancora scansionata e non individuabile senza i breakpoint
hardware ormai esclusi per sicurezza. Con questo, la scansione statica
byte-diff è stata spinta fino al limite verificabile (non solo
"non abbiamo trovato nulla", ma "abbiamo verificato con un test a prova
di coincidenza che i candidati non funzionano").

## Verdetto finale (2026-08-23)

Sessione di indagine chiusa qui, per decisione esplicita dopo lo spavento
del crash. Bilancio:

**Bilancio finale della sessione multi-giorno**: due bug reali trovati e
risolti dal vivo (popup `'Just dance!'`, testo round `'Via!'`) - l'auto-
pet ora funziona correttamente quando il minigioco viene giocato a mano.
Il bug #3 (gioco automatico delle frecce) resta aperto dopo un'indagine
molto approfondita (fuzzy pattern scan, byte-diff scanning, breakpoint
hardware multi-round, disassemblato reale con capstone) - la macchina a
stati di fase è ormai ben mappata, ma il campo/funzione che sceglie e
legge la direzione non è stato ancora isolato. Continuare richiederebbe
un'altra sessione dedicata (partire dal chiamante di `SetState(1)` a
inizio round, o una scansione byte-diff mirata su `PetGameDance` negli
offset 0x900-0x970 appena scoperti, finora mai scansionati).

## Stato dell'istrumentazione temporanea (da rimuovere a fine indagine)

`src/auto_pet.py` contiene ancora, al 2026-08-23:
- Log `[PET-DBG]` in `nomnom()` (attesa popup, attesa apertura finestra).
- `_dump_window_tree()` + chiamata one-shot in `dancedance()` (dump
  albero `wndControls`).
- Log `[PET-DANCE-DUMP]` per l'attesa di `"<center>Via!"` per round.
- Snapshot byte-diff di `imgMove` e `PetGameDance` per round (0x600/0x800
  byte), log dei diff grezzi (non più filtrati per "forma a lettera" —
  il filtro iniziale 0x61-0x64/0-3 si è rivelato troppo stretto e ha
  nascosto l'unico candidato utile trovato finora, offset 587, alla
  prima passata).
- Guardia `try/except HookNotActive` attorno a `post_keys(...,
  read_current_dance_game_moves())` per non far crashare
  `auto_pet_loop` mentre l'hook resta rotto.

Non rimuovere questa istrumentazione finché il bug #3 non è chiuso (o
esplicitamente abbandonato) — è quello che ha permesso di trovare tutto
il resto in questa sessione.

## Cronologia sessioni

- **2026-08-21**: trovati e fissati bug #1 e #2. Trovato bug #3 (hook
  rotto), tentata ricerca fuzzy statica (fallita per troppi match, non
  zero). Iniziata l'istrumentazione UI-tree/byte-diff.
- **2026-08-22/23**: raccolti i primi round reali con byte-diff su
  `imgMove`/`PetGameDance` dopo il fix del bug #2 (prima non si arrivava
  nemmeno a un round vero). Trovato candidato offset 587 (2 sole
  osservazioni, non conclusivo). Trovato bug #4 (hang a fine minigioco)
  mentre si aspettavano altri round.
