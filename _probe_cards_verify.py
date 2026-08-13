import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating player, client, root_window hooks...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        print("ready.\n")

        print(">>> BE IN PLANNING PHASE WITH CARDS VISIBLE <<<")
        await asyncio.sleep(5)

        phase = await client.duel.duel_phase()
        print(f"duel_phase={phase}\n")

        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        print(f"Found {len(spell_windows)} SpellCheckBox window(s)\n")

        for w in spell_windows:
            wname = await w.name()
            try:
                gspell = await w.maybe_graphical_spell()
                if gspell is None:
                    print(f"{wname}: no graphical spell (empty slot?)")
                    continue
                spell_name = "?"
                try:
                    tmpl = await gspell.spell_template()
                    spell_name = await tmpl.name() if tmpl else "(no template)"
                except Exception as e:
                    spell_name = f"ERROR: {e}"

                castable = "?"
                try:
                    castable = not await w.maybe_spell_grayed()
                except Exception as e:
                    castable = f"ERROR: {e}"

                print(f"{wname}: name={spell_name!r} castable={castable}")
            except Exception as e:
                print(f"{wname}: FAILED {type(e).__name__}: {e}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
