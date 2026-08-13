import asyncio

from wizwalker.memory.hooks import MovementTeleportHook
from wizwalker.memory.memory_reader import MemoryReader
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

import pymem
import pymem.process

EXPECTED_ADDR = 0x7FF64CC4FAF0


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])
    pm = pymem.Pymem()
    pm.open_process_from_id(pid)

    class _Reader(MemoryReader):
        pass

    reader = _Reader(pm)

    try:
        addr = await reader.pattern_scan(MovementTeleportHook.pattern, module="WizardGraphicalClient.exe")
        print(f"UNIQUE match at 0x{addr:X}")
        print(f"Matches expected address (0x{EXPECTED_ADDR:X}): {addr == EXPECTED_ADDR}")
    except Exception as e:
        print(f"FAILED: {type(e).__name__}: {e}")

    pm.close_process()


asyncio.run(main())
