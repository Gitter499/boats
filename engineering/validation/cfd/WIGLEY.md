# Wigley hull against tank data (displacement check), 23 Dec 2026

4 m Wigley hull, Froude number 0.316 (1.979 m/s, Reynolds number 6.95e6), fixed attitude, 251k cells (half domain), 4 cores at np 4.
Tank value: total resistance coefficient 5.22e-3 (Kajitani et al. 1983, SRI 4 m model, as quoted in `collect.py`; the source was not re-read
here). On the static wetted area of 2.3805 m2 that is **24.31 N**.

## Results

Averages over one whole start-up wave period (2.5 flow-throughs). A one flow-through average, which `case.json` holds, swings by about 1.7 % with its phase.

| Run | Limits | Flow-throughs | Total drag | Error to tank | Pressure | Friction | Core-hours |
|---|---|---|---|---|---|---|---|
| `wigley_fn0316` | Courant 15, pressure relTol 0.05 / 0.001 | 10.1 | 21.21 N | **-12.8 %** | 8.65 N | 12.57 N | 4.1 (includes about 10 min slowed by mesh checks on the same cores) |
| `wigley_fn0316_co5` | Courant 5, relTol 0 / 0 | 8.0 | 21.16 N | **-13.0 %** | 8.59 N | 12.57 N | 3.2 |

**The settings do not matter here.** Over the same window (5.5 to 8 flow-throughs) both runs give 21.16 N: the difference is 0.03 %, against the limit
of 3 %. The RoboBoat runs therefore use the relaxed limits. The small difference in the table comes from the averaging windows.

`case.json` holds the average over the last flow-through only: 20.99 N (-13.7 %) and 20.87 N (-14.2 %).

## What the difference is

- **It fails the 10 % criterion.** The missing drag is mostly friction, not waves.
- CFD friction is 12.57 N, 16 % below the ITTC-57 line (14.90 N). By distance from the bow, the CFD friction coefficient is 1.5e-3 in the
  first tenth of the hull, where a turbulent flat plate has about 4.6e-3; it is 5 to 7 % above the plate at 0.25 to 0.35 L and 3 to 7 % below
  it from 0.55 to 0.85 L. So the CFD boundary layer starts almost laminar at the bow.
  Tank models normally carry trip studs that make it turbulent from the start (assumed for this model, not checked).
- Pressure drag is 8.65 N, coefficient 1.86e-3. Tank total minus the ITTC line leaves 2.02e-3, which includes the form drag.
- CFD pressure drag plus ITTC friction gives 23.55 N, 3.1 % below the tank. This is a diagnosis, not the CFD result, and no setting was changed because of it.
- Likely causes, not separated: the wall-function mesh is coarse at the bow (3 layers, 10.5 mm in all, y+ 48 to 108), and the incoming flow has very low
  turbulence (1 %, eddy viscosity 2 times molecular).
- **For the RoboBoat:** expect CFD friction to be too low there as well. Compare pressure and friction separately, and prefer differences between hulls
  (stern, interference) to absolute drag.

## Run quality

- Settling: drag swings by 1.7 % around a constant mean with a period of 2.5 flow-throughs. `startup.py` predicts this start-up wave, and an error below
  0.5 % once whole periods are averaged. The 0.4 % stop test cannot trigger while it lasts, so the run was stopped by hand at 10.1 flow-throughs
  (`case.json` says `endTime`; that is not the planned 14).
- `flow.png`: regular diverging and transverse waves, no reflection from the sides or the outlet, no dry patches on the wetted hull.
- The Courant limit did not bind: the time step sat at its other limit, 0.005 flow-throughs. The strict run therefore mainly tests the pressure tolerance, and says
  nothing about cases where the Courant limit does bind.
- The strict run was cut to 8 flow-throughs to save time. Its `case.json` was rebuilt from the raw forces, because the code on the branch changed during the run.
