"""
Live diagnostic for the "beneficial_charms/beneficial_wards always 0" bug
(found 2026-08-17, documented in MY_BALANCE_DECK_CARDS.md).

Symptom: after casting a blade or ward on self, `self.beneficial_charms` /
`self.beneficial_wards` in combat_config.txt stay stuck at 0 forever. Both
CombatParticipant.hanging_effects() (offset 432) and
public_hanging_effects() (offset 448) read back an empty list every single
time this was checked (18/18 samples, verified via combat_debug.log). Given
the *very same* pattern already found and fixed once this session for
SpellEffects enum values (a small, consistent post-patch drift - e.g.
modify_card_damage reading back as the adjacent modify_card_cloak), the
working theory is these struct offsets also drifted after a patch, and the
"hanging effects" list isn't actually empty - we're just reading 16 (or a
multiple of 16) bytes off from where it now lives.

This script sweeps a range of candidate offsets around the known/broken
ones and dumps whichever ones return a non-empty linked list, so the real
offset can be identified directly instead of guessing again blindly.

Like _probe_blade_effects.py, this does NOT install hooks through Deimos
(that would double-hook the process - see CONTRIBUTING.md). Run this ONLY
while Deimos itself is closed, so it can freely activate its own hooks.

How to use:
  1. Close Deimos (this script can't run alongside it).
  2. Get into combat, and specifically cast at least one blade (self-charm)
     and/or ward (self-ward) on your own character so there is something
     real to find.
  3. Run this script (adjust the install path below if needed) while still
     in that same combat, with the buff(s) actually active on your character.
  4. Look at the output for your own character (marked "IS_CLIENT=True").
     Any offset reporting list length > 0 there is a candidate for the real
     hanging-effects offset - cross-check the dumped effect_type()/
     disposition() values against what you actually cast (a damage-boost
     charm should show disposition=beneficial, target should make sense for
     "on self").
"""
import asyncio
import sys

sys.stdout.reconfigure(encoding="utf-8")

from wizwalker import Client
from wizwalker.combat import CombatHandler
from wizwalker.utils import get_all_wizard_handles, override_wiz_install_location
from wizwalker.memory.memory_objects.spell_effect import DynamicSpellEffect

# Known offsets: hanging_effects=432 (private), public_hanging_effects=448,
# aura_effects=464. Sweep a window around them in 16-byte steps (ptr+size+
# padding is a 16-byte-aligned struct field on this class going by the
# existing spacing) to catch a uniform small drift in either direction.
#
# Updated 2026-08-17 (multi-agent audit of the full CombatParticipant offset
# map): 432/448/464/480/496 are ALL confirmed list-head fields 16 bytes apart
# (496 = shadow_spell_effects, already implemented and working) - so this
# whole block is internally consistent, arguing AGAINST an isolated drift on
# just 432/448 specifically. 480 ("shadow_effects") is commented out/never
# implemented in combat_participant.py and is worth checking FIRST as a real,
# already-known candidate rather than a guess. The biggest unmapped struct
# regions are 354-400 (46 bytes) and a pre-existing 412/420 is_monster
# read/write offset mismatch - if the whole 368-528 sweep at step=16 comes up
# empty, don't conclude "not offset drift": a shift landing outside 16-byte
# alignment (e.g. a 4- or 8-byte field inserted somewhere in one of those
# blind spots) would be silently skipped. Re-run with FINE_SWEEP=True below
# for that case.
FINE_SWEEP = False
CANDIDATE_OFFSETS = list(range(368, 528 + 1, 16))
if FINE_SWEEP:
    CANDIDATE_OFFSETS = list(range(400, 544 + 1, 4))


async def dump_effect(hh, addr: int, index: int):
    eff = DynamicSpellEffect(hh, addr)
    try:
        etype = await eff.effect_type()
    except Exception as e:
        etype = f"<FAILED: {type(e).__name__}: {e}>"
    try:
        disp = await eff.disposition()
    except Exception as e:
        disp = f"<FAILED: {type(e).__name__}: {e}>"
    try:
        param = await eff.effect_param()
    except Exception as e:
        param = f"<FAILED: {type(e).__name__}: {e}>"
    print(f"        [{index}] addr=0x{addr:X} effect_type={etype} disposition={disp} param={param}")


async def probe_member(hh, member):
    is_client = await member.is_client()
    name = await member.name()
    health = await member.health()
    print(f"  --- member: {name!r} IS_CLIENT={is_client} health={health} ---")

    participant = await member.get_participant()
    for offset in CANDIDATE_OFFSETS:
        try:
            addrs = await participant.read_linked_list(offset)
        except Exception as e:
            print(f"    offset {offset}: read FAILED: {type(e).__name__}: {e}")
            continue
        marker = ""
        if offset == 432:
            marker = " (current hanging_effects)"
        elif offset == 448:
            marker = " (current public_hanging_effects)"
        elif offset == 464:
            marker = " (current aura_effects)"
        print(f"    offset {offset}{marker}: list length = {len(addrs)}")
        if len(addrs) > 0:
            for i, addr in enumerate(addrs):
                await dump_effect(hh, addr, i)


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

        print(">>> MUST BE IN COMBAT, ideally with a blade/ward already cast on self <<<")
        await asyncio.sleep(3)

        handler = CombatHandler(client)
        members = await handler.get_members()
        print(f"Found {len(members)} combat member(s)\n")

        for member in members:
            await probe_member(hh, member)
            print()

    finally:
        print("\nCleaning up...")
        try:
            await client.close()
            print("Cleanup OK")
        except Exception as e:
            print(f"Cleanup FAILED: {type(e).__name__}: {e}")


asyncio.run(main())
