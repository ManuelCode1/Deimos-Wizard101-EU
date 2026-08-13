import asyncio
import traceback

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

    hooks = [
        ("player", hh.activate_player_hook, dict(wait_for_ready=False)),
        ("quest", hh.activate_quest_hook, dict(wait_for_ready=False)),
        ("player_stat", hh.activate_player_stat_hook, dict(wait_for_ready=False)),
        ("client", hh.activate_client_hook, dict(wait_for_ready=False)),
        ("root_window", hh.activate_root_window_hook, dict(wait_for_ready=False)),
        ("render_context", hh.activate_render_context_hook, dict(wait_for_ready=False)),
        ("movement_teleport", hh.activate_movement_teleport_hook, dict(wait_for_ready=False)),
        ("drops_toggle", hh.activate_drops_toggle_hook, dict(wait_for_ready=False)),
    ]

    results = {}
    try:
        for name, fn, kwargs in hooks:
            try:
                await fn(**kwargs)
                print(f"OK   {name}")
                results[name] = True
            except Exception as e:
                print(f"FAIL {name}: {type(e).__name__}: {e}")
                results[name] = False
    finally:
        ok = sum(1 for v in results.values() if v)
        print(f"\n{ok}/{len(results)} hooks activated successfully")
        print("Cleaning up (unhooking everything before exit)...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
