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
        print("Activating all hooks...")
        await hh.activate_all_hooks(wait_for_ready=True, timeout=15)
        print("ready.\n")

        await asyncio.sleep(2)

        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        # order right-to-left like the real deck (Card1..Card7 as shown, skip PetCard)
        named = {}
        for w in spell_windows:
            n = await w.name()
            named[n] = w

        from wizwalker.memory.memory_reader import Primitive

        print("Card | code says grayed(offset 1208) | raw byte at 1208")
        for cardname in ["Card1", "Card2", "Card3", "Card4", "Card5", "Card6", "Card7"]:
            w = named.get(cardname)
            if w is None:
                continue
            try:
                spell = await w.maybe_graphical_spell()
                spell_name = "(empty slot)"
                if spell:
                    tmpl = await spell.spell_template()
                    spell_name = await tmpl.name() if tmpl else "?"
            except Exception:
                spell_name = "?"

            try:
                grayed = await w.maybe_spell_grayed()
            except Exception as e:
                grayed = f"ERROR: {e}"

            print(f"  {cardname} ({spell_name}): grayed={grayed}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
