# Deimos su Wizard101 Italia (KingsIsle) — sessione debug 2026-08-12

## Ultimo aggiornamento: auto quest/dialoghi/dungeon/auto combat RISOLTI
Vedi in fondo al file le sezioni Fix 10/11/12 per la catena completa dei
fix sull'auto combat, confermati dal vivo. Il resto del documento descrive
il lavoro (completo e confermato) su hook, GUI, auto quest, dialoghi e
dungeon.

## STATO FINALE (auto quest): RISOLTO, CONFERMATO END-TO-END DALLA GUI VERA
Tutti e 8 gli hook usati da `activate_all_hooks()` (player, quest,
player_stat, client, root_window, render_context, movement_teleport,
drops_toggle) sono confermati funzionanti con dati reali dal gioco vivo.
`client.teleport()`, la lettura testo UI (`client.root_window`), il
dialogo con gli NPC (F3+F4) e l'ingresso nei dungeon sono stati testati
dal vivo con successo, dalla GUI reale di Deimos, non solo da script.

## Client di gioco
- Installato come `Wizard101(IT)` (localizzazione italiana KingsIsle, non un
  launcher separato tipo Gameforge) in
  `C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)`.
- Binario `Bin\WizardGraphicalClient.exe` — stesso nome/hook target che
  wizwalker si aspetta.
- **Revisione client**: `r799379.Wizard_1_590` (da `Bin\revision.dat`).

