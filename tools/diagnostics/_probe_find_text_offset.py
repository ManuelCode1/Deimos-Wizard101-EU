import asyncio
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from wizwalker import Client
from wizwalker.memory.memory_reader import Primitive
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from src.utils import get_window_from_path
from src.paths import quest_name_path


async def main():
    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    handles = get_all_wizard_handles()
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    client = Client(handles[0])
    hh = client.hook_handler

    try:
        print("Activating hooks...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        await hh.activate_root_window_hook(wait_for_ready=True, timeout=15)
        print("ready.\n")

        quest_window = await get_window_from_path(client.root_window, quest_name_path)
        if not quest_window:
            print("Could not find quest window via path at all!")
            return

        base = await quest_window.read_base_address()
        type_name = await quest_window.maybe_read_type_name()
        print(f"quest window base=0x{base:X} type_name={type_name!r}")

        # scan a range of candidate offsets for a {ptr@0, len@+16} pair that
        # decodes to plausible printable UTF-16LE text
        found_any = False
        for candidate_offset in range(400, 1000, 4):
            try:
                addr = base + candidate_offset
                ptr = await hh.read_typed(addr, Primitive.int64)
                length = await hh.read_typed(addr + 16, Primitive.int32)
            except Exception:
                continue

            if not (0x10000 < ptr < 0x7FFFFFFFFFFF):
                continue
            if not (0 < length < 300):
                continue

            try:
                raw = await hh.read_bytes(ptr, length * 2)
                text = raw.decode("utf-16-le", errors="strict")
            except Exception:
                continue

            if text and all(c.isprintable() or c.isspace() for c in text) and any(c.isalpha() for c in text):
                found_any = True
                print(f"  CANDIDATE offset={candidate_offset} (0x{candidate_offset:X})  len={length}  text={text!r}")

        if not found_any:
            print("No plausible text found in the scanned offset range (400-1000).")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
