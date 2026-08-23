"""
One-off diagnostic: DanceGameMovesHook's pattern (rb"\x48\x8B\xF8\x48\x39\x70\x10")
started raising PatternFailed (2026-08-21) - the 7-byte literal sequence no
longer exists anywhere in WizardGraphicalClient.exe. Before reaching for a
hardware-breakpoint session (which needs live gameplay to seed a known
address), try the cheaper step from .claude/rules/offset-patching.md: a
fuzzy scan tolerating a handful of differing bytes, on the theory that a
recompile shifted a register allocation (changing 1-2 bytes) rather than
restructuring the function entirely.

Read-only - never writes to the game process.
"""
import asyncio
import itertools

import pymem
import pymem.process

from wizwalker.memory.memory_reader import MemoryReader
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle
from wizwalker.errors import PatternFailed, PatternMultipleResults

ORIGINAL_PATTERN = bytes([0x48, 0x8B, 0xF8, 0x48, 0x39, 0x70, 0x10])
MODULE = "WizardGraphicalClient.exe"


def _with_wildcards(pattern: bytes, positions: tuple) -> bytes:
    out = bytearray(pattern)
    parts = []
    i = 0
    while i < len(pattern):
        if i in positions:
            parts.append(b".")
        else:
            parts.append(bytes([pattern[i]]))
        i += 1
    return b"".join(parts)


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

    print(f"Original pattern: {ORIGINAL_PATTERN.hex(' ')}")

    try:
        addr = await reader.pattern_scan(ORIGINAL_PATTERN, module=MODULE)
        print(f"Original pattern actually matched at 0x{addr:X} (unexpected - re-check the crash)")
        pm.close_process()
        return
    except PatternFailed:
        print("Confirmed: original pattern has zero matches.")
    except PatternMultipleResults as e:
        print(f"Original pattern has MULTIPLE matches: {e}")

    for wildcard_count in (1, 2, 3):
        print(f"\n--- trying {wildcard_count}-byte wildcard variants ---")
        found_any = False
        for positions in itertools.combinations(range(len(ORIGINAL_PATTERN)), wildcard_count):
            fuzzy = _with_wildcards(ORIGINAL_PATTERN, positions)
            try:
                addrs = await reader.pattern_scan(fuzzy, module=MODULE, return_multiple=True)
            except PatternFailed:
                continue

            for addr in addrs:
                found_any = True
                # read some context around the match for manual inspection
                ctx = await reader.read_bytes(addr - 8, 32)
                print(f"  wildcard_positions={positions} pattern={fuzzy} -> addr=0x{addr:X}")
                print(f"    context (addr-8 .. addr+24): {ctx.hex(' ')}")

        if found_any:
            print(f"\nFound candidate(s) at wildcard_count={wildcard_count}. Stopping here - inspect above.")
            break
    else:
        print("\nNo matches found even with 3-byte wildcards. Function was likely restructured, "
              "not just recompiled - next step is the hardware-breakpoint session.")

    pm.close_process()


asyncio.run(main())
