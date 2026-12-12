# hotel_booking/reservations/versions.py
"""P12c Step 5: version vectors - one counter per machine that changed a special request.

An edit says which version it was based on. Compared counter by counter with the stored version, it
is the same, older, newer, or neither - and "neither" is a clash that no clock may settle.
"""
from __future__ import annotations

from enum import Enum

# This app's own name in a version. The front desk's tablet counts its changes as "B".
MACHINE = "A"


class Comparison(Enum):
    SAME = "same"    # the edit saw exactly what is stored
    OLDER = "older"  # the edit missed a change that is stored: refuse it
    NEWER = "newer"  # the edit saw everything stored, and more
    CLASH = "clash"  # each side has a change the other never saw: keep both


def compare(based_on: dict[str, int], stored: dict[str, int]) -> Comparison:
    """Counter by counter; a machine missing from one side counts as 0 there."""
    machines = set(based_on) | set(stored)
    pairs = [(based_on.get(machine, 0), stored.get(machine, 0)) for machine in machines]
    if all(mine == theirs for mine, theirs in pairs):
        return Comparison.SAME
    if all(mine <= theirs for mine, theirs in pairs):
        return Comparison.OLDER
    if all(mine >= theirs for mine, theirs in pairs):
        return Comparison.NEWER
    return Comparison.CLASH


def advance(based_on: dict[str, int], stored: dict[str, int], machine: str = MACHINE) -> dict[str, int]:
    """The version after this machine accepts an edit: every change either side has seen, plus one."""
    merged = {name: max(based_on.get(name, 0), stored.get(name, 0)) for name in set(based_on) | set(stored)}
    merged[machine] = merged.get(machine, 0) + 1
    return dict(sorted(merged.items()))
