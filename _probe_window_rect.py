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

        await asyncio.sleep(3)

        # actual game window size, for sanity-checking rect values
        try:
            win_rect = client.window_rectangle
            print(f"Game client window rect (from wizwalker Client): {win_rect}\n")
        except Exception as e:
            print(f"Could not get client window rect: {e}\n")

        ui_scale = await client.render_context.ui_scale()
        print(f"ui_scale = {ui_scale}\n")

        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        print(f"Found {len(spell_windows)} SpellCheckBox window(s)\n")

        for w in spell_windows:
            name = await w.name()
            raw_rect = await w.window_rectangle()
            scaled_rect = await w.scale_to_client()
            center = scaled_rect.center()
            print(f"{name}: raw_window_rectangle={raw_rect}  scaled={scaled_rect}  click_center={center}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
