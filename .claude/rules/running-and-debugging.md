# Running and debugging Deimos

## Launch command

```
".venv/Scripts/python.exe" Deimos.py
```

**Never** `python Deimos.py` (system Python) — fails immediately with `ModuleNotFoundError: No module named 'wizwalker'`, since the workspace deps (`libs/wizwalker`, `libs/wizsprinter`, `libs/wizlaunch`) only exist inside `.venv`. `start.bat` runs `uv sync` on first launch if `.venv` doesn't exist yet, then calls the same venv python — safe to use as the reference for the exact invocation.

For combat debugging, always set both env vars — without `DEIMOS_COMBAT_DEBUG=1` the round-by-round combat log is silent/generic (no `[COND-DBG]`/`[MT-DBG]` lines) and useless for diagnosing why a card was or wasn't played:

```
DEIMOS_COMBAT_DEBUG=1 PYTHONUNBUFFERED=1 ".venv/Scripts/python.exe" Deimos.py
```

Never use `Deimos.exe` (stale compiled build, can error out) — always run from source.

## Closing Deimos

Always close via the GUI's X button, never force-kill the process (task manager, killing the terminal). An unclean close leaves an orphaned hook in the game that blocks the next attach attempt ("Pattern ... failed. You most likely need to restart the client" on next hook — fix is closing Wizard101 itself, not just Deimos, and reopening).

In the log, `ToolClosedException` / "Tool close triggered by user" is a **normal** close, not a crash — don't treat it as an error to investigate.

Before relaunching, verify the old process is actually gone:
```powershell
Get-Process -Name "python*" -ErrorAction SilentlyContinue
```

## Python does not hot-reload

Any edit to a `.py` file or to `combat_config.txt` has **zero effect** on an already-running Deimos process:
- The interpreter already has the old module bytecode loaded — editing `sprinty_combat.py` mid-session changes nothing until restart.
- `SprintyCombat` snapshots its combat config once per fight *entry* — even after a restart, a fix made mid-fight won't apply until that fight ends and a new one begins.

Always close and relaunch to test a change. Never report a fix as "done" without having verified it live post-restart.

## try_task_coro retry/crash semantics (`src/utils.py`)

Every top-level async loop (`combat_loop`, `questing_loop`, `dialogue_loop`, `sigil_loop`, ...) is wrapped in `try_task_coro`, which distinguishes two failure modes:

- `wizwalker.errors.MemoryInvalidated` / `ExceptionalTimeout` → retried silently, up to 10 times, `await asyncio.sleep(1)` between attempts. Logged as `Task <...> encountered a memory error (<ExceptionType>: <message>), retrying (N/10)...`. After 10 failed attempts: `ERROR ... exceeded max retries (10), giving up. Last error: ...`. (The exception type/message logging was added 2026-08-18 — previously this branch logged no detail at all, making repeat stalls impossible to diagnose from the log alone.)
- Any other `Exception` → logged with a full traceback (`Task <...> crashed with an unhandled error:`) and **re-raised**, killing that loop until the user restarts Deimos or another code path recreates the task.

A `combat_loop`/`dialogue_loop`/etc. crash traceback that bottoms out in `pymem.exception.WinAPIError` / `MemoryReadError` at essentially the same timestamp across multiple unrelated loops is a strong signal the **Wizard101 game client itself** crashed or was closed — not a Deimos bug. Check `Get-Process | Where-Object { $_.ProcessName -like "*Wizard*" }`: if only `WizardLauncher`/`WizardBrowser` show up (no graphical client process), the game went down and needs to come back up before Deimos can do anything useful again.

## RESOLVED (2026-08-18): teleport silently doing nothing / landing underground forever

Two compounding bugs in `Client._teleport_object()` (`libs/wizwalker/wizwalker/client.py`), both fixed live during a real stuck-underground session:

1. **`should_update` stuck flag never recovered on the pre-check wait.** Before writing a new teleport, the method waits for any prior in-flight `should_update` to clear (`wait_on_inuse_timeout`, default 1.0s). If a *previous* teleport was never consumed by the game, this flag stays `True` forever — and the only recovery code (force it back to `False`) lived in the *second* wait's timeout handler, which this first check never reaches before raising. Once stuck, every subsequent teleport call (including from a completely different `questing_loop` restart) hit the identical `ExceptionalTimeout: Timed out waiting for coro should_update` and never moved — confirmed live: `try_task_coro` retried this 10/10 times with the exact same error before giving up. Fix: catch the timeout on this first wait too, force `write_should_update(False)`, and proceed with the new teleport instead of propagating.

