import asyncio

import capstone
import pymem
import pymem.process

from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

HIT_RIP = 0x7FF64CC4FB26


async def main():
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    pid = get_pid_from_handle(handles[0])
    pm = pymem.Pymem()
    pm.open_process_from_id(pid)

    module = pymem.process.module_from_name(pm.process_handle, "WizardGraphicalClient.exe")
    base = module.lpBaseOfDll
    size = module.SizeOfImage
    print(f"Module base=0x{base:X} size=0x{size:X}")
    print(f"HIT_RIP module+0x{HIT_RIP - base:X}")
    print(f"In module range: {base <= HIT_RIP < base + size}")

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)

    window_before = 64
    window_after = 64
    data = pm.read_bytes(HIT_RIP - window_before, window_before + window_after)

    print(f"\n--- disassembly around hit (RIP-{window_before} to RIP+{window_after}) ---")
    for insn in md.disasm(data, HIT_RIP - window_before):
        marker = ""
        if insn.address == HIT_RIP:
            marker = " <== RIP AFTER THE WRITE (breakpoint report point)"
        print(f"  0x{insn.address:X}: {insn.mnemonic} {insn.op_str}{marker}")

    pm.close_process()


asyncio.run(main())
