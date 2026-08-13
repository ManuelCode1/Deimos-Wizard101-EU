import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.extensions.wizsprinter import SprintyCombat

sys.path.insert(0, __import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.dirname(__import__("os").path.abspath(__file__)))))
from src.config_combat import StrCombatConfigProvider, default_config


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

        await asyncio.sleep(2)

        if not await client.in_battle():
            print("NOT IN BATTLE")
            return

        config = StrCombatConfigProvider(default_config)
        battle = SprintyCombat(client, config, True)

        members = await battle.get_members()
        print(f"{len(members)} combat members found\n")

        for m in members:
            try:
                is_client = await m.is_client()
                name = await m.name()
            except Exception as e:
                is_client = "?"
                name = f"ERROR: {e}"
            print(f"Member: name={name!r} is_client={is_client}")

            try:
                hp_window = await m.get_health_text_window()
                base = await hp_window.read_base_address()
                raw_rect = await hp_window.window_rectangle()
                scaled_rect = await hp_window.scale_to_client()
                center = scaled_rect.center()
                is_vis = await hp_window.is_visible()
                print(f"  health_window base=0x{base:X} raw_rect={raw_rect} scaled={scaled_rect} click_center={center} is_visible={is_vis}")
            except Exception as e:
                print(f"  get_health_text_window FAILED: {type(e).__name__}: {e}")
            print()

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
