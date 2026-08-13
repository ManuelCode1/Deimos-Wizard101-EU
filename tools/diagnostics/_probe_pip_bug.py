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

        normal = await member.normal_pips()
        power = await member.power_pips()
        shadow = await member.shadow_pips()
        print(f"CombatParticipant base = 0x{part_base:X}")
        print(f"My pips via current code: normal={normal} power={power} shadow={shadow} total={normal+power}\n")

        pip_count_addr = await participant.read_value_from_offset(152, Primitive.int64)
        print(f"pip_count pointer = 0x{pip_count_addr:X}")
        print("Raw bytes 70-95 at pip_count address:")
        for off in range(70, 95):
            val = await hh.read_typed(pip_count_addr + off, Primitive.uint8)
            print(f"  +{off}: {val}")

        print("\n--- Cards ---")
        cards = await battle.get_cards()
        for c in cards:
            name = await c.name()
            castable = await c.is_castable()
            gspell = await c.get_graphical_spell()
            pip_cost_obj = await gspell.pip_cost()
            rank = await pip_cost_obj.spell_rank() if pip_cost_obj else None
            print(f"  {name}: is_castable={castable} pip_rank={rank}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
