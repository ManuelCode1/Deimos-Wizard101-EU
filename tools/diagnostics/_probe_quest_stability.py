import asyncio
import os
import sys

sys.stdout.reconfigure(encoding="utf-8")
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from src.utils import get_window_from_path, get_quest_name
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
        print("Activating player, client, root_window, quest hooks...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        await hh.activate_quest_hook(wait_for_ready=False)
        print("All hooks ready.\n")

        for i in range(12):
            try:
                quest_xyz = await client.quest_position.position()
            except Exception as e:
                quest_xyz = f"ERROR: {type(e).__name__}: {e}"

            try:
                quest_text_via_util = await get_quest_name(client)
            except Exception as e:
                quest_text_via_util = f"ERROR: {type(e).__name__}: {e}"

            try:
                quest_window = await get_window_from_path(client.root_window, quest_name_path)
                raw_text = await quest_window.maybe_text()
            except Exception as e:
                raw_text = f"ERROR: {type(e).__name__}: {e}"

            pos = await client.body.position()
            zone = await client.zone_name()

            print(f"t={i}s  zone={zone}  player_pos={pos}")
            print(f"       quest_xyz={quest_xyz}")
            print(f"       get_quest_name()={quest_text_via_util!r}")
            print(f"       raw root_window text={raw_text!r}\n")

            if not hh.is_running():
                print("!!! CLIENT DIED !!!")
                return

            await asyncio.sleep(2)

    finally:
        print("Cleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
