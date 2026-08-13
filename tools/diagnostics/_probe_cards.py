import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.memory.memory_objects.spell import DynamicGraphicalSpell
from wizwalker.memory.memory_objects.spell_template import DynamicSpellTemplate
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
        print("Activating player, client, root_window hooks...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        print("ready.\n")

        print(">>> GET INTO COMBAT / PLANNING PHASE NOW <<<")
        print("Waiting 15s before checking cards...")
        await asyncio.sleep(15)

        in_battle = await client.in_battle()
        print(f"in_battle={in_battle}")

        try:
            phase = await client.duel.duel_phase()
            print(f"duel_phase={phase}")
        except Exception as e:
            print(f"duel_phase error: {e}")

        print("\nSearching for SpellCheckBox windows...")
        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        print(f"Found {len(spell_windows)} SpellCheckBox window(s)")

        for i, w in enumerate(spell_windows[:10]):
            try:
                name = await w.name()
            except Exception as e:
                name = f"ERROR: {e}"
            print(f"  [{i}] name={name!r}")

        from wizwalker.memory.memory_reader import Primitive
        import pymem.process as pymem_process

        module = pymem_process.module_from_name(hh.process.process_handle, "WizardGraphicalClient.exe")
        mod_base, mod_size = module.lpBaseOfDll, module.SizeOfImage

        def looks_like_module_ptr(addr):
            return mod_base <= addr < mod_base + mod_size

        def looks_like_heap_ptr(addr):
            return 0x10000 < addr < 0x7FFFFFFFFFFF and not looks_like_module_ptr(addr)

        async def try_read_name_chain(gspell_addr, label):
            """Given a candidate GraphicalSpell address, walk the real
            Spell -> SpellTemplate -> name() chain and report what comes out."""
            try:
                gspell = DynamicGraphicalSpell(hh, gspell_addr)
                template_addr = await hh.read_typed(gspell_addr + 120, Primitive.int64)
            except Exception as e:
                print(f"    [{label}] spell_template ptr read FAILED: {e}")
                return False

            if template_addr == 0:
                print(f"    [{label}] spell_template ptr = NULL")
                return False
            if not looks_like_heap_ptr(template_addr):
                print(f"    [{label}] spell_template ptr = 0x{template_addr:X} (not heap-like)")
                return False

            print(f"    [{label}] spell_template ptr = 0x{template_addr:X} (plausible heap ptr)")
            try:
                tmpl = DynamicSpellTemplate(hh, template_addr)
                spell_name = await tmpl.name()
                display_code = await tmpl.display_name()
                type_name = await tmpl.type_name()
                print(f"    [{label}]   name={spell_name!r} display_code={display_code!r} type_name={type_name!r}")
                if spell_name and spell_name.isprintable() and len(spell_name) < 64:
                    print(f"    [{label}]   *** LOOKS VALID *** offset produced a readable spell name")
                    return True
            except Exception as e:
                print(f"    [{label}]   name/display/type read FAILED: {type(e).__name__}: {e}")
            return False

        found_good_offset = None

        for w in spell_windows:
            wname = await w.name()
            if wname not in ("Card1", "Card2", "Card3"):
                continue

            base = await w.read_base_address()
            print(f"\n=== {wname} window base = 0x{base:X} ===")

            try:
                old_addr = await w.read_value_from_offset(1104, Primitive.int64)
                print(f"  offset 1104 (current code) = 0x{old_addr:X} (module ptr: {looks_like_module_ptr(old_addr)})")
            except Exception as e:
                print(f"  offset 1104 read FAILED: {e}")

            # Prime suspect: struct shifted by -128, same as maybe_text (712 -> 584)
            print("  Testing offset 976 (1104 - 128, matching the maybe_text shift)...")
            try:
                val = await w.read_value_from_offset(976, Primitive.int64)
                print(f"  offset 976 = 0x{val:X} (module ptr: {looks_like_module_ptr(val)}, heap-like: {looks_like_heap_ptr(val)})")
                if looks_like_heap_ptr(val):
                    ok = await try_read_name_chain(val, "off=976")
                    if ok and found_good_offset is None:
                        found_good_offset = 976
            except Exception as e:
                print(f"  offset 976 read FAILED: {e}")

            print("  Scanning offsets 880-1250 (step 8) for plausible GraphicalSpell pointers...")
            for off in range(880, 1250, 8):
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
                # first_qword looks like a vtable pointer -> plausible object header
                print(f"    offset {off}: 0x{val:X} -> [0]=0x{first_qword:X} (vtable-like) <-- CANDIDATE")
                ok = await try_read_name_chain(val, f"off={off}")
                if ok and found_good_offset is None:
                    found_good_offset = off

            if found_good_offset is not None:
                print(f"\n*** FOUND WORKING OFFSET: {found_good_offset} — confirmed via {wname} ***")
                break

        if found_good_offset is None:
            print("\nNo offset produced a confirmed readable spell name across tested cards.")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
