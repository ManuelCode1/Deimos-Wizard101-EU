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
            print("NOT IN BATTLE")
            return

        config = StrCombatConfigProvider(default_config)
        battle = SprintyCombat(client, config, True)

        cards = await battle.get_cards()
        scorpion = None
        for c in cards:
            if await c.name() == "Scorpion":
                scorpion = c
                break

        if scorpion is None:
            print("Scorpion not in hand right now.")
            return

        members = await battle.get_members()
        enemy = None
        for m in members:
            if not await m.is_client():
                enemy = m
                break

        if enemy is None:
            print("No enemy found.")
            return

        print(f"Casting Scorpion at {await enemy.name()}...")
        card_count_before = len(await battle.get_cards())
        print(f"Cards in hand before: {card_count_before}")

        async with client.mouse_handler:
            await scorpion.cast(enemy, sleep_time=1.0)

        await asyncio.sleep(2)
        card_count_after = len(await battle.get_cards())
        print(f"Cards in hand after: {card_count_after}")
        if card_count_after < card_count_before:
            print(">>> SUCCESS: card left hand, cast worked <<<")
        else:
            print(">>> STUCK: card count unchanged, cast did not register <<<")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
