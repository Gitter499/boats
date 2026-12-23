# Design log

One entry per design iteration: what changed, the evidence, and what we got wrong. Numbers marked *fast model* come from
textbook methods (Savitsky, Michell, B-series); *CFD*, *FEA* and *dynamics* come from the tracks in `engineering/validation/`.

## Iteration 1: first closed baseline

- RoboBoat 1.52 m catamaran, PEP 2.00 m monohull, 0.45 m chine beam, 14° deadrise.
- Both close on mass, volume, thrust and budget with textbook methods only. Not validated.

## Iteration 2: optimizer pass

- **RoboBoat 1.52 → 1.78 m.** Propulsive power down 14%, pitch stiffness up 70% (*fast model*). The 6 ft box allows 1.829 m; the rest is margin for tow eyes.
- **RoboBoat stern widened to 95%** of full beam: more pitch stiffness at no drag cost in the fast model. CFD to check the immersed transom.
- **PEP 2.00 → 2.20 m**, beam 0.43 m, deadrise 17°.
- **PEP mass corrected from 35.5 to 37.7 kg.** Shell mass is now computed from panel area and laminate instead of guessed.
- **PEP drag at 10 m/s** is about 60% bottom friction, 19% appendages, 15% induced, 6% air. The outline of the hull barely matters; trim and running gear do.

### Error found: porpoising limit

The first porpoising limit was read wrongly from Savitsky's chart and was 2-3° too generous, so iteration 2 looked safe with more
than 3° of margin when it really had none (-0.02° at 9.7 m/s). The dynamics track found it. The code now returns the lower of the
digitised Savitsky curves and Celano's 1998 fit, with a regression test against published points.

A sign error in the static-trim solver was found the same way (6-15% error in trim, small effect on both boats). It is now tested
against the exact box-barge solution.

## Iteration 3: in work

- With the correct limit the optimizer moves the PEP hull to a narrower, deeper V (0.34-0.38 m chine, 18-22°) with the centre of gravity about 0.7 m from the transom.
