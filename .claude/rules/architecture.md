# Architecture

Three layers, from raw memory access up to user-facing automation.

## `libs/wizwalker/` — base library

Process attach/hooking, memory-object reflection (offset-based struct reads over `pymem`), the `Client`/`Duel`/`CombatParticipant`/`CombatMember` memory-object hierarchy, movement/teleport primitives, XYZ math. Hardcoded offsets/patterns here are what breaks on every KingsIsle client patch — see `SESSION_NOTES_2026-08-12.md` for the full log of what broke and how it was re-derived last time, and `.claude/rules/offset-patching.md` for the methodology to reuse next time.

## `libs/wizsprinter/` — auto-combat system

Extends wizwalker with the combat engine:
- `sprinty_combat.py` — `SprintyCombat`/`CombatHandler`, round-by-round evaluation (`try_execute_config`, `evaluate_condition`), card-requirement matching (`does_card_contain_reqs`).
- `combat_backends/` — the config DSL: Lark grammar in `combat_config_parser.py`, `SpellType`/`Condition`/`ConditionTarget`/`AggregationMode` in `combat_api.py`. Full syntax reference: `combat_backends/CONDITIONS.md`. See `.claude/rules/combat-config-dsl.md` for the parts that aren't obvious from the docs alone.

## `libs/wizlaunch/` — multi-account vault (Rust)

Separate component for the multi-account "vault" launcher feature. Needs a working Rust/MSVC toolchain to build; if unavailable, that one feature stays disabled but auto-quest/auto-combat/etc. work fine on a single account regardless.

## `src/` — Deimos-specific orchestration

Sits on top of the two Python libs:
- `questing.py` — auto-quest (`auto_quest_solo`), potion/pet auto-use during questing.
- `teleport_math.py` — `navmap_tp` (nav-mesh pathing with a raw-teleport fast path, see `.claude/rules/running-and-debugging.md` for its known failure mode), `auto_adjusting_teleport` (spiral + Z-lift fallback for stuck positions).
- `sigil.py`, `settings_manager.py` (`DeimosSettings`, backed by `%APPDATA%\Deimos\settings.json`), `config_combat.py` (multi-client config delegation via `###pX` markers in a combat config file), `gui/` (PyQt6 UI).

## `Deimos.py` — entry point and loop wiring

Defines the named async loops (`combat_loop`, `questing_loop`, `dialogue_loop`, `sigil_loop`, `anti_afk_questing_loop`, `entity_detect_combat_loop`, `potion_usage_loop`, `rpc_loop`, `drop_logging_loop`, `zone_check_loop`, `auto_pet_loop`, ...) and starts each as `asyncio.create_task(try_task_coro(loop_fn, walker.clients, ...))`. `try_task_coro` (`src/utils.py`) owns the retry/crash semantics — see `.claude/rules/running-and-debugging.md`.

`_init_client_attrs()` is where per-client state gets set up on hook, including `client.combat_config` — this is where the fork's config auto-load (reading `last_combat_config` from `settings.json`) is wired in.
