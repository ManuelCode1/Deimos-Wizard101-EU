import asyncio
import threading
import time

from wizwalker.constants import Keycode, user32, kernel32, WM_KEYDOWN, WM_KEYUP
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

from _hw_watchpoint import watch_address, COND_EXECUTE, LEN_1

CANDIDATE_ADDR = 0x7FF64CD341BB


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    window_handle = handles[0]
    pid = get_pid_from_handle(window_handle)

    def trigger_ui(armed_tids):
        def _later():
            time.sleep(1.0)
            print("Bringing game window to foreground first...")
            user32.SetForegroundWindow(window_handle)
            time.sleep(0.3)
            print("Sending C (character screen) keypress to the game window...")
            user32.SendMessageW(window_handle, WM_KEYDOWN, Keycode.C.value, 0)
            time.sleep(0.15)
            user32.SendMessageW(window_handle, WM_KEYUP, Keycode.C.value, 0)
            time.sleep(1.0)
            print("Closing it again (C toggles)...")
            user32.SendMessageW(window_handle, WM_KEYDOWN, Keycode.C.value, 0)
            time.sleep(0.15)
            user32.SendMessageW(window_handle, WM_KEYUP, Keycode.C.value, 0)

        threading.Thread(target=_later, daemon=True).start()

    print("Watching for 10s while toggling the character screen open/closed...")
    hits = watch_address(
        pid, CANDIDATE_ADDR, timeout_seconds=10, max_hits=10,
        condition=COND_EXECUTE, length=LEN_1, capture_registers=True,
        after_arm=trigger_ui,
    )

    print(f"\nCaptured {len(hits)} hit(s):")
    for tid, rip, regs in hits:
        print(f"  thread={tid} r13=0x{regs['r13']:X}")


asyncio.run(main())
