"""
Live diagnostic for the "blades never read correctly" bug (2026-08-13).

Symptom: cards like "Balanceblade" / "Dragonblade - Amulet" are real self-buff
damage blades (confirmed via in-game tooltip), but sprinty_combat.py reads
their effect as modify_incoming_armor_piercing@friendly_single instead of
a damage-boosting charm@self. This makes any<blade> match nothing.

This script does NOT install its own hooks (that would risk double-hooking
the process while Deimos already has hooks active - see CONTRIBUTING.md).
Instead it is meant to be run while Deimos itself is closed, so it can
freely activate its own hooks and dump raw data for comparison:
  - the graphical spell instance's own effects vector (Spell.spell_effects(), offset 88)
  - the spell TEMPLATE's effects vector (SpellTemplate.effects(), offset 280)
for both a known-good damage card and the broken blade cards, plus raw
hex bytes of the effect object so a real offset mismatch is visible directly.
"""
import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.memory.memory_objects.spell_effect import DynamicSpellEffect, cast_effect_variant


async def dump_effect(hh, addr: int, label: str):
    eff = DynamicSpellEffect(hh, addr)
    print(f"    {label} addr=0x{addr:X}")
    try:
        raw = await eff.read_bytes(addr, 224)
        print(f"      raw[0:224]= {raw.hex()}")
    except Exception as e:
        print(f"      raw read FAILED: {type(e).__name__}: {e}")

    try:
        tname = await eff.maybe_read_type_name()
        print(f"      type_name()={tname!r}")
    except Exception as e:
        print(f"      type_name() FAILED: {type(e).__name__}: {e}")

    try:
        variant = await cast_effect_variant(eff)
        print(f"      cast_effect_variant -> {type(variant).__name__}")
        eff = variant
    except Exception as e:
        print(f"      cast_effect_variant FAILED: {type(e).__name__}: {e}")

    for fname in ("effect_type", "effect_target", "disposition", "effect_param", "num_rounds"):
        try:
            val = await getattr(eff, fname)()
            print(f"      {fname}() = {val}")
        except Exception as e:
            print(f"      {fname}() FAILED: {type(e).__name__}: {e}")


async def dump_vector(hh, base_obj, offset: int, label: str):
    print(f"  --- {label} (offset {offset}) ---")
    try:
        addrs = await base_obj.read_shared_vector(offset)
    except Exception as e:
        print(f"  read_shared_vector FAILED: {type(e).__name__}: {e}")
        return
    print(f"  element count = {len(addrs)}")
    for i, addr in enumerate(addrs):
        await dump_effect(hh, addr, f"[{i}]")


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

        print(">>> BE IN COMBAT WITH CARDS VISIBLE (Balanceblade / Dragonblade - Amulet in hand) <<<")
        await asyncio.sleep(5)

        spell_windows = await client.root_window.get_windows_with_type("SpellCheckBox")
        print(f"Found {len(spell_windows)} SpellCheckBox window(s)\n")

        for w in spell_windows:
            wname = await w.name()
            gspell = await w.maybe_graphical_spell()
            if gspell is None:
                continue
            tmpl = await gspell.spell_template()
            name = await tmpl.name() if tmpl else "(no template)"

            if name not in ("Balanceblade", "Dragonblade - Amulet", "Loremaster"):
                continue

            print(f"=== {wname}: {name} ===")
            print(f"  graphical_spell base_address = 0x{await gspell.read_base_address():X}")
            if tmpl:
                print(f"  spell_template base_address  = 0x{await tmpl.read_base_address():X}")

            await dump_vector(hh, gspell, 88, "instance Spell.spell_effects()")
            if tmpl:
                await dump_vector(hh, tmpl, 280, "template SpellTemplate.effects()")
            print()

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
