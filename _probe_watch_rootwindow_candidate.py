import asyncio

from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

from _hw_watchpoint import watch_address, COND_EXECUTE, LEN_1

CANDIDATE_ADDR = 0x7FF64CD341BB  # current (crashing) root_window pattern match


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])

    print(f"Setting EXECUTE watchpoint (read-only, no writes) on 0x{CANDIDATE_ADDR:X}")
    print("Watching for 15 seconds - do whatever you were doing (walk, open a menu, whatever)...")

    hits = watch_address(
        pid, CANDIDATE_ADDR, timeout_seconds=15, max_hits=5,
        condition=COND_EXECUTE, length=LEN_1, capture_registers=True,
    )

    print(f"\nCaptured {len(hits)} hit(s):")
    for tid, rip, regs in hits:
        print(f"  thread={tid} rip=0x{rip:X}")
        for name, val in regs.items():
            print(f"      {name} = 0x{val:X}")
        print()


asyncio.run(main())
