import asyncio
import traceback

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location, get_wiz_install


async def main():
    handles = get_all_wizard_handles()
    print(f"Handles found: {handles}")
    if not handles:
        print("NO WIZARD101 WINDOW DETECTED")
        return

    override_wiz_install_location(r"C:\ProgramData\KingsIsle Entertainment\Wizard101(IT)")
    print(f"Overridden install path, get_wiz_install() = {get_wiz_install()}")

    handle = handles[0]
    client = Client(handle)
    print(f"Created client for handle {handle}, title={client.title}")

    try:
        await client.activate_hooks()
        print("activate_hooks() OK")
    except Exception:
        print("activate_hooks() FAILED:")
        traceback.print_exc()
        print("Cleaning up (unhooking everything before exit)...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")
        return

    checks = [
        ("zone_name", lambda: client.zone_name()),
        ("body.position", lambda: client.body.position()),
        ("stats.current_hitpoints", lambda: client.stats.current_hitpoints()),
        ("stats.reference_level", lambda: client.stats.reference_level()),
        ("quest_position.position", lambda: client.quest_position.position()),
        ("is_loading", lambda: client.is_loading()),
    ]

    for name, fn in checks:
        try:
            val = await fn()
            print(f"OK   {name} = {val}")
        except Exception as e:
            print(f"FAIL {name}: {type(e).__name__}: {e}")

    try:
        await client.close()
    except Exception:
        pass


asyncio.run(main())