## Root cause di fondo: pattern di memoria rotti dopo una patch del gioco
`wizwalker` (in `libs/wizwalker/`) localizza dove agganciarsi nel processo
di gioco cercando sequenze di byte hardcoded (pattern-scan) nel binario
compilato. Dopo una patch KingsIsle recente questi pattern non combaciavano
più in molti punti — **non è un problema specifico del client italiano/EU**:
il branch `master` upstream di Deimos-Wizard101 su GitHub ha gli STESSI
identici pattern (verificato byte-per-byte), e il loro issue tracker
conferma che è un problema ricorrente e atteso dopo ogni patch ("game
offsets shift after patches, and it sometimes breaks the exploits we use" —
Codeberg issue #24, #126). Ultimo commit reale su Deimos-Wizard101: 8 giugno
2026 (release v3.13.1) — nessun fix più recente esiste a monte.

## Bug ambientali risolti (non c'entrano col gioco, bloccavano solo i test locali)
1. Cartella progetto rinominata `Deimos-Wizard101-main` → `Wizard101`, ma
   `.venv/Lib/site-packages/_editable_impl_wizwalker.pth` e
   `_editable_impl_wizsprinter.pth` puntavano ancora al vecchio path →
   `ModuleNotFoundError` quando si lancia da sorgente. **Fix**: riscritti i
   due file `.pth` col path corretto.
2. `Deimos.exe` compilato precedeva le ultime modifiche a `Deimos.py`
   (che avevano già disattivato l'auto-updater rotto). L'exe vecchio ha
   tentato l'update, ricevuto la risposta letterale `"Not found."` da un URL
   morto, l'ha scritta senza validarla in `DeimosUpdater.exe`, e provato a
   eseguirla → errore "applicazione a 16 bit" di Windows. **Fix**: rimosso
   il file corrotto; usare sempre `.venv/Scripts/python.exe Deimos.py` (o
   ricompilare) invece dell'exe stale per testare modifiche al sorgente.

## Fix 1 — allocazione scratch space (generale, previene rotture future)
`HookHandler` cercava uno spazio "morto" dentro una grande funzione del
binario del gioco (`AUTOBOT_PATTERN`) per usarlo come area scratch per i
trampolini degli hook. Quel pattern non combaciava più per niente (zero
risultati anche con tolleranza fuzzy fino a 12 byte diversi su 34
letterali — la funzione è stata ricompilata/ristrutturata, non solo
spostata).

**Fix**: invece di cercare spazio dentro il binario del gioco, allochiamo
la nostra memoria (`VirtualAllocEx`) vicino al modulo (entro ±~1.75GB per
restare nel range dei salti relativi a 32 bit usati dagli hook). Non serve
più nessun pattern per questo — funziona indipendentemente da qualunque
patch futura del gioco. Vedi `_find_free_region_near()` e
`_get_autobot_address()` in `libs/wizwalker/wizwalker/memory/handler.py`.

## Fix 2 — bytecode "originale" hardcoded (generale, previene rotture future)
Ogni hook, dopo aver installato un jump, deve "ripetere" (replay)
l'istruzione originale che ha sovrascritto prima di saltare al codice
normale. Il codice originale hardcodava quei byte (scritti quando il
pattern fu scritto la prima volta), invece di usare i byte REALI letti
dalla memoria live. Con una ricompilazione, registri e encoding possono
cambiare pur restando la stessa funzione — replay con byte sbagliati
(es. un registro diverso da quello atteso) può corrompere l'esecuzione o
leggere valori sbagliati silenziosamente.

**Fix**: `MemoryHook.hook()` (in `libs/wizwalker/wizwalker/memory/hooks.py`)
ora legge i byte originali reali *prima* di generare il bytecode di hook,
e ogni `bytecode_generator()` usa `self.jump_original_bytecode` invece di
un letterale hardcoded (`PlayerHook`, `PlayerStatHook`, `QuestHook`,
`ClientHook`, `RootWindowHook`, `RenderContextHook`, `DropsToggleHook`,
`MovementTeleportHook`). Non toccato: `ChatHook`/`ChatSendHook`/
`MouselessCursorMoveHook` (non usati da `activate_all_hooks`, stesso bug
probabile ma fuori scope).

## Fix 3 — `movement_teleport` ricostruito da zero
La ricerca per somiglianza di byte (anche fuzzy, fino a 12 errori su 34
byte letterali) non trovava NULLA per il pattern principale — segno che il
compilatore aveva ristrutturato la funzione, non solo ricompilata con
registri diversi. Invece di cercare somiglianze, osservato il
comportamento reale: un vero debugger Windows (`DebugActiveProcess` +
registri hardware Dr0-Dr7 in `_hw_watchpoint.py`, validato con un self-test
completo su un notepad.exe usa-e-getta prima di toccare il gioco) ha
guardato QUALE istruzione scrive davvero la posizione del personaggio
mentre l'utente camminava in gioco.

Trovata: stessa funzione di sempre (stessi offset `0x1B8`/`0x70`/`0x78`/
`+8`/`+0x58`/`+0x60`/`+0x88` — la logica non è cambiata), ma il prologo è
diverso: il compilatore ha eliminato la scrittura "sentinella" che rendeva
unico il vecchio pattern, cambiato la dimensione dello stack frame (0x20
invece di 0x30), e riordinato le istruzioni. Pattern, `noops` (1→5) e
`instruction_length` (6→10) aggiornati in `MovementTeleportHook`
(`hooks.py`) di conseguenza.

Reso anche opzionale (non più bloccante) il bypass-collisioni nel
`prehook()` di questo hook (due pattern separati, ancora rotti, per due
`je` di un sistema di collision/event detection) — se non li trova, salta
il bypass invece di far fallire tutto il teleport.

**Confermato dal vivo**: `client.teleport()` testato con spostamento
esatto, nessun crash. Confermato anche in produzione tramite l'auto quest
reale.

## Fix 4 — race condition nel patching live di codice "caldo" (generale)
Durante l'analisi di `root_window` (che crashava il client anche da solo),
un watchpoint di sola-esecuzione ha mostrato che il punto candidato viene
eseguito molto spesso con un registro (`r13`) stabile — segno di codice
legittimo, non un match sbagliato. Causa reale: scrivere sopra
un'istruzione eseguita di frequente, senza sospendere gli altri thread del
processo, crea una finestra di race dove un thread può trovarsi a metà di
quella stessa istruzione proprio nel momento della scrittura — causa nota
di crash nel "hot patching" di codice live.

**Fix**: `MemoryHook.hook()` (sia la versione base che quella dedicata di
`MovementTeleportHook`) ora sospende TUTTI i thread del processo di gioco
per la durata della scrittura dei byte di hook, tramite un nuovo helper
`_suspended_process` in `hooks.py` (enumerazione thread via
Toolhelp32Snapshot, `SuspendThread`/`ResumeThread`). Validato isolatamente
(30 thread sospesi/ripristinati, nessun impatto) e in produzione: il crash
di `root_window` è sparito.

## Fix 5 — `root_window` non esportava mai un valore corretto
Anche dopo il Fix 4 (niente più crash), il valore esportato restava a 0.
Trovati e risolti due bug distinti nel trampolino
(`RootWindowHook.bytecode_generator()` in `hooks.py`):
1. Il registro base era hardcoded come `r15`, ma quello reale (confermato
   via cattura registri con un watchpoint) è `r13`.
2. Il valore veniva sempre esportato da `rax`, ma l'istruzione reale
   scrive in `rcx`.

Risolto usando `self.jump_original_bytecode` (i byte reali, dinamici, del
Fix 2) per l'istruzione di lettura invece di byte hardcoded, ed esportando
esplicitamente da `rcx`.

Scoperta aggiuntiva: il punto in questione non gira ad ogni frame, ma solo
a eventi specifici (cambio zona / bind della UI) — confermato riproducendo
un vero cambio di zona in gioco: il valore si popola rapidamente.

**Confermato dal vivo**: hook installato con `wait_for_ready=True` diventa
pronto, `client.root_window` usato per leggere davvero il testo quest
tramite `get_window_from_path()` (il percorso di codice reale usato da
`questing.py`).

## Fix 6 — `maybe_text()` leggeva sempre stringa vuota (altissimo impatto)
Con tutti gli hook confermati, l'utente ha riportato due problemi d'uso
reale: il bot si blocca vicino ai dungeon, e non skippa i dialoghi NPC.
Investigando: `quest_position` (la POSIZIONE della quest) funzionava
perfettamente — valore reale, stabile. Ma `get_quest_name()` e la lettura
diretta del testo restituivano sempre `''`, nonostante una quest attiva
con testo visibile a schermo.

Causa: `Window.maybe_text()` (in
`libs/wizwalker/wizwalker/memory/memory_objects/window.py`) legge il testo
di una finestra usando un **offset fisso hardcoded** nella struttura
dell'oggetto finestra (736 di default, 712 per i tipi `ControlText`/
`ControlList`). Con la struttura cambiata da questa patch, quell'offset
punta a zone di memoria sbagliate → `string_len` letto come 0 → sempre
stringa vuota, silenziosamente, nessun errore.

**Fix**: scandagliata la memoria reale della finestra `txtGoalName` (col
testo quest visibile a schermo) cercando una coppia {puntatore, lunghezza}
che decodificasse a testo leggibile UTF-16LE — trovata a offset **584**
invece di 712 (uno spostamento pulito di 128 byte). Cambiato l'offset per
`ControlText`/`ControlList` da 712 a 584.

**Impatto**: `maybe_text()` è usato OVUNQUE per leggere testo dalle
finestre di gioco (quest, popup "premi X per...", dialogo NPC, nomi
oggetti da raccogliere). L'offset di default (736, per tipi diversi da
ControlText/ControlList) NON è stato verificato direttamente — solo
`ControlText` è stato confermato.

