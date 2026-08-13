import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.extensions.wizsprinter import SprintyCombat
from wizwalker.memory.memory_reader import Primitive

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))))
from src.config_combat import StrCombatConfigProvider, default_config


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

        config = StrCombatConfigProvider(default_config)
        battle = SprintyCombat(client, config, True)

        member = await battle.get_client_member()
        participant = await member.get_participant()
        part_base = await participant.read_base_address()
        print(f"CombatParticipant base = 0x{part_base:X}")

        pip_count_addr = await participant.read_value_from_offset(152, Primitive.int64)
        print(f"pip_count() pointer (offset 152) = 0x{pip_count_addr:X}\n")

        print("Reading current code's generic_pips (off 80) and power_pips (off 81):")
        g = await hh.read_typed(pip_count_addr + 80, Primitive.uint8)
        p = await hh.read_typed(pip_count_addr + 81, Primitive.uint8)
        print(f"  generic_pips={g} power_pips={p}\n")

        print("Dumping bytes 0-140 at pip_count address:")
        for off in range(0, 140):
            try:
                val = await hh.read_typed(pip_count_addr + off, Primitive.uint8)
            except Exception:
                val = None
            marker = " <-- possible pip count" if val is not None and 0 < val <= 9 else ""
            print(f"  +{off}: {val}{marker}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
