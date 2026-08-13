import asyncio
import time

from wizwalker.memory.hooks import _suspended_process
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])
    print(f"Suspending all threads of pid {pid} for 1 second (no writes), then resuming...")

    t0 = time.time()
    with _suspended_process(pid) as sp:
        print(f"  suspended {len(sp._handles)} threads")
        time.sleep(1)
    print(f"Resumed after {time.time() - t0:.2f}s total")
    print("If the game is responsive again now, suspend/resume works correctly.")


asyncio.run(main())
