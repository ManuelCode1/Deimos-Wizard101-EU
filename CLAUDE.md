# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## What this is

A memory-hacking automation tool for Wizard101 (auto-quest, auto-combat, auto-sigil, multi-account "vault") built on Windows process-memory reads/hooks (`pymem`). This fork re-derives hardcoded memory offsets/patterns after KingsIsle client patches broke the upstream project — see `SESSION_NOTES_2026-08-12.md` for the full technical writeup of the last round of fixes, and `ROADMAP.md` for known open issues.

There is no traditional build/lint/test suite — this codebase is verified empirically against the live running game. See `.claude/rules/running-and-debugging.md`.

## Detailed rules

- **`.claude/rules/running-and-debugging.md`** — launch command, why `Deimos.exe`/system Python don't work, closing/restarting correctly, `try_task_coro` retry-vs-crash semantics, known-unresolved navigation stall.
- **`.claude/rules/architecture.md`** — the three code layers (`libs/wizwalker` → `libs/wizsprinter` → `src/`/`Deimos.py`) and where each concern lives.
- **`.claude/rules/combat-config-dsl.md`** — the auto-combat priority-list syntax, the single-physical-line requirement, the three files that must stay in sync for a config change to actually apply, and the `mod_damage`/cloak-enchant matching gotcha.
- **`.claude/rules/il-direttore-boss-mechanics.md`** — reference case for scripted quiz-card bosses (exclude from generic matching, add literal-name priorities for known-correct answers) — reuse the pattern for similar bosses.
- **`.claude/rules/offset-patching.md`** — condensed methodology for re-deriving a broken memory offset/pattern after a KingsIsle patch (full version in `CONTRIBUTING.md`).

## Quick start

```
DEIMOS_COMBAT_DEBUG=1 PYTHONUNBUFFERED=1 ".venv/Scripts/python.exe" Deimos.py
```

Never `python Deimos.py` directly, never `Deimos.exe`, never force-kill — details in `.claude/rules/running-and-debugging.md`.
