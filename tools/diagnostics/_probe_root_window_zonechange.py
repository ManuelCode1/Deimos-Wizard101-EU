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
        print("Activating root_window hook (no wait)...")
        await hh.activate_root_window_hook(wait_for_ready=False)
        print("installed.")

        addr = hh._base_addrs["current_root_window"]
        print(f"export slot address: 0x{addr:X}")
        print("\n>>> CHANGE ZONE NOW (go through a door / use a spiral door / recall) <<<")
        print("Polling for 30 seconds...")

        for i in range(30):
            await asyncio.sleep(1)
            if not hh.is_running():
                print(f"!!! CLIENT DIED at t={i+1}s !!!")
                return
            try:
                value = await hh.read_typed(addr, Primitive.int64)
                if value != 0:
                    print(f"t={i+1}s: value=0x{value:X}  >>> POPULATED! <<<")
                    break
                elif i % 5 == 4:
                    print(f"t={i+1}s: still 0")
            except Exception as e:
                print(f"t={i+1}s: read error {type(e).__name__}: {e}")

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
