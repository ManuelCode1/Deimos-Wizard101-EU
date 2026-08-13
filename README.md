## Fork notice

This is a modified fork of [Deimos-Wizard101](https://github.com/Deimos-Wizard101/Deimos-Wizard101)
by Slackaduts and contributors, licensed under GPLv3. Original project:
[Discord](https://discord.gg/59UrPJwYDm) | [Wiki](https://github.com/Deimos-Wizard101/Deimos-Wizard101/wiki)

**What's different in this fork** (modified 2026-08-12/13): after a KingsIsle
client patch broke several hardcoded memory offsets/patterns (not specific
to any one game locale — verified upstream has the same broken patterns),
this fork re-derives and fixes them: hook trampoline allocation, the
movement-teleport and root_window hooks, quest/dialogue text reading, and
a full rewrite of auto-combat card reading and pip-affordability
calculation (auto combat was completely non-functional upstream against
this client revision — it detected fights but never played a single card).
Also fixes two silent crash bugs that could kill the entire auto-quest
loop or the whole application on ordinary, recoverable errors. Full
technical writeup with exact offsets in `SESSION_NOTES_2026-08-12.md`.

As required by the GPLv3 license this is distributed under: this is a
modified version of the original program, and remains licensed under
GPLv3 — see `LICENSE`.

---

# Tutorial
## Instructions
1. Be sure all your clients are logged onto the desired wizard.
2. Run the ```Deimos.exe``` by double clicking it.

## Hotkeys
- Look in ```Deimos-config.ini``` to see what hotkeys are mapped.
- Any change to the config will require a restart of the tool.
- Refer to the discord server's reference channel for proper key names, they are case sensitive.
### Hotkey List
- X Press to all clients (`X` key by default)
- Sync XYZ of all clients (syncs client positions with selected client, `F8` by default)
- Navmap quest TP (selected client, `F7` by default)
- Navmap quest TP for all clients. Which client the teleport obeys varies depending on the scenario. (`F6` by default)
- Toggle speed multiplier (`F5` by default)
- Kill Deimos (`F9` by default)
- Toggle auto combat (`NINE` by default)
- Auto dialogue (`F4` by default)
- Auto questing (`F3` by default)
- Auto sigil (`F2` by default)
- Freecam (`F1` by default)
- TP to freecam position (`Shift + Freecam` Key by default)

## Important
- Don't bug the community or myself for when updates are coming. This is a free tool and will stay that way.
- There's also more advanced features in the GUI that are difficult to explain in writing. Those are intended for more advanced users and/or script developers. No support will be provided on them.
- Additionally, minimal support will be provided on auto questing and auto sigil. This is highly generalized code by design and it is impossible to fix every issue or every circumstance.

## Other
The GUI also has a bot creator and flythrough creator. Information on these systems are in the bots/flythroughs channels of the Deimos discord server, or the [wiki](https://github.org/Deimos-Wizard101/Deimos-Wizard101/wiki).
