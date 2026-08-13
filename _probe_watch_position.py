import asyncio
import time

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle, override_wiz_install_location

from _hw_watchpoint import watch_write


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    handle = handles[0]
    pid = get_pid_from_handle(handle)
    client = Client(handle)
    hh = client.hook_handler

    print("Activating player hook (needed to read body base address)...")
    await hh.activate_player_hook(wait_for_ready=True, timeout=8)

    base_addr = await client.body.read_base_address()
    watch_addr = base_addr + 88  # X float of position (confirmed offset)
    pos_before = await client.body.position()
    print(f"body base=0x{base_addr:X}  watching X position at 0x{watch_addr:X}")
    print(f"Current position: {pos_before}")

    print("Unhooking before the debugger watch (keep the two mechanisms separate)...")
    await client.close()
    print(f"Client alive after unhook: {hh.is_running()}")

    print("\n>>> MOVE YOUR CHARACTER NOW (walk a few steps) <<<")
    print("Watching for 20 seconds...")

    hits = watch_write(pid, watch_addr, timeout_seconds=20, max_hits=8)

    print(f"\nCaptured {len(hits)} hit(s):")
    seen = set()
    for tid, rip in hits:
        if rip not in seen:
            seen.add(rip)
            print(f"  thread={tid}  RIP=0x{rip:X}")

    if not hh.is_running():
        print("!!! Client dead after watch !!!")
        return

    client2 = Client(handle)
    try:
        await client2.hook_handler.activate_player_hook(wait_for_ready=True, timeout=8)
        pos_after = await client2.body.position()
        print(f"\nPosition after: {pos_after}")
    finally:
        await client2.close()
        print(f"Client alive at end: {client2.hook_handler.is_running()}")


asyncio.run(main())
