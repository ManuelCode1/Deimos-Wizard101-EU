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
        print("Activating ONLY drops_toggle hook...")
        await hh.activate_drops_toggle_hook(wait_for_ready=False)
        print("drops_toggle hook installed OK")

        if not hh.is_running():
            print("!!! CLIENT PROCESS DIED right after install !!!")
        else:
            print("process still alive after install")

        for i in range(5):
            await asyncio.sleep(1)
            if not hh.is_running():
                print(f"!!! CLIENT PROCESS DIED after {i+1}s wait !!!")
                break
        else:
            print("process still alive after 5s wait")

    except Exception as e:
        print(f"FAILED: {type(e).__name__}: {e}")
    finally:
        print("Cleaning up...")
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
