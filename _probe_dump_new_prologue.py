import asyncio

import pymem
import pymem.process

from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

FUNC_START = 0x7FF64CC4FAF0


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])
    pm = pymem.Pymem()
    pm.open_process_from_id(pid)

    data = pm.read_bytes(FUNC_START, 40)
    print(" ".join(f"{b:02X}" for b in data))

    pm.close_process()


asyncio.run(main())
