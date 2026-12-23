# Validation plan

No dimension is frozen until its checks below pass. Every check names an independent benchmark, so the tool is proven
before its answer is trusted. Simulation cannot replace the tow, tilt, load and endurance tests listed in the test plan;
each check says which physical test closes it.

## Rules for every analysis

1. It reads `pep/design.yaml`, `roboboat/design.yaml` and the `cad/lines.py` modules. No copied dimensions. One command reruns it after a design change.
2. It reproduces a published or closed-form case first (verification), then runs our boat.
3. It shows mesh, time-step or sample convergence with a stated numerical uncertainty.
4. It states margins against a criterion written down before the run. Failures are reported and fed back into the design.
5. It writes `results.json` in the common format, figures in `figs/`, and a one-page `report.md`.

`results.json`: `{"track": str, "design_hash": str, "checks": [{"id", "boat", "claim", "method", "value", "unit", "criterion", "margin", "pass", "closed_by_test"}], "verification": [{"case", "reference", "computed", "expected", "error_pct", "pass"}], "recommendations": [str], "limits": [str]}`

## Tracks

| Track | Question | Tools | Benchmark | Pass criterion |
|---|---|---|---|---|
| `optimization` | Is this the best shape inside the rules, budget and makerspace limits? | Michell/ITTC, Savitsky, race model, evolutionary multi-objective search | the toolkit's own published-data tests | On the Pareto front; no neighbour more than 2% better at equal cost and risk |
| `cfd` | Resistance, trim, wetted shape, spray, thruster-hull interference | OpenFOAM free-surface RANS | Wigley or similar tank data; Fridsma or Savitsky planing cases | Benchmark within 10%; three-grid uncertainty at most 5%; design margin covers the CFD/empirical gap |
| `seakeeping` | Motions, deck wetness, slam loads, porpoising, turning roll, capsize | Capytaine panel method, planing time-domain model, large-angle hydrostatics | closed-form hemisphere/barge cases, published porpoising limits | No porpoising from 0.8 to 1.2 of design speed; camera pitch within tracker limits; positive righting in the operating range |
| `structure` | Does anything break, buckle, fatigue or resonate? | CalculiX FEA, laminate theory, bolt and bond checks | closed-form beam, plate and modal cases | Factor of safety at least 2.0 on strength, 3.0 on bonds and lifting/towing, no resonance within 20% of shaft or blade rate |
| `propulsion` | Does the propeller, shaft, motor and controller combination give the thrust without cavitating or overheating? | B-series, blade-element/lifting-line, blade FEA, torsional and whirl modes, thermal network | published B-series and an independent propeller code | Thrust margin at least 15%, cavitation margin at least 1.5, winding and controller temperature at least 20 K below limit |
| `electrical` | Fault clearing, precharge, voltage sag, emergency-stop timing, thermal, link budget | ngspice, battery model, thermal network | closed-form RC/RL and data-sheet curves | Fuse clears before wire damage; stop below 1 s with any single failure; case below 60 °C in full sun |
| `flooding` | Does each boat float level enough when flooded, and right itself or stay safe? | Section hydrostatics, foam placement | closed-form box barge | Floats with 1.25 times the flooded weight |
| `tolerance` | Do we still meet targets with student-built errors? | Monte Carlo over mass, CG, alignment, drag, motor and battery spread | - | 90% of builds meet the target |
| `autonomy` | Does the software finish the tasks despite sensor noise, wind and faults? | Closed-loop simulator, ArduRover software-in-the-loop, fault injection | independent physics backends agree | Success rate and no-contact rate reported per task with confidence limits |
