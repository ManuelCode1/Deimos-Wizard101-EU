# Combat config DSL

Full grammar reference: `libs/wizsprinter/wizwalker/extensions/wizsprinter/combat_backends/CONDITIONS.md`. This file covers the parts that bite in practice.

## Single physical line

Auto-combat priorities are `|`-separated and evaluated **left to right every round** — first one that successfully casts wins the round:

```
?(self.health < 30%) any<heal> @ self | any<blade> @ self | pass
```

The whole config **must stay on one physical line**. The engine assigns physical lines to rounds by index/modulo — a config split across multiple lines only evaluates one alternative per round instead of the full priority list every round, which silently breaks everything after round 1.

## Config persistence across restarts

The GUI's Combat tab does not persist by itself. This fork auto-loads the last config the user applied (clicked "Imposta stili di gioco"), via `last_combat_config` in `%APPDATA%\Deimos\settings.json`.

**When changing combat logic, keep three places in sync:**
1. `combat_config.txt` (repo)
2. `examples/combat_config_balance_example.txt` (repo, same content — kept byte-identical by convention)
3. `last_combat_config` inside `%APPDATA%\Deimos\settings.json` (local, not versioned — this is what Deimos actually reads at startup)

Forgetting #3 means a restart silently keeps running the *old* logic even though the repo files are correct — this has caused real confusion mid-debugging-session (looks like "the fix didn't work" when actually the fix was never loaded).

Also note: even with all three in sync, a config change only takes effect for a *new* fight — `SprintyCombat` snapshots the config once per combat entry, so editing files mid-fight (even after a restart before this fight started) does nothing until the current fight ends.

## Enchant matching gotcha: `mod_damage` also matches "cloak" enchants

`is_req_satisfied()` in `sprinty_combat.py`, case `SpellType.type_mod_damage`, accepts both `SpellEffects.modify_card_damage` **and** `SpellEffects.modify_card_cloak` — a deliberate workaround for a memory-read offset issue where genuine damage-boost enchant cards read back as `modify_card_cloak` instead of `modify_card_damage`. Practical effect: `any<mod_damage>` also matches cards like "Epic" (a stealth/cloak enchant, not a damage one). If you want a spell to be castable *with* an available cloak-type enchant (e.g. Judgement + Epic), give it an explicit `[any<mod_damage>]` enchant slot — without one, the bot never even tries to pair an enchant, it just casts the base spell.

## Excluding scripted/quiz cards from generic matching

Some encounters temporarily replace the hand with scripted cards that read as generic `type_damage`/`type_aoe` effects but are actually multiple-choice answers (see `.claude/rules/il-direttore-boss-mechanics.md`). Generic priorities like `any<damage>` will happily "match" any of them and pick one blind. Fix pattern: add an early-return name check at the top of `does_card_contain_reqs()` (see the Attendance/Homework/PopQuiz/Lecture-Snack-Break exclusion block already there) so the only way to play those cards is a literal-name priority (`"exact card name" @ target`) — this forces the choice to be either deterministic (when a correct-answer rule is known) or a no-op fallthrough (when it isn't, avoiding a gamble).

## Research real game mechanics before adding a strategy priority — don't guess

Every priority added to this config is a claim about how the game actually works or what's tactically correct. Guessing wrong ships confidently-wrong behavior with no error to catch it — the DSL just silently does the wrong (but plausible-looking) thing.

Concrete miss (2026-08-18): assumed "Reshuffle" would refresh a hand stuck with useless cards, added `"Reshuffle" @ self` as a fallback priority. A web search (only done after the user pushed back — should have been done first) showed Reshuffle actually shuffles the *discard pile* back into the *deck*, not the hand — it costs 4 pips and exists to avoid decking out in long fights, not to cycle a bad hand. The card the user actually wanted was already in the config: `discard @ spell(...)`, which does draw a fresh card. The Reshuffle line was reverted.

Before adding or changing a *strategic* priority (not a mechanical bugfix like a broken regex or path), search for how the mechanic actually works and what the community/game wiki says is correct play for the situation — e.g. wiki.wizard101central.com, the official forums, Final Bastion guides. Cite what you found. Mechanical fixes (localization strings, parsing bugs, teleport offsets) don't need this — this is specifically about "is this good Balance-school tactical play," which is a factual claim to verify, not something to infer from a plausible-sounding card name.

Second pass on the same feature (2026-08-18, after the user asked for deeper verification): the "finish a weak enemy instead of healing" priority (`?(self.health < 30% && enemy.health <= N) any<damage> @ enemy`) initially reused `1000` as the health threshold, copied from an unrelated existing condition elsewhere in the config, without checking whether `any<damage>` (which matches *any* damage card regardless of pip cost) could actually be relied on to finish 1000 HP. It can't, reliably — Final Bastion's Balance spell-damage numbers show low-pip attacks are far weaker than that: Scarab (1 pip) 65-105, Scorpion (2 pip) 160-200, Locust Swarm (3 pip) 245-305, Loremaster (4 pip) 390-470, Judgement scales at ~100/pip. A 1-pip Scarab could get drawn and picked, doing as little as 65 damage against a "weak" enemy read as 1000 HP — burning the emergency round without healing *or* killing. Lowered to `300`, comfortably inside what even a cheap 2-3 pip attack reliably clears, and consistent with the real triggering case observed live (enemy at 195 HP).

The general lesson: a threshold copied from elsewhere in the config for convenience is still a strategic claim ("this much damage is achievable/safe here") and needs the same verification as a brand-new priority — matching an existing number in the file isn't evidence it's the right number for a *different* condition.