**Confermato dal vivo**: testo quest reale letto correttamente e stabile
per 12 letture consecutive.

## Fix 7 — dialogo NPC non avanzava
Non era un bug: `auto_quest_solo` (in `src/questing.py`), quando deve
parlare con un NPC, aspetta passivamente che il dialogo finisca — è
**l'auto dialogo (F4)**, un toggle SEPARATO da auto quest (F3), a dover
effettivamente far avanzare il dialogo (premendo spazio). L'utente aveva
attivato solo F3. **Confermato dal vivo con F3+F4 insieme**: la quest è
progredita attraverso tre NPC consecutivi in sequenza reale
("Parla con Signora Buonanima" → "Parla con Soldato Moro" → "Parla con
Melinda Capofatato").

## Fix 8 — loop entra/esci dal dungeon in `auto_quest_solo`
Avvicinandosi a un dungeon/casa, il bot premeva X per entrare ma poi si
ri-teletrasportava davanti alla porta in loop, senza mai restare dentro.

Causa: `auto_quest_solo` calcola una variabile `distance` come
`calc_Distance(quest_xyz, XYZ(0,0,0))` — distanza dall'ORIGINE del mondo,
non dal giocatore (probabile check per "la posizione quest è nulla/non
valida", diversamente da `handle_normal_quests`, la versione multi-client,
che usa correttamente `calc_Distance(obiettivo, posizione_reale)`). Il
risultato: ogni iterazione richiamava incondizionatamente
`navmap_tp(quest_xyz)` verso l'obiettivo, anche mentre il personaggio era
già arrivato e nel mezzo di un tentativo di ingresso — interrompendolo
ogni volta e riportandolo esattamente alle coordinate della porta.

**Fix** (`auto_quest_solo` in `src/questing.py`):
1. Il teleport verso l'obiettivo ora avviene solo se il personaggio non è
   già entro 750 unità da esso (stessa soglia usata per il rilevamento
   degli interagibili poco più sotto nello stesso file) — una volta
   abbastanza vicino da poter interagire, il codice smette di
   ri-teletrasportare.
2. Aggiunta un'attesa di 10 secondi subito DOPO aver premuto X per entrare
   in un dungeon (comportamento segnalato come atteso/mancante
   dall'utente — il gioco sembra richiedere che il personaggio resti fermo
   perché la transizione si registri correttamente).

**Confermato dal vivo**: il personaggio è entrato davvero nel dungeon
(zona diventata `WizardCity/WC_Streets/Interiors/WC_OldeTwon_H1` — nota
"Interiors"), e la quest è progredita attraverso più obiettivi interni
consecutivi ("Recupera Cimelio di Carlos" → "Raccogli Rami. Qui: Caverna
Stregata") senza più uscire in loop.

## Fix 9 — la GUI di Deimos non rispondeva MAI al click "Hook"
Bug completamente separato da tutto il lavoro sugli hook di memoria: il
loop che processa TUTTI i comandi della GUI (`handle_gui()` in
`Deimos.py`) moriva silenziosamente alla primissima iterazione per un
`AttributeError` su `wizlaunch.list_accounts()` (il modulo Rust compilato
`wizlaunch` risulta vuoto — `dir(wizlaunch)` non esporta nulla — probabile
build fallita, stesso problema di toolchain Rust/MSVC incontrato a inizio
sessione — vedi sotto). Dato che nessuno leggeva mai il risultato di quel
task asyncio, moriva senza traceback visibile — bloccando per sempre OGNI
comando successivo, incluso Hook.

**Fix**: isolato con try/except (`Deimos.py`, case `LoadAccounts`) +
aggiunto un log esplicito permanente se `gui_task` muore di nuovo in
futuro (`add_done_callback`, prima non c'era, e la logica di supervisione
esistente più giù in `main()` non lo intercettava in modo affidabile).
Funzionalità multi-account ("account vault") resta disabilitata finché
`wizlaunch` non viene ricompilato correttamente — non serve per l'auto
quest su singolo account.

**Confermato dal vivo, dalla GUI reale**: click "Hook" → "Manually hooked
client 'p1'" → F3+F4 → auto quest e dialoghi funzionanti.

## Nota operativa: pattern che smettono di funzionare durante una sessione
Più volte durante questa sessione, dopo test intensivi ripetuti (molti
hook/unhook, hardware breakpoint, sospensioni di thread), i pattern hanno
iniziato a fallire su un client altrimenti sano, con l'errore "You most
likely need to restart the client". Causa confermata almeno una volta:
uno script di test terminato per timeout prima di poter disinstallare
correttamente il proprio hook, lasciando un `jmp` orfano che corrompe i
byte originali in quel punto (e quindi anche il pattern-scan di altri
hook, se il danno si estende). **Soluzione**: riavviare Wizard101 (non
basta riavviare solo Deimos) per ripartire da un processo di gioco pulito.
Non è un problema del codice — è "sporcizia" accumulata da sessioni di
test aggressive, non capita nell'uso normale di Deimos.

## Cose NON completamente verificate / possibili follow-up
- `quest` hook: installa senza errori e la posizione (`quest_position`) è
  confermata corretta; il testo (`maybe_text`) ora corretto per
  `ControlText`. Non toccati: offset di default (736) per altri tipi di
  finestra, e `ControlList` specificamente.
- `ChatHook`/`ChatSendHook`/`MouselessCursorMoveHook`: probabilmente hanno
  lo stesso bug di bytecode hardcoded del Fix 2, mai verificato (non usati
  da `activate_all_hooks`).
- I due pattern del bypass-collisioni in `MovementTeleportHook.prehook()`
  restano rotti (resi non bloccanti, non risolti) — rilevante solo per
  casi limite (es. entrare in un dungeon mentre qualcosa blocca il
  passaggio fisicamente).
- `wizlaunch` (funzionalità multi-account) resta non ricompilato — serve
  sistemare il toolchain Rust/MSVC (link.exe non trovato/non funzionante)
  per riabilitarlo. Non necessario per l'uso singolo-account.

## Tecnica usata per `movement_teleport` e `root_window`: hardware watchpoint
`_hw_watchpoint.py` implementa un vero debugger Windows
(`DebugActiveProcess` + registri di debug hardware Dr0-Dr7,
`watch_address()` generalizzata con `condition`/`length`/
`capture_registers` per scritture, esecuzioni, o entrambe) per osservare
QUALE istruzione tocca davvero un indirizzo di memoria — non cerca
somiglianze di byte, guarda il comportamento reale. Validato con un
self-test completo (iniezione su un thread esistente di un notepad.exe
usa-e-getta) prima di ogni uso sul gioco vero.

**Nota sul rischio**: agganciarsi come debugger Windows reale è una
categoria di rischio diversa (più riconoscibile dagli anti-cheat) del
semplice `ReadProcessMemory`/`WriteProcessMemory` che Deimos usa di serie.
L'utente ha dato il consenso esplicito e informato su questo punto, e ha
confermato di usare un account di prova (non quello principale) per questi
test. Il watchpoint stesso non scrive mai byte di codice nel gioco — è
pura osservazione.

Durante un test di cambio-zona con watchpoint attaccato, il gioco è
crashato una volta con un messaggio visibile (diverso dai crash silenziosi
precedenti, mai chiarito con certezza cosa dicesse) — nessuna conseguenza
sull'account riscontrata, il test è ripreso normalmente dopo.

## File di diagnostica riutilizzabili lasciati nel repo
- `_probe_hook.py` — test minimo di connessione/hook (bypassa la GUI Deimos)
- `_probe_all_hooks.py` — testa tutti gli 8 hook in sequenza con cleanup sicuro
- `_probe_readonly_check.py` — disassembla (sola lettura) l'intorno di ogni
  match di pattern, utile per verificare un fix prima di installarlo dal vivo
- `_probe_root_window_only.py`, `_probe_root_window_poll.py`,
  `_probe_client_hook_only.py`, `_probe_render_context_only.py`,
  `_probe_drops_toggle_only.py`, `_probe_verify_values.py`,
  `_probe_movement_teleport_only.py` — test isolati per singolo hook
- `_hw_watchpoint.py` — libreria hardware-watchpoint validata (self-test in
  `if __name__ == "__main__"`)
- `_probe_watch_position.py`, `_probe_watch_rootwindow_candidate.py`,
  `_probe_trigger_ui_and_watch.py`, `_probe_deref_candidate.py` — esempi di
  uso del watchpoint per trovare/verificare pattern rotti
- `_probe_test_suspend.py` — test isolato del meccanismo di sospensione thread
- `_probe_verify_new_pattern.py`, `_probe_dump_new_prologue.py`,
  `_probe_inspect_teleport_hit.py`, `_probe_find_text_offset.py` — usati per
  costruire/verificare pattern e offset nuovi, riusabili come template

## Se si vuole contribuire a monte
Dato che questo NON è un problema specifico del client italiano, un report
tecnico ai maintainer di Deimos (Discord: https://discord.gg/59UrPJwYDm, o
issue su Codeberg/GitHub) con questi contenuti sarebbe utile alla comunità
intera: revisione client `r799379.Wizard_1_590`, tutti i fix sopra (già
pronti come patch), e il dettaglio che la firma di `movement_teleport` era
sparita del tutto (utile per chi ha un binario "prima" per il diff).

## Auto combat — indagine iniziata, NON risolta
Sintomo riportato dall'utente: F9 (auto combat) rileva correttamente il
combattimento ma non gioca mai nessuna carta — il personaggio resta fermo
durante il turno.

Percorso di codice: `Deimos.py` (`combat_loop`) → `SprintyCombat` (in
`libs/wizsprinter/wizwalker/extensions/wizsprinter/sprinty_combat.py`,
caricato nel namespace `wizwalker.extensions.wizsprinter` a runtime) →
`CombatHandler.handle_combat()` (in `libs/wizwalker/wizwalker/combat/handler.py`)
→ `wait_for_planning_phase()` → `handle_round()` → lettura carte.

**Verificato funzionante (con test dal vivo, live durante un combattimento
reale):**
- `client.duel.duel_phase()` — transita correttamente
  `execution → pre_planning → planning`, nessun errore.
- `client.root_window.get_windows_with_type("SpellCheckBox")` — trova
  correttamente le 8 finestre carta (`Card1`..`Card7`, `PetCard`), tutte
  tipizzate giuste. `maybe_read_type_name()` (ispezione vtable via RTTI,
  non offset fisso) funziona.

**Confermato rotto:** `Window.maybe_graphical_spell()` (in
`libs/wizwalker/wizwalker/memory/memory_objects/window.py`, riga ~129)
legge l'indirizzo del "graphical spell" (i dati dell'incantesimo di quella
carta) da un offset fisso hardcoded (**1104**). Testato dal vivo su
`Card1` durante un combattimento reale: quell'offset restituisce un
indirizzo che punta DENTRO al modulo `WizardGraphicalClient.exe` stesso
(codice/vtable), non a un vero oggetto dati in heap — chiaramente
sbagliato, stessa famiglia di bug di `maybe_text()` (Fix 6) ma su una
struttura diversa. Questo probabilmente causa un timeout silenzioso in
`CombatCard.wait_for_graphical_spell()` (2 secondi, poi
`ExceptionalTimeout`) o, peggio, la lettura di dati completamente a caso
per ogni carta — in entrambi i casi la logica di scelta carte non ha
nulla di valido su cui decidere, quindi non gioca nulla.

**Candidati trovati, nessuno confermato**: scandagliando gli offset
1000-1200 sulla finestra `Card1` per un puntatore "verosimile" (valore
grande tipo-heap, il cui primo qword punta a sua volta dentro al modulo —
il pattern di una vtable reale), trovati 7 candidati (offset 1000, 1024,
1032, 1040, 1048, 1112, 1120), raggruppati in almeno 2 famiglie di vtable
diverse (`0x...E96E58` e `0x...FC2670`). Nessuno verificato ulteriormente:
servirebbe testare l'intera catena (graphical_spell → `spell_template()` →
`name()`, ognuno dei quali potrebbe avere il PROPRIO offset sbagliato) per
ciascun candidato, cercando quale produce un vero nome di incantesimo
riconoscibile — lavoro delle stesse dimensioni di quello fatto oggi su
`movement_teleport`/`root_window`, non ancora iniziato.

