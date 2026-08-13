import asyncio

from wizwalker import Client
from wizwalker.memory.memory_reader import Primitive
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
        print("Activating ONLY root_window hook...")
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=8)
        print("root_window hook installed OK")

        addr = hh._base_addrs["current_root_window"]
        value = await hh.read_typed(addr, Primitive.int64)
        print(f"current_root_window pointer value: 0x{value:X}")

        if not hh.is_running():
            print("!!! CLIENT PROCESS DIED after read !!!")
        else:
            print("process still alive after read")

        await asyncio.sleep(2)
        if not hh.is_running():
            print("!!! CLIENT PROCESS DIED after 2s wait !!!")
        else:
            print("process still alive after 2s wait")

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
