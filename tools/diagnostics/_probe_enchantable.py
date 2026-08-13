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

        if not await client.in_battle():
            print("NOT IN BATTLE - get into combat with cards visible and rerun.")
            return

        config = StrCombatConfigProvider(default_config)
        battle = SprintyCombat(client, config, True)

        cards = await battle.get_cards()
        print(f"{len(cards)} cards in hand:\n")
        for c in cards:
            name = await c.name()
            try:
                enchanted = await c.is_enchanted()
                enchanted_from_item = await c.is_enchanted_from_item_card()
                treasure = await c.is_treasure_card()
                item = await c.is_item_card()
                cloaked = await c.is_cloaked()
                is_ench = not any((enchanted, enchanted_from_item, treasure, item, cloaked))
                print(f"  {name}: is_enchantable={is_ench}  (enchanted={enchanted} enchanted_from_item={enchanted_from_item} treasure={treasure} item={item} cloaked={cloaked})")
            except Exception as e:
                print(f"  {name}: ERROR {type(e).__name__}: {e}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
