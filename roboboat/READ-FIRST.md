# Read first: this RoboBoat version has known errors

**Do not build or wire from these drawings yet.** On 23 December 2026 a review found the errors below. The corrected drawings, wiring and
manual are finished, but they are not in the repository: saving them needs the owner's approval. This page goes away with that change.

## Safety

| In this version | Correct |
|---|---|
| The bench test of the kill board cannot work, and a dead board would pass it | Prove first that the circuit is live, then press the button and see it go dead |
| Battery packs may be plugged in on land with propellers free | Packs stay unplugged until the boat is in the water and hands are clear |
| No warning that the second pack plug is live when only one pack is unplugged | Always unplug both |
| Current sensor wires N14 and N15 are swapped, so battery current reads negative | Swap them |
| The "power is on" wire from the kill board to the computer (G16, KILL_OK) has no ground wire beside it | Signal on pin 11, new ground wire G22 to pin 9 |

## Parts

| In this version | Correct |
|---|---|
| Thruster pylon as a thin foil: cracks from fatigue (factor 1.1, 2 needed) | Stronger pylon with a square base |
| Water nozzle position from an early sketch | x 0.68 m, y -0.10 m, z 0.352 m |
| Ball ramp drawn as part of the boat | Optional. The task it served was dropped |
| Tow harness slips when one leg takes the whole load (2.9, 3 needed) | Third bracket |
| Building the hand-held remote is not described | Added to the manual |

The hull shape, frame, thruster positions and software are not affected.
