import asyncio

import capstone
import pymem
import pymem.process

from wizwalker.memory.hooks import (
    PlayerHook, PlayerStatHook, QuestHook, ClientHook,
    RootWindowHook, RenderContextHook, MovementTeleportHook, DropsToggleHook,
)
from wizwalker.utils import get_all_wizard_handles, get_pid_from_handle

HOOKS = [
    ("player", PlayerHook),
    ("player_stat", PlayerStatHook),
    ("quest", QuestHook),
    ("client", ClientHook),
    ("root_window", RootWindowHook),
    ("render_context", RenderContextHook),
    ("movement_teleport", MovementTeleportHook),
    ("drops_toggle", DropsToggleHook),
]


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

    md = capstone.Cs(capstone.CS_ARCH_X86, capstone.CS_MODE_64)

    from wizwalker.memory.memory_reader import MemoryReader

    class _Reader(MemoryReader):
        pass

    reader = _Reader(pm)

    for name, hook_cls in HOOKS:
        pattern = hook_cls.pattern
        print(f"\n===== {name} ({hook_cls.__name__}) =====")
        print(f"pattern: {pattern}")
        try:
            addr = await reader.pattern_scan(pattern, module="WizardGraphicalClient.exe")
        except Exception as e:
            print(f"  pattern_scan FAILED: {type(e).__name__}: {e}")
            continue

        rva = addr - base
        print(f"  match at 0x{addr:X} (module+0x{rva:X})")

        # read a window around the match and disassemble
        window_before = 32
        window_after = 96
        try:
            data = pm.read_bytes(addr - window_before, window_before + window_after)
        except Exception as e:
            print(f"  read failed: {e}")
            continue

        print(f"  --- disassembly starting {window_before} bytes before match ---")
        count = 0
        for insn in md.disasm(data, addr - window_before):
            marker = " <== MATCH STARTS HERE" if insn.address <= addr < insn.address + insn.size else ""
            if insn.address >= addr - window_before:
                print(f"    0x{insn.address:X}: {insn.mnemonic} {insn.op_str}{marker}")
            count += 1
            if insn.address > addr + 40:
                break

    pm.close_process()


asyncio.run(main())
