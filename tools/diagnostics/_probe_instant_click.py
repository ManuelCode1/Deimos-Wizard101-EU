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
        card1 = None
        for w in spell_windows:
            if await w.name() == "Card1":
                card1 = w
                break

        if card1 is None:
            print("Card1 not found - are you in combat with cards visible?")
            return

        print("Using client.mouse_handler.click_window(card1) - EXACT same call CombatCard.cast() uses")
        print("(zero hold duration, no manual delay), via the managed 'async with' context...\n")

        async with client.mouse_handler:
            await client.mouse_handler.click_window(card1)

        print("Click sent (instant, zero duration). Waiting 5 seconds - check if the card got played.")
        await asyncio.sleep(5)

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
