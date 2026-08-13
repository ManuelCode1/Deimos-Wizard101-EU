import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.extensions.wizsprinter import SprintyCombat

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
        normal = await member.normal_pips()
        power = await member.power_pips()
        shadow = await member.shadow_pips()
        print(f"My pips: normal={normal} power={power} shadow={shadow} (total usable ~ {normal+power})\n")

        cards = await battle.get_cards()
        print(f"{len(cards)} cards in hand:\n")

        for c in cards:
            name = await c.name()
            try:
                castable = not await c._spell_window.maybe_spell_grayed()
            except Exception as e:
                castable = f"ERROR: {e}"

            try:
                gspell = await c.get_graphical_spell()
                pip_cost_obj = await gspell.pip_cost()
                if pip_cost_obj:
                    rank = await pip_cost_obj.spell_rank()
                    is_x = await pip_cost_obj.is_xpip_spell()
                else:
                    rank = None
                    is_x = None
            except Exception as e:
                rank = f"ERROR: {e}"
                is_x = None

            print(f"  {name}: is_castable={castable}  pip_rank={rank}  is_xpip={is_x}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
