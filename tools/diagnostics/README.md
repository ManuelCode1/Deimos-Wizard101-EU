# Diagnostic scripts / Script diagnostici

**IT**: Script standalone usati per diagnosticare e correggere gli hook
di memoria rotti dopo la patch KingsIsle del 2026-08-12 (vedi
`SESSION_NOTES_2026-08-12.md` nella root della repo per il resoconto
completo). Ognuno bypassa la GUI di Deimos e testa un pezzo specifico
in isolamento — utili come punto di partenza se una *futura* patch
rompe di nuovo qualcosa.

**EN**: Standalone scripts used to diagnose and fix the memory hooks
broken by the 2026-08-12 KingsIsle patch (see `SESSION_NOTES_2026-08-12.md`
in the repo root for the full writeup). Each one bypasses the Deimos GUI
and tests one specific piece in isolation — useful as a starting point
if a *future* patch breaks something again.

## Come usarli / How to use them

Vanno lanciati con l'interprete della venv del progetto, dalla root della
repo (non da dentro questa cartella) mentre Wizard101 è aperto e loggato:
Run them with the project's venv interpreter, from the repo root (not
from inside this folder) while Wizard101 is open and logged in:

```
.venv\Scripts\python.exe tools\diagnostics\diagnose.py
```

Molti hanno `override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")`
hardcoded per il client italiano — modificalo per il tuo path
d'installazione se necessario. / Many have that install path hardcoded
for the Italian client — edit it for your own install path if needed.

⚠️ Alcuni di questi script (`_hw_watchpoint.py` e chi lo usa) attaccano
un vero debugger Windows al processo di gioco. Non è pericoloso di per
sé, ma è una categoria di tecnica più "visibile" a un eventuale
anti-cheat rispetto alla normale lettura di memoria — usali con
cognizione di causa, idealmente su un account secondario. / Some of
these scripts (`_hw_watchpoint.py` and its users) attach a real Windows
debugger to the game process. Not dangerous by itself, but it's a more
"visible" technique category than plain memory reads to any anti-cheat —
use knowingly, ideally on a secondary account.

## Indice / Index

- `diagnose.py` — **inizia da qui**: controlla tutti gli hook principali
  in un colpo solo e riporta chiaramente cosa funziona e cosa no. /
  **start here**: checks all core hooks in one go and clearly reports
  what works and what doesn't.
- `_probe_hook.py`, `_probe_all_hooks.py` — test minimo di
  connessione/hook, bypassa la GUI. / minimal connection/hook test,
  bypasses the GUI.
- `_probe_readonly_check.py` — disassembla (sola lettura) l'intorno di
  un match di pattern prima di installarlo. / read-only disassembly
  around a pattern match before installing it.
- `_probe_root_window_only.py`, `_probe_root_window_poll.py`,
  `_probe_root_window_zonechange.py`, `_probe_client_hook_only.py`,
  `_probe_render_context_only.py`, `_probe_drops_toggle_only.py`,
  `_probe_movement_teleport_only.py` — test isolati per singolo hook. /
  isolated single-hook tests.
- `_hw_watchpoint.py` — libreria watchpoint hardware validata (vedi
  `if __name__ == "__main__"` per il self-test). / validated hardware
  watchpoint library (see `if __name__ == "__main__"` for the self-test).
- `_probe_watch_position.py`, `_probe_watch_rootwindow_candidate.py`,
  `_probe_trigger_ui_and_watch.py`, `_probe_deref_candidate.py` —
  esempi d'uso del watchpoint per trovare/verificare pattern rotti. /
  watchpoint usage examples to find/verify broken patterns.
- `_probe_test_suspend.py` — test isolato della sospensione thread. /
  isolated thread-suspension test.
- `_probe_verify_new_pattern.py`, `_probe_dump_new_prologue.py`,
  `_probe_inspect_teleport_hit.py`, `_probe_find_text_offset.py` —
  usati per costruire/verificare nuovi pattern e offset, riusabili come
  template. / used to build/verify new patterns and offsets, reusable
  as templates.
- `_probe_cards.py`, `_probe_cards_verify.py`, `_probe_enchantable.py`,
  `_probe_grayed_check.py`, `_probe_grayed_scan.py` — diagnostica
  lettura carte da combattimento. / combat-card reading diagnostics.
- `_probe_pip_bug.py`, `_probe_pip_offsets.py`, `_probe_pips_castable.py`,
  `_probe_castable_v2.py` — diagnostica calcolo pip/affordability. /
  pip/affordability calculation diagnostics.
- `_probe_combat_participant.py`, `_probe_duel_phase.py`,
  `_probe_combat_live.py`, `_probe_full_hook_chain.py` — diagnostica
  stato di combattimento e catena hook completa. / combat state and
  full hook chain diagnostics.
- `_probe_mouseless_click.py`, `_probe_instant_click.py`,
  `_probe_target_click.py`, `_probe_real_cast.py`,
  `_probe_window_rect.py` — diagnostica del click/targeting in
  combattimento. / combat click/targeting diagnostics.
- `_probe_quest_stability.py`, `_probe_is_free_diag.py`,
  `_probe_verify_values.py` — diagnostica varia auto quest. /
  miscellaneous auto-quest diagnostics.
