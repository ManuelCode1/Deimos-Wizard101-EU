import asyncio
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from src.utils import is_free, is_visible_by_path
from src.paths import advance_dialog_path


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating player, client, root_window hooks...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        print("ready.\n")

        for i in range(8):
            loading = await client.is_loading()
            battle = await client.in_battle()
            dialog_visible = await is_visible_by_path(client, advance_dialog_path)
            free = await is_free(client)
            pos = await client.body.position()

            print(f"t={i}s  is_loading={loading}  in_battle={battle}  advance_dialog_visible={dialog_visible}  is_free={free}  pos={pos}")

            if not hh.is_running():
                print("!!! CLIENT DIED !!!")
                return

            await asyncio.sleep(2)

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
