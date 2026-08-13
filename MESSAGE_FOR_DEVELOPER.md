Hey! Wanted to share what I've been working on. After a recent KI patch, auto quest completely stopped working for me (client revision `r799379.Wizard_1_590`) — the character would just stand still, no navigation, no dialogue, nothing. Spent a good while debugging it end to end and got everything working again, so figured I'd share the findings since it doesn't look client-specific (upstream master has the same broken patterns).

Started by tracing why hooks weren't installing at all — turned out several memory patterns and offsets shifted after the recompile: the scratch-space allocation for hook trampolines, the movement teleport hook, and the root_window hook were all pointing at the wrong place or crashing the client outright. Fixed those one by one (rebuilt patterns, fixed hardcoded registers, fixed a race condition from patching hot code without suspending threads).

Once hooks were stable, found that quest text/NPC dialogue was reading as permanently empty — turned out to be a shifted offset in the window text-reading code, which explained why the bot would get stuck near quests and dungeons even though positioning worked fine.

After auto quest was fully working again, moved on to auto combat, which detected fights fine but never played a single card. That took the longest — three separate broken offsets in a row (card data, combatant identification, and the pip-affordability check), the last one requiring a full rewrite since the "can this card be cast" flag doesn't seem reliably readable from memory anymore, so I recompute it from pip cost instead now.

While testing extensively, also found two spots where a normal, expected failure (a zone with no nav data, a potion recall that couldn't complete) wasn't being caught and was silently killing the whole auto-quest loop until manually restarted — and one particularly nasty one where a potion-buying failure could kill the entire Deimos process, not just that one task.

Everything's tested live against the real running game, happy to share the actual diffs if useful.
