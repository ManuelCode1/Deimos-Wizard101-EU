import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from src.utils import get_window_from_path
from src.paths import quest_name_path


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating full hook chain (player, client, root_window, quest)...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        await hh.activate_quest_hook(wait_for_ready=False)
        print("All 4 hooks installed and ready.")

        print("\nReading quest text via client.root_window (the real use case)...")
        try:
            quest_window = await get_window_from_path(client.root_window, quest_name_path)
            text = await quest_window.maybe_text()
            print(f"Quest text: {text!r}")
        except Exception as e:
            print(f"Quest text read failed (may just mean no active quest shown): {type(e).__name__}: {e}")

        pos = await client.body.position()
        print(f"\nPosition: {pos}")

        if not hh.is_running():
            print("!!! CLIENT DIED !!!")
        else:
            print("process still alive")

    except Exception as e:
        print(f"FAILED: {type(e).__name__}: {e}")
    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")
        print(f"Client alive: {hh.is_running()}")


asyncio.run(main())
