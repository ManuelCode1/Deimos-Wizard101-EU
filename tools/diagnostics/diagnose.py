"""
One-shot health check for all the hooks/offsets this fork depends on.

IT: Lancialo con Wizard101 aperto e loggato per vedere subito cosa
funziona e cosa no, invece di indovinare da quale probe partire. Utile
soprattutto dopo una nuova patch KingsIsle, per capire rapidamente cosa
si e' rotto stavolta.

EN: Run this with Wizard101 open and logged in to immediately see what
works and what doesn't, instead of guessing which probe to start from.
Most useful right after a new KingsIsle patch, to quickly see what
broke this time.

Usage:
    .venv\\Scripts\\python.exe tools\\diagnostics\\diagnose.py
"""
import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location

# Edit this if you're not on the Italian client.
WIZ_INSTALL_PATH = r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)"


def _ok(msg):
    print(f"  [OK]   {msg}")


def _fail(msg, err=None):
    if err is not None:
        print(f"  [FAIL] {msg}: {type(err).__name__}: {err}")
    else:
        print(f"  [FAIL] {msg}")


async def check_hooks(hh) -> dict:
    print("\n=== Core hooks ===")
    hooks = [
        ("player", hh.activate_player_hook),
        ("quest", hh.activate_quest_hook),
        ("player_stat", hh.activate_player_stat_hook),
        ("client", hh.activate_client_hook),
        ("root_window", hh.activate_root_window_hook),
        ("render_context", hh.activate_render_context_hook),
        ("movement_teleport", hh.activate_movement_teleport_hook),
        ("drops_toggle", hh.activate_drops_toggle_hook),
    ]
    results = {}
    for name, fn in hooks:
        try:
            await fn(wait_for_ready=False)
            _ok(name)
            results[name] = True
        except Exception as e:
            _fail(name, e)
            results[name] = False
    return results


async def check_quest_text(client) -> bool:
    print("\n=== Quest text reading (maybe_text offset) ===")
    try:
        name = await client.quest_position.position()
        _ok(f"quest_position reads a real XYZ: {name}")
    except Exception as e:
        _fail("quest_position", e)
        return False

    try:
        from src.utils import get_quest_name
        text = await get_quest_name(client)
        if text:
            _ok(f"quest text reads non-empty: {text!r}")
            return True
        else:
            _fail("quest text reads EMPTY - if you have an active quest on screen, "
                  "maybe_text()'s offset (window.py) is likely broken again")
            return False
    except Exception as e:
        _fail("get_quest_name", e)
        return False


async def check_combat(client) -> None:
    print("\n=== Combat (only if you're currently in a fight) ===")
    try:
        in_battle = await client.in_battle()
    except Exception as e:
        _fail("in_battle()", e)
        return

    if not in_battle:
        print("  [SKIP] not in combat right now - get into a fight and re-run "
              "this script to check card reading / pip math")
        return

    _ok("in_battle() == True")
    try:
        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        _ok(f"found {len(spell_windows)} SpellCheckBox window(s)")
    except Exception as e:
        _fail("get_windows_with_type(SpellCheckBox)", e)
        return

    for w in spell_windows[:3]:
        try:
            name = await w.name()
            gspell = await w.maybe_graphical_spell()
            if gspell is None:
                _ok(f"{name}: empty slot")
                continue
            tmpl = await gspell.spell_template()
            spell_name = await tmpl.name() if tmpl else "(no template)"
            if spell_name and spell_name.isprintable():
                _ok(f"{name}: reads a real spell name -> {spell_name!r}")
            else:
                _fail(f"{name}: maybe_graphical_spell() offset is likely broken "
                      "(garbage/empty name)")
        except Exception as e:
            _fail(f"{w!r} card read", e)


async def main():
    override_wiz_install_location(WIZ_INSTALL_PATH)
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED - is the game open and logged in?")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        hook_results = await check_hooks(hh)
        await asyncio.sleep(1)

        if hook_results.get("quest") and hook_results.get("root_window"):
            await check_quest_text(client)
        else:
            print("\n=== Quest text reading ===")
            print("  [SKIP] quest/root_window hooks aren't up, can't test this")

        if hook_results.get("root_window") and hook_results.get("client"):
            await check_combat(client)
        else:
            print("\n=== Combat ===")
            print("  [SKIP] root_window/client hooks aren't up, can't test this")

        print("\n=== Summary ===")
        ok = sum(1 for v in hook_results.values() if v)
        print(f"{ok}/{len(hook_results)} core hooks OK")
        if ok < len(hook_results):
            print("Some hooks failed. If this is right after opening the game, "
                  "try restarting Wizard101 once - if it's still broken after "
                  "that, a KingsIsle patch likely shifted something again. See "
                  "SESSION_NOTES_2026-08-12.md for the methodology used to "
                  "re-derive broken offsets/patterns.")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
