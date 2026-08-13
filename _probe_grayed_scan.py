import asyncio
import json
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.memory.memory_reader import Primitive


OFFSET_LO = 900
OFFSET_HI = 1300


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    out_path = sys.argv[1] if len(sys.argv) > 1 else "_grayed_scan_out.json"

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating all hooks...")
        await hh.activate_all_hooks(wait_for_ready=True, timeout=15)
        print("ready.\n")

        await asyncio.sleep(2)

        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        named = {}
        for w in spell_windows:
            n = await w.name()
            if n == "PetCard":
                continue
            named[n] = w

        data = {}
        for cardname, w in named.items():
            try:
                spell = await w.maybe_graphical_spell()
                spell_name = "(empty)"
                if spell:
                    tmpl = await spell.spell_template()
                    spell_name = await tmpl.name() if tmpl else "?"
            except Exception:
                spell_name = "?"

            bytes_map = {}
            for off in range(OFFSET_LO, OFFSET_HI):
                try:
                    val = await w.read_value_from_offset(off, Primitive.uint8)
                    bytes_map[str(off)] = val
                except Exception:
                    bytes_map[str(off)] = None

            data[cardname] = {"spell_name": spell_name, "bytes": bytes_map}
            print(f"{cardname}: {spell_name} - captured {len(bytes_map)} bytes")

        with open(out_path, "w") as f:
            json.dump(data, f)
        print(f"\nSaved to {out_path}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
