import os
os.environ["DEIMOS_COMBAT_DEBUG"] = "1"

import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.extensions.wizsprinter import SprintyCombat

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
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
        print("Activating all hooks (mirrors Deimos 'Hook' button)...")
        await hh.activate_all_hooks(wait_for_ready=True, timeout=15)
        print("ready.\n")

        print(">>> GET INTO COMBAT NOW <<<")
        print("Waiting for battle...")
        for _ in range(60):
            if await client.in_battle():
                break
            await asyncio.sleep(1)
        else:
            print("Never entered combat within 60s.")
            return

        print("In battle. Running SprintyCombat with the real default config for ONE round...\n")
        config = StrCombatConfigProvider(default_config)
        battle = SprintyCombat(client, config, True)

        try:
            await asyncio.wait_for(battle.handle_combat(), timeout=90)
        except asyncio.TimeoutError:
            print("\n(handle_combat still running after 90s - stopping probe, this is fine, we just wanted to see trace output)")
        except Exception as e:
            print(f"\nhandle_combat raised: {type(e).__name__}: {e}")

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
