# Fixing a broken memory offset/pattern

Full bilingual methodology lives in `CONTRIBUTING.md` — this is the condensed version for quick reference; read `CONTRIBUTING.md` before doing this work for real.

When KingsIsle ships a client patch, compiled struct layouts/functions can shift in ways that aren't statically predictable.

1. **Start from `tools/diagnostics/diagnose.py`** — quick health check of all core hooks, tells you which one is broken (fails to match, or reads back empty/wrong) without manual digging.
2. **Pattern (hook) no longer matches**: try a fuzzy search (tolerates a few different bytes) first. If that also comes back with zero results, the function was likely restructured, not just recompiled — byte-similarity search won't find it. Use `tools/diagnostics/_hw_watchpoint.py`, a real Windows hardware-breakpoint debugger (Dr0-Dr7 registers), to watch which instruction actually touches a target address while triggering the relevant in-game action (e.g. walk and see which instruction writes your position). **Always validate it against its own `if __name__ == "__main__"` self-test (throwaway notepad.exe) before pointing it at the real game.**
3. **Struct offset reads garbage or a wrong-looking pointer** (e.g. always 0, or pointing inside module code instead of the heap): scan a range of nearby offsets for a "plausible" pointer — in heap range, whose first qword looks like a vtable (itself pointing back into the module). Then **verify** by following the chain to a concrete, sane value (a real spell name, a client ID that matches) — a "plausible" candidate that fails this final check is common and must be discarded, not shipped.
4. **Offset shifts are not uniform.** Different fields in the same struct can move by different amounts after the same patch (documented example: three fields shifted by -128, -144, -208 bytes respectively after one patch). Never assume "found the shift for field A" tells you the shift for nearby field B.
5. **Always confirm live** against the running game — not just "looks right in isolation." Cross-check with what the user actually sees on screen (which card/name/text) whenever possible.

PR expectations: reference the tested client revision (`Bin\revision.dat`), a code comment explaining what was broken and *how* the new value was verified (not just the new number), and live confirmation, not just "code looks correct."