2. **The `je` movement-guard instructions were only ever restored on a timeout, never on success.** `_teleport_object` NOPs out two jump instructions (found once via pattern scan and cached for the client's lifetime — see `_get_je_instruction_forward_backwards`) to let a manually-written position take effect, then is supposed to restore them afterward. The restore code only ran inside the `except ExceptionalTimeout:` branch of the *second* wait — if `should_update` cleared normally (no timeout), the method just returned, leaving those two instructions permanently patched from that point on. Once fix #1 above stopped the timeouts from happening, *every* subsequent teleport call — including the `auto_adjusting_teleport` Z-unstick spiral (4/4 attempts, `+300`/`+800`/`+1500`/`+3000`) — landed the character at the exact starting position with zero movement and no error, because the guard instructions those jumps implement never got re-armed. Confirmed live: player visibly stuck underground in `EM_Z15_NightmareKrok`, `distance` field unmoving for 3+ minutes and multiple `questing_loop` restarts, until this fix. Fix: restore the `je` bytes unconditionally after the wait, success or timeout — not just in the exception path.

Together, these explain the old "known-unresolved" entry below: the far-from-objective case eventually calls the same underlying `_teleport_object`, so it inherited both bugs.

### Historical: the two failure modes as they looked live, for pattern-matching a future regression

- Bug #1 alone: `questing_loop` dies with `ExceptionalTimeout: Timed out waiting for coro should_update` on *every* retry, identical error, `distance` field never moves, `try_task_coro` gives up after 10/10.
- Bug #2 alone (after #1 is fixed): no exceptions at all, `should_update` clears fine, but the character's real in-game position never changes no matter how many teleports are issued — silently a no-op. Only visible by cross-checking with what the user actually sees on screen (the log alone looks "healthy").

## UNRESOLVED (as of 2026-08-18): one specific coordinate survives both fixes above

Reported live in `EM_Z15_NightmareKrok` at `<XYZ (71.71824645996094, 6276.58056640625, 197.1492462158203)>` — `auto_adjusting_teleport()`'s Z-unstick phase (`src/teleport_math.py`) cycled through all four lift heights (+300/+800/+1500/+3000) repeatedly for 30+ minutes across many retry rounds, and the "settled at" position logged after *every single lift* was bit-for-bit identical to the original stuck position, regardless of how high the requested lift was. A genuine gravity-settle from different starting heights landing on the exact same 15-significant-digit float every time is not physically plausible — this smells like a silent no-op on this specific write, not real physics.

Both known `_teleport_object` bugs (see above) are confirmed fixed and working elsewhere in the same session (multiple successful zone hops from *different* stuck spots right after each fix). So whatever is different about this coordinate is either: (a) a distinct, not-yet-identified guard/collision-correction that only this fix's two "je" instructions don't cover, or (b) genuine server-side position validation rejecting large-magnitude memory-hack teleports and silently resyncing to last-known-good — which would also explain why the user's own manual WASD movement AND in-game Recall both failed to escape (if Recall in a dungeon returns to the instance entrance, and that entrance is itself adjacent to/inside the same bad collision pocket, it would look like it "failed" too).

Diagnostic logging was added to `auto_adjusting_teleport()`'s previously-silent X/Y spiral phase (before the Z-lift fallback) specifically to answer this — prior to this change there was zero visibility into whether the spiral even ran or moved the character at all. Next time this reproduces, check the new `spiral:` log lines first: if `spiral attempt N: requested=..., now at=...` never shows the position actually changing either, that's strong evidence for a genuinely reused-everywhere write path, not something specific to this method — in which case the next real lead is a hardware-breakpoint watch (`tools/diagnostics/_hw_watchpoint.py`) on this exact coordinate's memory address while reproducing live, per `.claude/rules/offset-patching.md`. Do NOT guess at a new offset/hook blind — verify first.

The only game-side workaround that hasn't been tried: walking through a real loading-screen transition (a room-to-room door inside the dungeon, not a full logout) to force a legitimate position resync without losing dungeon progress.

## FIXED (2026-08-18): spiral door world-selection menu never dismissed

A separate cause of the same symptom (endless re-teleport with zero progress, confirmed live in `EM_Z00_Aeriel_HUB` on quest "Sconfiggi Guardiano ombra... Qui: Zanadu"): a spiral door's world-selection menu (lists destinations like Zanadu, Fantasia) opened and was never dismissed. `is_free()` didn't check for it at all, so every loop that gates on `is_free()` thought the character was free to act and kept re-teleporting to the quest objective, while the menu sat on screen blocking real progress. User confirmed live by closing it manually.

Two-part fix:
1. `is_free()` (`src/utils.py`) now also checks `spiral_door_world_path`, and a new generic `MessageBoxModalWindow` check (`generic_modal_box_path`) for other unhandled confirmation popups (dungeon warnings, friend-busy prompts) - both previously unchecked. `is_free_leader_questing()` (`src/questing.py`) got the same modal-box check for consistency.
2. `auto_quest_solo()` (`src/questing.py`) now checks for the open door **before** the `is_free()` gate, not inside it - if it were inside, the now-correct `is_free()` would itself block reaching the code that closes the door, deadlocking permanently. When open, it reuses `new_world_doors()`/`spiral_door_with_quest()` (already used by the multi-client leader path via `handle_spiral_navigation()`) to select the right world and confirm.

The generic modal box check only makes other loops correctly *wait* - nothing auto-dismisses those popups yet, since some (e.g. the friend-busy "reset dungeon?" prompt) would be destructive to confirm blindly. Add a specific dismiss action only once you know which popup and which button is safe.

## FIXED (2026-08-18): English-only string matching against an Italian-localized client

Two bugs found once the spiral door fix above actually exposed the menu to inspection - the game client here runs in Italian, and several checks in the codebase hardcode English substrings that silently never match:

1. **`new_world_doors()` title check** (`src/questing.py`) - looked for `"Streamportal"` in the door's title text. Live logging (added while diagnosing) showed the actual title is `"Portale Raggiante"` - the check always failed, `new_portals_cycle()` (which actually selects a destination by name) never ran, and every door fell through to `spiral_door_with_quest()`'s blind teleport-click, which can't pick a destination and just spun clicking `teleportButton` forever (now bounded to 10s/40 clicks with a log line if it gives up - see `spiral_door_with_quest()` in `src/utils.py`). Fixed by also matching `"Portale Raggiante"`. **`"Nanavator"`'s Italian title is still unconfirmed** - add it the same way once seen live in a debug log.

2. **`get_quest_zone_name()` destination-parsing regex** (`src/questing.py`) - only matched the English `"<text> in <World Name> (0 of 3)"` phrasing via `r"\s+in\s+([^\(]*)"`. Italian quest text uses `"Qui: <World Name>"` instead (e.g. `"Sconfiggi Serafina ombra... Qui: Zanadu"`), which never matched, so this always returned `''`. That empty string bug was worse than just "world selection does nothing" - **empty string is a substring of everything in Python**, so `find_quest_zone_area_name()`'s `if piece in d_location` check would silently "match" the FIRST entry in `streamportal_locations`/`nanavator_locations` regardless of the real destination, sending the character to the *wrong* world with no error. Fixed by also trying `r"Qui:\s*([^\(]*)"` when the English pattern doesn't match.

**Other likely-same-bug locations found but NOT fixed** (no live evidence of the actual Italian text yet, and guessing wrong here silently breaks a different code path rather than fixing it - verify before patching, per `.claude/rules/offset-patching.md`'s methodology applied to text/localization instead of memory offsets):
- `"to enter"` / `"to talk"` checks in `auto_quest_solo()`/`Quester` (`src/questing.py`, both the leader and solo interactable-handling blocks) - distinguish dungeon-entry vs NPC-talk popups by matching English substrings in the popup message text (`read_popup()`). If these popups are also Italian, the branch distinction silently fails.
- `"Photomance"` check (same function) - gates Photomancy-quest-specific key presses on an English quest-objective substring.

If either of these turns out to be broken too, the fix pattern is the same: get the live Italian text via debug logging first, then add it as an additional match - never guess the translation.

## FIXED (2026-08-18): far-from-objective stall had zero recovery at all

`auto_quest_solo()` (`src/questing.py`) branches on whether the objective is `> 750.0` units away (still navigating, calls `navmap_tp`) or closer (checks for an interactable prompt). Only the close branch had stall detection (`stall_count`/`stall_position`, threshold 40 iterations) — the far branch unconditionally reset `stall_count = 0` every single iteration, so a character endlessly failing to make progress toward a far objective (reported live: "Usa cristallo" in `EM_Z15_NightmareKrok`, the same zone as the coordinate-trap above) had **no recovery path whatsoever**: `navmap_tp` kept getting called forever with no fallback ever triggering, because the stall counter that would have triggered it only existed in the other branch. This was invisible in the log — no error, just an endless identical "questing iteration" line every ~1s with no `appears stuck` message ever appearing, because that message is only logged from the close-branch stall check.

Root cause of *why* `navmap_tp` itself doesn't already catch this: its own internal "did the teleport work" check (`check_success()` in `src/teleport_math.py`) only requires the position to have moved more than 5 units away from where *that specific call* started — a character bouncing in place inside a collision pocket can satisfy this trivially on every call (each bounce is a "small move") while making zero net progress toward the actual objective, so `navmap_tp` returns believing it succeeded and the outer loop has nothing left to catch the case.

Fix: added the same style of stall tracking to the far branch (`far_stall_position`/`far_stall_count`, separate from the near branch's own counters, 20-unit threshold since `navmap_tp` involves larger movements, 15-iteration trigger), calling `auto_adjusting_teleport()` once it fires — same recovery function the near branch already used. Applied but not yet live-verified (needs to reproduce in the same zone to confirm the new `appears stuck far from objective` log line fires and the Z-unstick actually resolves it).

## FIXED (2026-08-18): `wait_for_zone_change()` has no timeout — a silent-forever hang, not a crash

`wait_for_zone_change()` (`src/utils.py`) polls `zone_name()`/`is_loading()` in a bare `while` loop with **no timeout at all**, by design — the comment on it says "allows for waiting in team up forever without any extra checks." That's correct for team-up, but `refill_potions()`'s call chain (`navigate_to_ravenwood()` → `navigate_to_commons_from_ravenwood()`, both call this internally, several times) inherited the same unbounded wait for a scenario that should never legitimately take long: recalling home and walking to Ravenwood.

Reported live: "arriva a casa e si è bloccato" (froze partway home) — confirmed via the log going **completely silent** after the single `Awaiting loading` line (no error, no further output, ever — over a minute of nothing when a real loading screen takes a few seconds). Root cause: if the `HOME` recall keypress (or the Ravenwood→Commons teleport) doesn't actually trigger a real zone transition — same broad category as tonight's other "action didn't do what it should have" bugs — `zone_name()` never changes and the coroutine waits forever with zero diagnostic output, indistinguishable from a genuine crash except that no traceback ever appears.

First fix: `refill_potions()` wraps the `navigate_to_ravenwood()` + `navigate_to_commons_from_ravenwood()` pair in `asyncio.wait_for(..., timeout=45.0)` with up to 3 retries (re-pressing `HOME`/re-teleporting is safe to repeat), logging on each timeout and giving up cleanly (not hanging) after the 3rd. **Live-verified 2026-08-18**: attempt 1 hung and timed out as expected, attempt 2 succeeded all the way through to `buy_potions`/`Using potion` and resumed questing normally — the recovery works, at the cost of a ~45s delay when it triggers.

Real fix (found via a codebase audit after the user asked for deeper investigation): `navigate_to_ravenwood()`/`navigate_to_commons_from_ravenwood()` were using the bare `wait_for_zone_change()` at every step instead of `safe_wait_for_zone_change()` (`src/utils.py:674`) — a **better primitive that already existed** and was already used elsewhere (`questing.py`, `auto_pet.py`) but never wired into these two functions. It has a real per-call timeout (default 10s, raises `LoadingScreenNotFound`/`FriendBusyOrInstanceClosed` instead of hanging) and, more importantly, its loop exits on `zone_name()` inequality rather than depending on `is_loading()` — so it isn't fooled by the suspected `is_loading()` "PageFlip" false-positive (see below). Swapped all 5 call sites across both functions to use it; `refill_potions()`'s outer retry now also catches the new exception types and is a second line of defense (the spiral-door-visibility wait loop inside `navigate_to_ravenwood` still has no timeout of its own) rather than the primary recovery path.

### Open: why did `is_loading()` get stuck in the first place?

`Client.is_loading()` (`libs/wizwalker/wizwalker/client.py:345`) treats either a `TransitionWindow` child under world_view OR a `PageFlip` window under root as "currently loading." Live evidence pointed at `PageFlip` specifically: the hang happened right after mark/recall UI activity (`refill_potions`'s "Already had a mark"/"Mark state is valid" lines), suggesting `PageFlip` might be a generic page-turn-animation window name shared by other UI (book/journal/recall menus) that can linger as a stale false-positive, not exclusively real zone loading.

A codebase audit found: `PageFlip`/`TransitionWindow` are referenced nowhere else in the repo (only inside `is_loading()` itself) and no prior history of this in git log or `SESSION_NOTES` — the hypothesis can't be confirmed or refuted from static code, only from watching the live client. `tools/diagnostics/_probe_root_window_poll.py` already polls `root_window`'s memory address in a loop and would be the fastest way to confirm live (add a `get_child_by_name("PageFlip")` check per tick, correlate against on-screen state) — not yet done. Since `safe_wait_for_zone_change()` no longer depends on `is_loading()` for its core exit condition, this is now a lower-priority curiosity rather than a blocker — but if hangs recur even after the swap above, this is the next real diagnostic step, per `.claude/rules/offset-patching.md`'s "verify live, don't guess" methodology.

Also found by the same audit: `wait_for_zone_change()`/`is_loading()` are called at 60+ other sites across `src/questing.py`, `src/sigil.py`, `src/utils.py`, `src/auto_pet.py`, and exhaustively in `libs/wizsprinter/.../wiz_navigator.py` (30+ bare `wait_for_zone_change()` calls, no timeout) — all equally exposed to the same silent-hang class if `is_loading()`'s false-positive theory is correct. Only the `refill_potions` path has been hardened so far.
