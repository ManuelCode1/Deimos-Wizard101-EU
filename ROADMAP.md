🇮🇹 [Italiano](#italiano) | 🇬🇧 [English](#english)

# Italiano

## Problemi noti / cose da fare

Estratto da `SESSION_NOTES_2026-08-12.md` — dettagli completi lì.

- **`ChatHook`/`ChatSendHook`/`MouselessCursorMoveHook`**: probabilmente
  hanno lo stesso bug di bytecode di replay hardcoded già corretto per
  gli altri 7 hook principali (vedi Fix 2), mai verificato perché non
  usati da `activate_all_hooks()`.
- **I due pattern di bypass-collisioni** in
  `MovementTeleportHook.prehook()` restano rotti (resi non bloccanti, non
  risolti) — rilevante solo per casi limite come entrare in un dungeon
  mentre qualcosa blocca fisicamente il passaggio.
- **`maybe_text()` offset di default (736)**, per tipi di finestra
  diversi da `ControlText`/`ControlList`, e `ControlList` nello
  specifico: non verificati direttamente. Solo `ControlText` è stato
  confermato dal vivo.
- **`wizlaunch`** (funzionalità multi-account "vault"): il modulo Rust
  compilato risulta vuoto (`dir(wizlaunch)` non esporta nulla) — build
  fallita, probabile problema di toolchain Rust/MSVC locale, mai
  risolto. Non serve per l'uso a singolo account.
- **Incantamento in-un-turno (`carta[any<enchant>] @ bersaglio`)**:
  funziona ed è stato confermato dal vivo, ma non è stato testato a
  fondo con `second_enchant` o con carte che hanno requisiti condizionali
  complessi (`req_met`, `gambit`).
- **Deck-building automatico basato sulle carte disponibili**: al
  momento la config di combattimento va scritta a mano (vedi
  `examples/combat_config_balance_example.txt`). Uno strumento che
  legge il tuo mazzo reale e suggerisce/genera una config di base
  sarebbe utile ma non esiste ancora.

Se una FUTURA patch KingsIsle rompe di nuovo qualcosa: parti da
`tools/diagnostics/diagnose.py` e vedi `CONTRIBUTING.md` per la
metodologia usata finora.

---

# English

## Known issues / TODO

Extracted from `SESSION_NOTES_2026-08-12.md` — full details there.

- **`ChatHook`/`ChatSendHook`/`MouselessCursorMoveHook`**: likely have
  the same hardcoded-replay-bytecode bug already fixed for the other 7
  core hooks (see Fix 2), never verified since they're unused by
  `activate_all_hooks()`.
- **The two collision-bypass patterns** in
  `MovementTeleportHook.prehook()` remain broken (made non-blocking, not
  fixed) - only matters for edge cases like entering a dungeon while
  something physically blocks the path.
- **`maybe_text()`'s default offset (736)**, for window types other than
  `ControlText`/`ControlList`, and `ControlList` specifically: not
  directly verified. Only `ControlText` was confirmed live.
- **`wizlaunch`** (multi-account "vault" feature): the compiled Rust
  module is empty (`dir(wizlaunch)` exports nothing) - build failed,
  likely a local Rust/MSVC toolchain issue, never resolved. Not needed
  for single-account use.
- **Same-turn enchanting (`card[any<enchant>] @ target`)**: works and was
  confirmed live, but not thoroughly tested with `second_enchant` or
  cards with complex conditional requirements (`req_met`, `gambit`).
- **Automatic deck-building based on your available cards**: right now
  combat config has to be hand-written (see
  `examples/combat_config_balance_example.txt`). A tool that reads your
  actual deck and suggests/generates a baseline config would be useful
  but doesn't exist yet.

If a FUTURE KingsIsle patch breaks something again: start with
`tools/diagnostics/diagnose.py` and see `CONTRIBUTING.md` for the
methodology used so far.
