import asyncio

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
        print("Activating player + client hooks first...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        print("player + client hooks OK")

        print("Activating movement_teleport hook (this exercises prehook()'s extra 2 patterns too)...")
        await hh.activate_movement_teleport_hook(wait_for_ready=False)
        print("movement_teleport hook installed OK - no crash on install")

        if not hh.is_running():
            print("!!! CLIENT DIED right after install !!!")
        else:
            print("process still alive after install")

        print("\nTrying an actual teleport to current position + tiny offset...")
        pos = await client.body.position()
        print(f"current position: {pos}")

        from wizwalker import XYZ
        target = XYZ(pos.x + 50, pos.y, pos.z)
        await client.teleport(target)
        print("teleport() call completed without exception")

        await asyncio.sleep(1)
        if not hh.is_running():
            print("!!! CLIENT DIED after teleport !!!")
        else:
            new_pos = await client.body.position()
            print(f"position after teleport: {new_pos}")
            print("process still alive after teleport")

    except Exception as e:
        print(f"FAILED: {type(e).__name__}: {e}")
    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")

        if hh.is_running():
            print("Client alive after cleanup.")
        else:
            print("!!! Client dead after cleanup !!!")


asyncio.run(main())
