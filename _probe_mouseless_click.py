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

        scaled_rect = await card1.scale_to_client()
        center = scaled_rect.center()
        print(f"Card1 click center = {center}")

        print("\nActivating mouseless cursor hook...")
        await hh.activate_mouseless_cursor_hook()
        print("Activated. Moving mouse to Card1 in 3 seconds - WATCH THE IN-GAME CURSOR.")
        await asyncio.sleep(3)

        await client.mouse_handler.set_mouse_position(*center)
        print(">>> Mouse should now be positioned over Card1. Look at the screen. <<<")
        print("Waiting 5 seconds so you can check if the in-game cursor moved there...")
        await asyncio.sleep(5)

        print("\nNow clicking Card1...")
        await client.mouse_handler.click(*center, sleep_duration=0.1)
        print("Click sent. Waiting 5 seconds - check if the card got played/selected.")
        await asyncio.sleep(5)

        await hh.deactivate_mouseless_cursor_hook()
        print("Mouseless cursor hook deactivated.")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
