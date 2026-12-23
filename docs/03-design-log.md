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

## Iteration 3: narrower deep V (rejected)

- With the correct limit the optimizer moved the PEP hull to a 0.37 m chine beam, 20° deadrise, 35.8 kg, centre of gravity 0.72 m from the transom.
- It passed the published porpoising limits by 0.5°, but the nonlinear time-domain model (*dynamics*) porpoised from about 9.5 m/s.
- Propeller torque heeled it about 10° at 10 m/s, and a full-rudder step reached 54° of roll with the weight 20 mm off centre.
- Flooded, the bow foam left it hanging 80° bow-up with only 1.21 times its weight in buoyancy.

## Iteration 4: current

- PEP chine beam 0.42 m, deadrise 20°, centre of gravity 0.70 m from the transom. Static GM about 0.19 m against a 0.16 m minimum set by the turning study.
- Adjustable transom tabs, 0-4°. One degree does the work of moving the payload about 60 mm.
- Weight sits 6 mm to starboard to counter propeller torque.
- Foam moved from the bow to both sides, full length.

### Error found: port and starboard were swapped in CAD

The CAD frame is right-handed with x forward and z up, so +y is port. We had labelled it starboard. Harmless on a symmetric hull, but
it would have put the torque-balancing weight on the wrong side. Names, comments and layouts are corrected. The software keeps the
usual north-east-down convention (y to starboard) and never reads CAD coordinates.
