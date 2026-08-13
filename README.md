[![License: GPL v3](https://img.shields.io/badge/License-GPLv3-blue.svg)](LICENSE)
[![Latest release](https://img.shields.io/github/v/release/ManuelCode1/Deimos-Wizard101-EU)](https://github.com/ManuelCode1/Deimos-Wizard101-EU/releases/latest)

🇮🇹 [Italiano](#italiano) | 🇬🇧 [English](#english)

## Fork notice / Nota sul fork

This is a modified fork of [Deimos-Wizard101](https://github.com/Deimos-Wizard101/Deimos-Wizard101)
by Slackaduts and contributors, licensed under GPLv3. Original project:
[Discord](https://discord.gg/59UrPJwYDm) | [Wiki](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki)

As required by the GPLv3 license this is distributed under: this is a
modified version of the original program, and remains licensed under
GPLv3 — see `LICENSE`.

### ⚠️ Disclaimer / Avviso

**IT**: Questo è uno strumento di automazione/exploit per Wizard101. Usarlo
viola i Termini di Servizio di KingsIsle e può portare a sanzioni
sull'account (fino al ban), a discrezione di KingsIsle. Non è affiliato
né approvato da KingsIsle Entertainment. Usalo consapevolmente e a tuo
rischio — consigliato solo su account secondari/di prova.

**EN**: This is an automation/exploit tool for Wizard101. Using it
violates KingsIsle's Terms of Service and can result in account
sanctions (up to a ban), at KingsIsle's discretion. Not affiliated with
or endorsed by KingsIsle Entertainment. Use knowingly and at your own
risk — recommended only on secondary/test accounts.

---

# Italiano

**Cosa cambia in questo fork** (modificato il 12-13/08/2026): dopo una patch
del client di KingsIsle che ha rotto diversi offset/pattern di memoria
hardcoded (non specifico di una singola localizzazione — verificato che
anche l'upstream ha gli stessi pattern rotti), questo fork li ha
ri-derivati e corretti: allocazione dei trampolini per gli hook, gli hook
di movimento/teletrasporto e di root_window, la lettura del testo di
quest/dialoghi, e una riscrittura completa della lettura carte e del
calcolo pip per l'auto combat (che upstream era completamente non
funzionante contro questa revisione del client — rilevava il
combattimento ma non giocava mai nessuna carta). Corretti anche due bug
che potevano bloccare silenziosamente l'intero auto quest o l'intera
applicazione per errori normali/recuperabili. Resoconto tecnico completo
con gli offset esatti in `SESSION_NOTES_2026-08-12.md`.

## Guida rapida (metodo testato e funzionante)

### Setup da zero (prima installazione)

Questo progetto usa [`uv`](https://docs.astral.sh/uv/) per gestire le
dipendenze (incluse le 3 librerie locali in `libs/`: `wizwalker`,
`wizsprinter`, `wizlaunch`).

1. Installa `uv` se non ce l'hai già (istruzioni sul
   [sito ufficiale](https://docs.astral.sh/uv/getting-started/installation/)) —
   è l'unico passaggio manuale richiesto.
2. Clona questa repo.
3. Fai doppio click su **`start.bat`**: se `.venv` non esiste ancora, lo
   crea da solo (esegue `uv sync` automaticamente) e poi avvia Deimos.
   Al primo avvio la creazione dell'ambiente richiede qualche minuto —
   è normale.

Nota: `wizlaunch` (funzionalità multi-account "vault") è scritto in
Rust e richiede una toolchain Rust/MSVC funzionante per compilare
correttamente — se non ce l'hai, quella specifica funzionalità resta
disabilitata ma tutto il resto (auto quest, auto combat, ecc.) funziona
comunque normalmente su singolo account.

### Come avviare

**Non usare `Deimos.exe`** — è una build compilata non aggiornata e può
dare errori. Il metodo corretto e testato è avviare direttamente dai
sorgenti Python:

1. Assicurati di aver fatto il login su Wizard101 con il personaggio che
   vuoi usare (il client di gioco deve essere già aperto).
2. Fai doppio click su **`start.bat`** — apre Deimos direttamente dai
   sorgenti (`.venv\Scripts\python.exe Deimos.py`), senza bisogno dell'exe
   compilato.

Se `start.bat` non c'è o vuoi lanciarlo manualmente da terminale:
```
.venv\Scripts\python.exe Deimos.py
```

### Come agganciare il client (Hook)

1. Nella GUI di Deimos, vai nella tab **Launcher**.
2. Clicca **Hook** sul client che vuoi controllare. Dovresti vedere un
   messaggio tipo "Manually hooked client 'p1'".
3. Se l'aggancio fallisce con un errore tipo *"Pattern ... failed. You
   most likely need to restart the client"*, il problema NON è del
   codice: è quasi sempre un hook rimasto "sporco" da una sessione
   precedente chiusa in modo non pulito. **Soluzione**: chiudi
   completamente Wizard101 (non solo Deimos) e riapri il gioco, poi
   riprova ad agganciare.

### Hotkey principali

- `F3` — Auto quest (attiva/disattiva)
- `F4` — Auto dialogo (**serve insieme a F3** per far avanzare i dialoghi
  con gli NPC — F3 da solo aspetta passivamente che il dialogo finisca)
- `F9`/tasto configurato — Auto combat (attiva/disattiva)
- `F2` — Auto sigillo
- `X` — Premi X su tutti i client
- `F1` — Freecam

L'elenco completo degli hotkey è in `Deimos-config.ini`. Qualunque
modifica al config richiede un riavvio del tool.

### Configurare l'auto combat (Playstyle)

L'auto combat usa una configurazione testuale personalizzabile, non
funziona "a caso" di default:

1. Vai nella tab **Combat** della GUI.
2. Clicca l'icona **import** e seleziona un file di configurazione
   (formato testo — vedi `examples/combat_config_balance_example.txt`
   per una config completa, testata dal vivo, per un mazzo Armonia).
3. Clicca l'icona **refresh/applica** per attivarla.
4. **Importante**: la config NON persiste tra un riavvio e l'altro di
   Deimos — va reimportata ogni volta che riavvii il tool.

Sintassi rapida: `any<damage> @ enemy | any<blade> @ self | pass` — prova
le opzioni da sinistra a destra, la prima che riesce a giocare vince il
turno. Si possono aggiungere condizioni (`?(self.health < 30%) ...`),
bersagli (`@ boss`, `@ aoe`, `@ enemy`), e incantamenti nello stesso
turno (`carta[any<enchant>] @ bersaglio`). Documentazione completa in
`libs/wizsprinter/wizwalker/extensions/wizsprinter/combat_backends/CONDITIONS.md`.

### Se qualcosa smette di funzionare durante una sessione

- **Un hook fallisce o il client si comporta stranamente**: riavvia
  Wizard101 (il gioco, non solo Deimos) — quasi sempre risolve.
- **L'auto quest si ferma da solo senza motivo apparente**: controlla i
  log della finestra di Deimos, potrebbe essere un errore non gestito in
  una zona particolare (es. istanze abitazione) — segnalalo se succede,
  molti casi noti sono già stati corretti in questo fork.
- **Chiudere Deimos**: usa sempre la X della finestra, non terminare il
  processo a forza (task manager, kill del terminale) — una chiusura non
  pulita può lasciare un hook "orfano" nel gioco che poi impedisce il
  prossimo aggancio (vedi sopra).

### Importante
- Questo è uno strumento gratuito, resterà tale.
- L'auto quest e l'auto sigillo sono codice generalizzato per natura:
  non è possibile coprire ogni singolo caso/quest particolare.
- Ci sono funzionalità più avanzate nella GUI (bot creator, flythrough
  creator) documentate nel [wiki originale](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki).

### Altri documenti utili
- `tools/diagnostics/diagnose.py` — controllo rapido di tutti gli hook
  principali, utile soprattutto dopo una nuova patch KingsIsle.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — come contribuire e la
  metodologia usata per correggere pattern/offset rotti.
- [`ROADMAP.md`](ROADMAP.md) — problemi noti ancora aperti.
- [`SESSION_NOTES_2026-08-12.md`](SESSION_NOTES_2026-08-12.md) —
  resoconto tecnico completo di ogni fix.

---

# English

**What's different in this fork** (modified 2026-08-12/13): after a
KingsIsle client patch broke several hardcoded memory offsets/patterns
(not specific to any one game locale — verified upstream has the same
broken patterns), this fork re-derives and fixes them: hook trampoline
allocation, the movement-teleport and root_window hooks, quest/dialogue
text reading, and a full rewrite of auto-combat card reading and
pip-affordability calculation (auto combat was completely non-functional
upstream against this client revision — it detected fights but never
played a single card). Also fixes two silent crash bugs that could kill
the entire auto-quest loop or the whole application on ordinary,
recoverable errors. Full technical writeup with exact offsets in
`SESSION_NOTES_2026-08-12.md`.

## Quick start (tested, working method)

### Fresh setup (first install)

This project uses [`uv`](https://docs.astral.sh/uv/) to manage
dependencies (including the 3 local libraries under `libs/`:
`wizwalker`, `wizsprinter`, `wizlaunch`).

1. Install `uv` if you don't have it (see the
   [official docs](https://docs.astral.sh/uv/getting-started/installation/)) —
   this is the only manual step required.
2. Clone this repo.
3. Double-click **`start.bat`**: if `.venv` doesn't exist yet, it sets
   itself up automatically (runs `uv sync` for you) and then launches
   Deimos. The first run takes a couple minutes to set up the
   environment — that's normal.

Note: `wizlaunch` (multi-account "vault" feature) is written in Rust
and needs a working Rust/MSVC toolchain to build correctly — if you
don't have one, that specific feature stays disabled, but everything
else (auto quest, auto combat, etc.) still works fine on a single
account.

### How to launch

**Don't use `Deimos.exe`** — it's a stale compiled build and can error
out. The correct, tested method is to run straight from the Python
source:

1. Make sure all the Wizard101 clients you want to use are already
   logged in on the desired wizard.
2. Double-click **`start.bat`** — launches Deimos directly from source
   (`.venv\Scripts\python.exe Deimos.py`), no compiled exe needed.

If `start.bat` isn't present, or you want to run it manually from a
terminal:
```
.venv\Scripts\python.exe Deimos.py
```

### How to hook a client

1. In the Deimos GUI, go to the **Launcher** tab.
2. Click **Hook** on the client you want to control. You should see a
   message like "Manually hooked client 'p1'".
3. If hooking fails with an error like *"Pattern ... failed. You most
   likely need to restart the client"*, this is not a code problem — it's
   almost always a leftover hook from a previous session that wasn't
   closed cleanly. **Fix**: fully close Wizard101 (not just Deimos),
   reopen the game, and try hooking again.

### Main hotkeys

- `F3` — Toggle auto questing
- `F4` — Toggle auto dialogue (**needed together with F3** to actually
  advance NPC dialogue — F3 alone just waits passively for dialogue to
  finish)
- `F9`/configured key — Toggle auto combat
- `F2` — Toggle auto sigil
- `X` — Press X on all clients
- `F1` — Freecam

Full hotkey list is in `Deimos-config.ini`. Any config change requires a
restart of the tool.

### Configuring auto combat (Playstyle)

Auto combat uses a customizable text config — it doesn't work "out of
the box" by default:

1. Go to the **Combat** tab in the GUI.
2. Click the **import** icon and select a config file (plain text — see
   `examples/combat_config_balance_example.txt` for a full, live-tested
   config for a Balance-school deck).
3. Click the **refresh/apply** icon to activate it.
4. **Important**: the config does NOT persist across Deimos restarts —
   re-import it every time you restart the tool.

Quick syntax: `any<damage> @ enemy | any<blade> @ self | pass` — tries
options left to right, the first one that successfully casts wins the
round. Supports conditions (`?(self.health < 30%) ...`), targets
(`@ boss`, `@ aoe`, `@ enemy`), and enchanting-and-casting in the same
turn (`card[any<enchant>] @ target`). Full docs in
`libs/wizsprinter/wizwalker/extensions/wizsprinter/combat_backends/CONDITIONS.md`.

### If something stops working mid-session

- **A hook fails or the client behaves strangely**: restart Wizard101
  (the game, not just Deimos) — this fixes it almost every time.
- **Auto quest stops on its own for no apparent reason**: check the
  Deimos console/log window, it might be an unhandled error in a
  particular zone (e.g. private housing instances) — please report it,
  several known cases are already fixed in this fork.
- **Closing Deimos**: always use the window's X button, don't force-kill
  the process (task manager, killing the terminal) — an unclean close
  can leave an orphaned hook in the game that then blocks the next hook
  attempt (see above).

### Important
- This is a free tool and will stay that way.
- Auto questing and auto sigil are generalized code by design — it's not
  possible to cover every single quest/edge case.
- There are more advanced GUI features (bot creator, flythrough creator)
  documented in the [original wiki](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki).

### Other useful docs
- `tools/diagnostics/diagnose.py` — quick health check of all core
  hooks, especially useful right after a new KingsIsle patch.
- [`CONTRIBUTING.md`](CONTRIBUTING.md) — how to contribute and the
  methodology used to fix broken patterns/offsets.
- [`ROADMAP.md`](ROADMAP.md) — known open issues.
- [`SESSION_NOTES_2026-08-12.md`](SESSION_NOTES_2026-08-12.md) — full
  technical writeup of every fix.
