import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.memory.memory_objects.combat_participant import DynamicCombatParticipant
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating all hooks...")
        await hh.activate_all_hooks(wait_for_ready=True, timeout=15)
        print("ready.\n")

        print(">>> BE IN COMBAT (planning phase is fine) <<<")
        await asyncio.sleep(5)

        my_global_id = await client.client_object.global_id_full()
        print(f"my client global_id_full = {my_global_id}\n")

        combatant_windows = await client.root_window.get_windows_with_name("CombatantControl")
        print(f"Found {len(combatant_windows)} CombatantControl window(s)\n")

        from wizwalker.memory.memory_reader import Primitive
        import pymem.process as pymem_process

        module = pymem_process.module_from_name(hh.process.process_handle, "WizardGraphicalClient.exe")
        mod_base, mod_size = module.lpBaseOfDll, module.SizeOfImage

        def looks_like_module_ptr(addr):
            return mod_base <= addr < mod_base + mod_size

        def looks_like_heap_ptr(addr):
            return 0x10000 < addr < 0x7FFFFFFFFFFF and not looks_like_module_ptr(addr)

        for wi, w in enumerate(combatant_windows):
            base = await w.read_base_address()
            print(f"=== CombatantControl[{wi}] base = 0x{base:X} ===")

            try:
                old_addr = await w.read_value_from_offset(1888, Primitive.int64)
                is_heap = looks_like_heap_ptr(old_addr)
                print(f"  offset 1888 (current code) = 0x{old_addr:X} (heap-like: {is_heap})")
                if is_heap:
                    part = DynamicCombatParticipant(hh, old_addr)
                    try:
                        oid = await part.owner_id_full()
                        tid = await part.template_id_full()
                        is_player = await part.is_player()
                        print(f"    -> owner_id_full={oid} template_id_full={tid} is_player={is_player} (matches me: {oid == my_global_id})")
                    except Exception as e:
                        print(f"    -> read FAILED: {type(e).__name__}: {e}")
            except Exception as e:
                print(f"  offset 1888 read FAILED: {e}")

            print("  Scanning offsets 1600-2100 (step 8) for plausible CombatParticipant pointers...")
            for off in range(1600, 2100, 8):
                try:
                    val = await w.read_value_from_offset(off, Primitive.int64)
                except Exception:
                    continue
                if not looks_like_heap_ptr(val):
                    continue
                try:
                    first_qword = await hh.read_typed(val, Primitive.int64)
                except Exception:
                    continue
                if not looks_like_module_ptr(first_qword):
                    continue
                # plausible object (vtable-like header) -> try reading owner_id_full at +112
                try:
                    part = DynamicCombatParticipant(hh, val)
                    oid = await part.owner_id_full()
                    tid = await part.template_id_full()
                    is_player = await part.is_player()
                    match = " <-- MATCHES MY CLIENT" if oid == my_global_id else ""
                    print(f"    offset {off}: 0x{val:X} -> [0]=0x{first_qword:X} owner_id={oid} template_id={tid} is_player={is_player}{match}")
                except Exception as e:
                    print(f"    offset {off}: 0x{val:X} -> [0]=0x{first_qword:X} (read failed: {e})")

            print()

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
