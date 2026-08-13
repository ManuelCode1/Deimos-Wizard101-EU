import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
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
        print("Activating player, client hooks (needed for duel/combat state)...")
        await hh.activate_player_hook(wait_for_ready=True, timeout=8)
        await hh.activate_client_hook(wait_for_ready=True, timeout=8)
        print("ready.\n")

        print(">>> GET INTO COMBAT NOW <<<")
        print("Watching for 30 seconds...")

        for i in range(30):
            in_battle = await client.in_battle()
            try:
                duel_base = await client.duel.read_base_address()
            except Exception as e:
                duel_base = f"ERROR: {type(e).__name__}: {e}"

            phase = None
            phase_err = None
            if isinstance(duel_base, int) and duel_base != 0:
                try:
                    phase = await client.duel.duel_phase()
                except Exception as e:
                    phase_err = f"{type(e).__name__}: {e}"

            print(f"t={i}s  in_battle={in_battle}  duel_base={duel_base if isinstance(duel_base, str) else hex(duel_base)}  phase={phase}  phase_err={phase_err}")

            if not hh.is_running():
                print("!!! CLIENT DIED !!!")
                return

            await asyncio.sleep(1)

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
