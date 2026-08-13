# Deimos-Wizard101: post-patch breakage report and fixes (client revision r799379.Wizard_1_590)

## Context

Not client-locale-specific. Verified byte-for-byte that upstream `master`
has the same broken patterns/offsets as my local clone did before these
fixes — this is the general "offsets shift after a KI patch" problem
(Codeberg #24, #126), just documented in full for one specific client
revision. Client: `Wizard101(IT)` (Italian/EU), binary
`Bin\WizardGraphicalClient.exe`, revision `r799379.Wizard_1_590` (from
`Bin\revision.dat`).

Methodology: for each broken hook/offset, either (a) re-derived the
correct pattern using a Windows hardware-debugger watchpoint
(`DebugActiveProcess` + Dr0-Dr7) to observe which instruction really
touches the target data, or (b) live A/B memory diffing between two
known-different game states to find which offset actually tracks the
value in question — cross-checked against the actual game UI, not static
analysis. Every fix below was confirmed live against the real running
game, not just unit-tested in isolation.

---

## 1. Autobot scratch-space allocation (`AUTOBOT_PATTERN`)

`libs/wizwalker/wizwalker/memory/handler.py`

The pattern used to find "dead space" inside a game function for hook
trampolines matched zero results, even fuzzy (12/34 bytes tolerance) —
the function was recompiled/restructured, not just moved.

**Fix**: stop searching for space inside the game binary entirely.
Allocate our own memory via `VirtualAllocEx` near the module (within
±32-bit relative jump range). No pattern needed at all, immune to future
recompiles. See `_find_free_region_near()` / `_get_autobot_address()`.

## 2. Hardcoded "original instruction" replay bytes

`libs/wizwalker/wizwalker/memory/hooks.py`

`MemoryHook.hook()` replayed hardcoded bytes captured at pattern-authoring
time instead of the real live bytes. A recompile can change registers/
encoding while the pattern still matches — replaying stale bytes can
corrupt execution or silently produce wrong values.

**Fix**: `hook()` now reads `self.jump_original_bytecode` from live memory
*before* generating hook bytecode, and every `bytecode_generator()` uses
that instead of a literal. Applied to `PlayerHook`, `PlayerStatHook`,
`QuestHook`, `ClientHook`, `RootWindowHook`, `RenderContextHook`,
`DropsToggleHook`, `MovementTeleportHook`. NOT applied to `ChatHook`/
`ChatSendHook`/`MouselessCursorMoveHook` (unused by `activate_all_hooks`,
out of scope, but likely have the same bug).

## 3. `MovementTeleportHook` pattern gone entirely

`libs/wizwalker/wizwalker/memory/hooks.py`

Zero matches even fuzzy. Used a hardware watchpoint to find the real
function live (same logical offsets `0x1B8/0x70/0x78/+8/+0x58/+0x60/+0x88`,
so the *logic* didn't change) — but the compiler dropped a "sentinel"
write that made the old pattern unique, changed stack frame size
(0x20 vs 0x30), and reordered instructions.

**Fix**: new pattern:
```python
pattern = rb"\x48\x89\x5C\x24\x08\x57\x48\x83\xEC\x20\x48\x8B\x99\xB8" \
          rb"\x01\x00\x00\x48\x85\xDB\x74.\x4C\x8B\x43\x70" \
          rb"\x48\x8B\x5B\x78\x48\x85\xDB\x74.\xF0\xFF\x43\x08"
instruction_length = 10  # was 6
noops = 5                # was 1
```
Also made the two collision-bypass patterns in `prehook()` non-fatal
(they're still broken separately, unaddressed) — teleport still works
without the bypass, just falls through instead of crashing setup.

## 4. Race condition patching hot code (`root_window` crash)

`libs/wizwalker/wizwalker/memory/hooks.py`

Writing hook bytes over a frequently-executed instruction without
suspending other threads creates a window where another thread can be
mid-instruction exactly when the write happens — classic hot-patching
crash. Confirmed via execute-watchpoint that the candidate address fires
constantly with a stable register (r13), i.e. it's legitimate hot code,
not a bad match.

**Fix**: `MemoryHook.hook()` (base + `MovementTeleportHook`'s override)
now suspends every thread in the game process for the duration of the
write, via new `_suspended_process` context manager (Toolhelp32Snapshot
enumeration + `SuspendThread`/`ResumeThread`).

## 5. `root_window` hook wrote to wrong register / exported from wrong register

`libs/wizwalker/wizwalker/memory/hooks.py` — `RootWindowHook.bytecode_generator()`

Even after fix #4, the exported value stayed 0. Two separate hardcoded
bugs: base register hardcoded as `r15` (real one, confirmed via
watchpoint register capture, is `r13`); value always exported from `rax`
but the real instruction writes to `rcx`.

**Fix**: rewritten to use `self.jump_original_bytecode` (fix #2) for the
read instruction, export from `rcx` explicitly.

## 6. `Window.maybe_text()` — silent empty string everywhere (high impact)

`libs/wizwalker/wizwalker/memory/memory_objects/window.py`

Fixed offset for reading a window's text (712 for `ControlText`/
`ControlList`, 736 default) pointed to wrong memory after the struct
shifted → `string_len` always read as 0 → silently empty string, no
error. This breaks quest text, "press X to..." popups, NPC dialogue text,
item names — anything read through `maybe_text()`.

**Fix**: re-derived by scanning a real on-screen `ControlText` window
(quest goal text) for a {pointer, length} pair that decodes to readable
UTF-16LE text. Found at **584** instead of 712 (clean -128 byte shift).
Changed the `ControlText`/`ControlList` offset from 712 → 584.

**NOT verified**: the default offset (736) for other window types.

## 7. `Window.maybe_graphical_spell()` — combat card data offset wrong

`libs/wizwalker/wizwalker/memory/memory_objects/window.py`

Hardcoded offset 1104 pointed *inside the game module itself*
(code/vtable range), not a real heap `GraphicalSpell` object — same bug
family as #6 but a different, non-uniform shift (-144 bytes, not -128).
This silently breaks all card-reading (`CombatCard.name()`, spell
effects, pip cost, castability) — auto-combat detects the fight but
never has any valid data to decide on, so it plays nothing.

**Fix**: changed offset 1104 → **960**. Found by scanning candidate
pointers whose target looks like a real heap object (first qword
resembles a vtable pointer) and actually following
`spell_template()`→`name()` to confirm a real, human-readable spell name
comes out.

## 8. `Window.maybe_combat_participant()` — can't identify which combatant is you

`libs/wizwalker/wizwalker/memory/memory_objects/window.py`

Hardcoded offset 1888 on `CombatantControl` windows always returned 0
(null pointer). This breaks `get_client_member()` (needed to read your
own pips, stun status, etc.) — `ValueError: Couldn't find client's
CombatMember`, every round.

**Fix**: changed offset 1888 → **1680** (yet another different shift,
-208 bytes — confirms there's no single uniform shift across this whole
struct, each field moved independently, presumably from members being
added/removed at different points in the class hierarchy). Found/verified
by scanning for a pointer whose `owner_id_full()` (itself unmodified,
offset 112 inside `CombatParticipant` — that inner object's layout is
untouched) matches the client's own `global_id_full()`.

## 9. `CombatCard.is_castable()` — completely broken affordability check

`libs/wizwalker/wizwalker/combat/card.py`

`Window.maybe_spell_grayed()` (offset 1208) was previously used to check
if a card is playable. Live A/B memory diffing (same hand, one state
where every card should read as affordable, one state where only a
6-pip card should be unaffordable at 4 pips) found **no offset anywhere
in the 900-1300 range of the SpellCheckBox window** that tracks
affordability at all — offset 1208 read `True` (grayed) for literally
every card, including 0-pip ones. Best guess: this "grayed" state is
computed client-side for rendering only now, no longer persisted as a
readable memory flag.

**Fix**: rewrote `is_castable()` to compute affordability in Python
instead of reading a game-side flag: reads the card's real pip cost
(`GraphicalSpell.pip_cost().spell_rank()`, offset 80 inside `SpellRank` —
unaffected by this patch, confirmed correct) and compares against the
player's actual available pips.

**Important game-mechanics detail also needed for the pip math**: power
pips (gold) *and* school-colored pips (Balance/Fire/Ice/etc., e.g. from
Archmastery) are each worth **2** toward casting cost — only white/
generic pips are worth 1. The first pass of this fix summed all pip
counts at weight 1 and still undercounted. Final formula:
```python
available_pips = generic_pips + (power_pips + balance_pips + death_pips
                  + fire_pips + ice_pips + life_pips + myth_pips
                  + storm_pips) * 2
```
(shadow pips are a separate resource, compared against
`spell.shadow_pips()` on the cost side).

## 10. Two unguarded exceptions killing `questing_loop` permanently

`src/questing.py`, `src/utils.py`

Not offset bugs — genuine expected-failure-case gaps. `try_task_coro`
only auto-retries `MemoryInvalidated`/`ExceptionalTimeout`; anything else
is logged and re-raised, permanently killing the task silently until the
user notices and manually re-toggles questing.

- `get_zone_chunks()` (`questing.py`, used by `auto_collect_rewrite` for
  "find X in this zone" quests) raises `ValueError: File zone.nav not
  found` in zones that ship no nav mesh (private housing instances, at
  minimum). **Fix**: try/except, skip collection for that zone instead of
  crashing the whole loop.
- `buy_potions()` (`utils.py`, called from `refill_potions`/
  `auto_potions`) can hit `FriendBusyOrInstanceClosed` when recalling to
  buy potions if the target instance/friend isn't reachable. Every other
  call site of `safe_wait_for_zone_change` in the codebase already
  catches this correctly — this one spot was missed. **Fix**: added the
  same catch, abandon this recall attempt, potions retried next time
  they're needed.

## 11. `buy_potions()` could kill the entire Deimos process, not just one task

`src/utils.py`

Separate from #10: the whole potion-buying UI sequence was wrapped in a
bare `except: ... raise KeyboardInterrupt`. A comment elsewhere in the
codebase (`Deimos.py:363`) confirms this is an intentional "kill the
whole tool" escape hatch — but because it's a bare `except:`, it fired
on *any* hiccup during potion buying, not just genuinely unrecoverable
ones (a transient memory-read glitch, or even the user toggling questing
off mid-purchase triggering a normal `asyncio.CancelledError`). Worse:
`KeyboardInterrupt` subclasses `BaseException`, not `Exception`, so it
bypasses `try_task_coro`'s `except Exception` entirely — it doesn't get
the normal per-task failure handling, it propagates and can take down
the whole running process.

**Fix**: removed the escalation to `KeyboardInterrupt`. `CancelledError`
propagates cleanly (standard behavior); every other exception is logged
clearly and re-raised as itself, so `try_task_coro` handles it exactly
like it already handles every other function in the codebase (retry
known memory errors, otherwise stop only that one task).

---

## Also fixed, environment-only (not upstream-relevant)

- Renamed project folder broke `.venv` editable-install `.pth` files
  (absolute paths baked in) → `ModuleNotFoundError`. Rewrote the two
  `.pth` files.
- Stale compiled `Deimos.exe` (predating a fix that disabled its broken
  auto-updater) tried to self-update, got a literal `"Not found."`
  response body, wrote it unvalidated to `DeimosUpdater.exe`, tried to
  execute it → Windows "16-bit application" error. Deleted the stale
  exe; run from source (`.venv/Scripts/python.exe Deimos.py`) instead.
- `Deimos.py`'s GUI command loop (`handle_gui()`) died silently on its
  very first iteration from an `AttributeError` on
  `wizlaunch.list_accounts()` (the compiled Rust module `wizlaunch` is
  empty — `dir(wizlaunch)` exports nothing, likely a local Rust/MSVC
  toolchain problem, not investigated further) — and because nothing
  awaited/read that task's result, it died with no visible error,
  permanently freezing every GUI button including "Hook". Isolated the
  `list_accounts()` call in try/except, added a permanent
  `add_done_callback` logger so this class of silent death is visible in
  the future. Multi-account "vault" feature stays disabled until
  `wizlaunch` is rebuilt — not needed for single-account use.

## Known still-broken / out of scope

- `MovementTeleportHook.prehook()`'s two collision-bypass patterns
  (unrelated to the main teleport pattern) remain broken — made
  non-fatal, not fixed. Only matters for edge cases like entering a
  dungeon while something physically blocks the path.
- `ChatHook`/`ChatSendHook`/`MouselessCursorMoveHook` likely have the
  same hardcoded-replay-bytes bug as #2, never verified (not used by
  `activate_all_hooks`).
- `maybe_text()`'s default offset (736, for window types other than
  `ControlText`/`ControlList`) unverified — only `ControlText` was
  directly confirmed for #6.
- `wizlaunch` (Rust extension, multi-account vault) not rebuilt — needs
  a working Rust/MSVC toolchain locally, separate problem.

## Suggested follow-up for upstream

Client revision `r799379.Wizard_1_590` is the reference point for every
offset above. Worth noting for whoever picks this up: the offset shifts
are **not uniform** across a given struct — `maybe_text` shifted -128,
`maybe_graphical_spell` shifted -144, `maybe_combat_participant` shifted
-208, all within window.py's `Window`/`SpellCheckBox`/`CombatantControl`
handling. That means this patch added/removed fields at multiple
different points in the class hierarchy, not a single clean insertion —
worth keeping in mind if diffing against a pre-patch binary.