**Per riprendere**: `_probe_cards.py` è pronto e funzionante (trova le
finestre carta, testa l'offset 1104, scandaglia candidati vicini) — va
esteso per testare `spell_template()` e `name()` su ciascun candidato
durante un vero combattimento, cercando quale produce un nome di
incantesimo reale (es. chiedere all'utente quale carta ha in mano nello
slot 1 durante il test, come fatto per il testo quest nel Fix 6). Nota:
`CombatCard.name()`/`spell_template()`/`type_name()` hanno probabilmente
i LORO propri offset hardcoded altrettanto sospetti, da verificare a
catena una volta trovato il `graphical_spell` giusto.

## Fix 10 — auto combat: `maybe_graphical_spell()` offset sbagliato (RISOLTO)
Ripresa l'indagine sopra: esteso `_probe_cards.py` per scandagliare un
range più ampio (880-1250) e, per ogni candidato "verosimile" (puntatore
tipo-heap il cui primo qword sembra una vtable), seguire davvero l'intera
catena `spell_template()` (offset 120 dentro il GraphicalSpell) →
`name()` (offset 96 dentro il template) per vedere se emerge un nome di
incantesimo reale.

**Trovato**: offset **960** (non uno dei 7 candidati ipotizzati nel giro
precedente, e non l'offset 976 previsto per analogia col Fix 6 — lo
spostamento reale è di 144 byte, non 128). Testato dal vivo durante un
combattimento reale su `Card1`: ha prodotto `name='Epic'`,
`display_code='Colossal_00000001'`, `type_name='Enchantment'` — nomi
reali e leggibili, non spazzatura.

**Fix**: cambiato l'offset in `maybe_graphical_spell()`
(`libs/wizwalker/wizwalker/memory/memory_objects/window.py`) da 1104 a
960.

**Confermato dal vivo** con `_probe_cards_verify.py` (nuovo script,
usa il percorso di codice REALE — `w.maybe_graphical_spell()` +
`gspell.spell_template()` + `tmpl.name()` + `w.maybe_spell_grayed()` —
non offset hardcoded nel probe): su 8 slot carta in un combattimento
vero, nomi reali (`Sandstorm`, `Balanceblade`, `Nested Fury`), slot vuoti
riconosciuti correttamente come `None` (Card6, Card7, PetCard), e
`castable` con valori misti sensati (`True`/`False` a seconda della
carta) — quindi anche `maybe_spell_grayed()` (offset 1208) risulta
ancora corretto, non serviva fix.

**Nota successiva**: la frase sopra su `maybe_spell_grayed()` (offset
1208) "ancora corretto" si è rivelata SBAGLIATA — vedi Fix 12. I valori
misti True/False osservati allora erano casuali, non correlati alle pip
reali; il vero problema è emerso solo testando con pip note con
precisione (Fix 12).

## Fix 11 — auto combat: `maybe_combat_participant()` offset sbagliato (RISOLTO)
Con Fix 10 le carte si leggevano bene, ma F9 continuava a non giocare
nulla: `get_client_member()` (che serve a capire QUALE combattente sei tu,
usato per leggere le tue pip e per `is_stunned()`) falliva sempre con
`ValueError: Couldn't find client's CombatMember`.

Causa: `Window.maybe_combat_participant()` (`window.py`, usato dalle
finestre `CombatantControl`) leggeva da un offset hardcoded **1888**, che
restituiva sempre 0 (nessun puntatore) — stessa famiglia di bug del Fix
10, offset shiftato dalla patch.

**Trovato**: offset **1680** (spostamento di 208 byte, diverso sia dal
Fix 6 che dal Fix 10 — ogni campo di questa classe è shiftato di una
quantità diversa, niente shift "pulito" uniforme). Verificato scandagliando
`CombatantControl` per un puntatore il cui `owner_id_full()` (offset 112
dentro l'oggetto `CombatParticipant`, NON toccato da questo fix — quello
è corretto) combaciasse esattamente con `client.client_object.global_id_full()`
del proprio personaggio.

**Fix**: cambiato l'offset in `maybe_combat_participant()` da 1888 a 1680.

**Confermato dal vivo**: `owner_id_full()` del combattente trovato
combacia esattamente con l'ID del client reale, su tutti e 3 i combattenti
di un vero duello.

## Fix 12 — auto combat: calcolo pip disponibili completamente sbagliato (RISOLTO, IL FIX DEFINITIVO)
Con Fix 10+11 il motore leggeva tutto correttamente, ma l'utente
continuava a riportare "passa sempre" anche con carte da danno
chiaramente disponibili e cliccabili a schermo (confermato con
screenshot). Causa radice, in due parti:

1. `CombatCard.is_castable()` (in `libs/wizwalker/wizwalker/combat/card.py`)
   usava `Window.maybe_spell_grayed()` (offset 1208) per decidere se una
   carta è giocabile. Diffing A/B in memoria dal vivo (stesso mazzo,
   stato "tutto giocabile" vs stato "solo una carta da 6 pip non
   giocabile con 4 pip") non ha trovato NESSUN offset in tutta la
   finestra `SpellCheckBox` (scandagliato 900-1300) che tracciasse
   davvero l'affordability — l'offset 1208 restituiva `True` (grigio)
   per OGNI carta, sempre, comprese quelle a costo 0. **Non è
   recuperabile con un semplice offset**: probabilmente questo "grayed"
   ora viene calcolato solo lato rendering UI (client-side, a video),
   non più mantenuto come flag persistente in memoria leggibile.

   **Fix**: `is_castable()` riscritto per calcolare l'affordability
   direttamente in Python — legge il costo pip reale della carta
   (`GraphicalSpell.pip_cost().spell_rank()`, offset 80 dentro
   `SpellRank`, mai toccato da questa patch e confermato corretto — es.
   Sandstorm=4, Nested Fury=6) e lo confronta con le pip disponibili del
   giocatore.

2. Il primo tentativo di questo calcolo sommava
   `normal_pips() + power_pips()` (bianche + oro) — MA un wizard Armonia
   (e in generale chiunque generi pip colorate di scuola, es. da
   Archmastery) ha ANCHE `balance_pips`/`fire_pips`/`ice_pips`/ecc, che
   il calcolo ignorava del tutto. Con "1 pip oro + 2 Armonia" il calcolo
   vedeva "1", sottostimando di netto.

   Anche corretto QUESTO, il calcolo era ancora sbagliato: **le pip oro
   (power) E quelle colorate di scuola valgono 2 ciascuna** per il costo
   di lancio, non 1 — solo le pip bianche/generiche valgono 1
   (meccanica di gioco confermata direttamente dall'utente: "1 bilancia
   1 oro" = 4 pip effettive, non 2). Il calcolo iniziale sommava tutte
   le pip a peso 1, sottostimando ancora.

   **Fix finale**: `available_pips = generic_pips() + (power_pips() +
   balance_pips() + death_pips() + fire_pips() + ice_pips() +
   life_pips() + myth_pips() + storm_pips()) * 2`. Le pip shadow restano
   una risorsa separata (`shadow_pips()`, per `spell.shadow_pips()` sul
   costo).

**Confermato dal vivo**: prima del fix, con pip reali sufficienti per
Sandstorm (4 pip: es. 1 oro + 2 Armonia = 4 pip effettive), il codice
leggeva "1" o "3" e la marcava sempre non giocabile. Dopo il fix, il
calcolo pesato produce il numero corretto.

**Chiarimento non-bug**: durante l'indagine è emerso che
`any<enchant> @ spell(any<damage>)` (sintassi playstyle) applica
DAVVERO l'incantamento alla carta danno (es. Epic → Sandstorm) ma NON
lancia automaticamente la carta appena incantata nello stesso turno — è
un'azione a sé, il lancio vero e proprio avviene (correttamente) al
turno successivo tramite la normale priorità `any<damage>`. Osservato
dall'utente come "si blocca dopo aver incantato" ma è comportamento
corretto e voluto (lo stesso two-step manuale che farebbe un giocatore
umano), non un bug — per questo la playstyle consigliata finale evita
gli incantamenti (mantiene il turno semplice: danno diretto appena
possibile).

**Playstyle consigliata finale** (salvata anche in
`C:\Users\manue\Desktop\combat_config.txt`, da reimportare nella tab
Combat di Deimos ogni volta che Deimos viene riavviato — non persiste):
```
?(self.health < 30%) any<heal> @ self | any<damage&aoe> @ aoe | any<damage> @ enemies | any<damage> @ boss | any<damage> @ enemy | any<trap> @ enemy | any<trap> @ boss | any<blade> @ self | any<pierce> @ self | any<ward> @ self | pass
```

**Operativo**: come per gli altri fix di oggi, ogni volta che si ferma
Deimos con un kill non pulito (non dalla X della finestra) il processo
di gioco resta con un hook orfano e serve riavviare Wizard101 — successo
più volte anche durante l'indagine su questo fix specifico.

## Sintassi playstyle: incantare+lanciare nello STESSO turno (chiarimento, non un fix di codice)
Due sintassi diverse esistono per gli incantamenti nel parser
(`combat_backends/combat_config_parser.py` + `CONDITIONS.md`), con
comportamento MOLTO diverso:

- `any<enchant> @ spell(any<damage>)` — lancia la carta enchant (es. Epic)
  bersagliando un'ALTRA carta in mano per potenziarla. Azione a sé, consuma
  un turno intero. Il lancio vero e proprio dell'incantesimo potenziato
  avviene (correttamente) SOLO al turno successivo.
- `any<damage>[any<enchant>] @ target` — sintassi a parentesi quadre,
  documentata in `CONDITIONS.md` (sezione "Enchanted spell with
  condition"). Sceglie una carta danno, la incanta (se ha un incantamento
  disponibile — l'incantamento nella parentesi è opzionale di default) e
  lancia SUBITO il colpo potenziato, tutto nello stesso turno.

**Confermato dal vivo**: con
`any<damage&aoe>[any<enchant>] @ aoe | any<damage>[any<enchant>] @ boss | ...`
il bot ha scelto "Power Nova" (area) nello stesso turno seguito da due
drop (combattimento vinto) — la sintassi a parentesi funziona
correttamente end-to-end.

Playstyle finale in uso (salvata in `C:\Users\manue\Desktop\combat_config.txt`):
```
?(self.health < 30%) any<heal> @ self
?(avg(enemies).health < 25%) any<damage> @ enemy
any<damage&aoe>[any<enchant>] @ aoe | any<damage&aoe> @ aoe | any<damage>[any<enchant>] @ boss | any<damage> @ boss | any<damage>[any<enchant>] @ enemy | any<damage> @ enemies | any<damage> @ enemy | any<trap> @ enemy | any<trap> @ boss | any<blade> @ self | any<pierce> @ self | any<ward> @ self | pass
```

## Mazzo Armonia consigliato (livello 124, letto dagli screenshot reali del giocatore)
Carte da danno confermate nel libro incantesimi (nome inglese usato dal
motore tra parentesi, letto dal vivo con `_probe_enchantable.py`):
- Scarabeo/Scarab (1 pip, 65-105)
- Scorpione/Scorpion (2 pip, 160-200)
- **Custode delle Leggende/Loremaster** (2 pip, 315-395 — miglior
  rapporto danno/pip)
- Sciame di Locuste/Locust Swarm (3 pip, 245-305)
- Tempesta di Sabbia/Sandstorm (4 pip, area 255-295)
- Colpo Spettrale/Spectral Blast (4 pip, danno variabile 365-550)
- Verme delle Sabbie/Sand Wurm (4 pip + 1 shadow, multi-bersaglio)
- Matriosca di Orsi/Nested Fury (6 pip, area fino a 620)
- Idra/Hydra (6 pip, tri-scuola)
- Potere Stellare/Power Nova (7 pip, area 665)
- Ra (8 pip, area 420-500 + indebolisce)
- Giudizio/Judgement (X pip, 100 danno per pip su singolo bersaglio)
- Denti a Spatola (10 pip, 805)

Mazzo da 64 proposto (danno + riempitivi 0-pip, niente carte tesoro
Morte): 8x Sandstorm, 8x Loremaster, 6x Locust Swarm, 6x Scorpion, 5x
Nested Fury, 3x Ra, 3x Power Nova, 3x Judgement, 5x Balanceblade, 4x
Precisione, 4x Epic + qualche altro incantamento 0-pip (Colossal/
Gigante/Mostruoso/Forte).

## Fix 14 — auto quest: due crash separati che uccidevano tutto il questing_loop (RISOLTO)
Scoperti controllando a fondo i log dopo una sessione di test lunga.
Entrambi hanno lo stesso pattern: un'eccezione realistica/attesa (non un
bug di offset) non era catturata, quindi risaliva fino a
`try_task_coro()` che per eccezioni generiche NON riprova — la rilancia
e uccide `questing_loop` per sempre, silenziosamente, finché l'utente
non nota e riattiva manualmente auto quest.

1. **`get_zone_chunks()` in `src/questing.py`** (`auto_collect_rewrite`,
   usata per le quest "trova X nella zona"): va in `ValueError: File
   zone.nav not found` in zone che non hanno un file di navigazione
   (es. istanze abitazione private). **Fix**: try/except attorno alla
   chiamata, salta la raccolta per quella zona invece di far crashare
   tutto.

2. **`buy_potions()` in `src/utils.py`** (dentro `refill_potions` →
   `auto_potions`, quando il personaggio richiama un amico per comprare
   pozioni): può sollevare `FriendBusyOrInstanceClosed` se l'amico è
   occupato o l'istanza non è più accessibile — il retry-loop esistente
   catturava già `LoadingScreenNotFound` ma non questa. **Fix**: aggiunta
   cattura esplicita che abbandona il richiamo per questo giro (le pozioni
   vengono ritentate al prossimo bisogno) invece di propagare.

Entrambi i fix seguono lo stesso principio: un fallimento "normale" del
gioco (zona senza dati, amico non disponibile) non deve mai spegnere
l'intero auto quest — deve solo far saltare quel singolo tentativo.

Scansionati tutti gli altri punti dove il codice fa la stessa attesa di
cambio zona (`safe_wait_for_zone_change`) in `questing.py` e
`auto_pet.py`: sono TUTTI già protetti correttamente con try/except su
`FriendBusyOrInstanceClosed`/`LoadingScreenNotFound` — solo il punto in
`buy_potions()` (Fix 14.2) era stato dimenticato. Nessun altro bug dello
stesso tipo trovato.

## Fix 15 — `buy_potions()` spegneva TUTTO Deimos su qualsiasi errore (RISOLTO)
Trovato scansionando `utils.py`: un `except: ... raise KeyboardInterrupt`
generico avvolgeva l'intera sequenza UI di acquisto pozioni. Un commento
altrove nel codice (`Deimos.py:363`, "raises KeyboardInterrupt, forcing
the tool to exit") conferma che è un interruttore volontario per fermare
tutto il programma — ma essendo `except:` generico (non un tipo
specifico), si attivava per QUALSIASI intoppo durante l'acquisto, anche
transitorio (glitch di lettura memoria, l'utente che disattiva l'auto
quest nel momento sbagliato scatenando un `CancelledError`, ecc.).
Inoltre `KeyboardInterrupt` eredita da `BaseException`, non
`Exception` — quindi **non** viene intercettato da
`try_task_coro`'s `except Exception`, bypassando completamente il
sistema di retry/logging usato ovunque nel resto del codice, e
propagandosi fino a spegnere l'intero processo Deimos, non solo il
questing_loop.

**Fix**: rimossa l'escalation a `KeyboardInterrupt`. Ora `CancelledError`
viene ripropagato pulito (comportamento standard), e ogni altra
eccezione viene loggata chiaramente e ripropagata come tale — così
`try_task_coro` la gestisce esattamente come gestisce già ogni altra
funzione del codice (retry per errori di memoria noti, altrimenti ferma
solo quel task specifico, non l'intera applicazione).
