import asyncio

from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle
from _hw_watchpoint import watch_address, COND_EXECUTE, LEN_1

import pymem

CANDIDATE_ADDR = 0x7FF64CD341BB


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])

    print("Watching for 25s, capturing r13 at the hit point...")
    hits = watch_address(
        pid, CANDIDATE_ADDR, timeout_seconds=25, max_hits=1,
        condition=COND_EXECUTE, length=LEN_1, capture_registers=True,
    )

    if not hits:
        print("no hits")
        return

    tid, rip, regs = hits[0]
    r13 = regs["r13"]
    print(f"r13 = 0x{r13:X}")

    pm = pymem.Pymem()
    pm.open_process_from_id(pid)

    try:
        value_at_d8 = pm.read_longlong(r13 + 0xD8)
        print(f"[r13+0xD8] = 0x{value_at_d8:X}")

        if value_at_d8:
            # peek at what it points to - first 8 bytes are often a vtable ptr
            try:
                vtable = pm.read_longlong(value_at_d8)
                print(f"  -> first qword at that address (possible vtable): 0x{vtable:X}")
            except Exception as e:
                print(f"  -> could not deref further: {e}")
    except Exception as e:
        print(f"read failed: {e}")

    pm.close_process()


asyncio.run(main())
