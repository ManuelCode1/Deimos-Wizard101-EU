import asyncio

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

    async def alive():
        return hh.is_running()

    steps = [
        ("player", hh.activate_player_hook, dict(wait_for_ready=True, timeout=5), client.body.position),
        ("player_stat", hh.activate_player_stat_hook, dict(wait_for_ready=True, timeout=5), client.stats.current_hitpoints),
        ("quest", hh.activate_quest_hook, dict(wait_for_ready=False), client.quest_position.position),
        ("client", hh.activate_client_hook, dict(wait_for_ready=True, timeout=5), None),
        ("root_window", hh.activate_root_window_hook, dict(wait_for_ready=True, timeout=5), None),
        ("render_context", hh.activate_render_context_hook, dict(wait_for_ready=True, timeout=5), None),
        ("drops_toggle", hh.activate_drops_toggle_hook, dict(wait_for_ready=False), None),
    ]

    for name, activate_fn, kwargs, read_fn in steps:
        print(f"\n=== {name} ===")
        try:
            await activate_fn(**kwargs)
            print(f"  hook installed OK")
        except Exception as e:
            print(f"  FAILED to hook: {type(e).__name__}: {e}")
            continue

        if read_fn is not None:
            try:
                value = await read_fn()
                print(f"  read value: {value}")
            except Exception as e:
                print(f"  read FAILED: {type(e).__name__}: {e}")

        if not await alive():
            print("  !!! CLIENT PROCESS DIED !!!")
            return

        print("  process still alive, continuing")

    print("\nAll requested hooks tested. Cleaning up...")
    try:
        await client.close()
        print("Cleanup OK")
    except Exception as e:
        print(f"Cleanup FAILED: {type(e).__name__}: {e}")

    if await alive():
        print("Client still alive after cleanup.")
    else:
        print("!!! Client died during cleanup !!!")


asyncio.run(main())
