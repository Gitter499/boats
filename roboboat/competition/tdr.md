> **Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.
> **DRAFT for the team to verify and rewrite.** Not submitted. All performance numbers are **simulated or calculated** unless marked MEASURE. Remove this box before use.
> The text fills about **4 of the 6 pages**, references not counted, at 12 point. The rest is for photographs, a drawing and your measured results.
> The boat does not exist yet. Sentences that say "we built" or "we tested" may only be added when they are true.
> Header for every page: *[TEAM: name] | Allegheny | page n*. Format: 6 pages without references and appendix, letter size, margins 0.8 in or more, Times New Roman 12.

# Allegheny: a Small Catamaran Designed to Stop, Hold and Report

[TEAM: names of all authors] | [TEAM: school or organisation line, agreed with the university]

## Abstract

Allegheny is a 1.8 m, 26 kg autonomous catamaran built for RoboBoat 2027 by a first-year team. The 2027 rules removed the thrust test and group the tasks into mission
badges that all rest on three tasks: Safe Passage, Navigate the Marina and Dynamic Response. We therefore designed for control, not speed. Four fixed thrusters in an X layout let
the boat hold a position and move sideways into a slip. One camera, one GNSS receiver and one small computer do the sensing. A kill link with its own radio cuts thruster power by two
independent routes. We chose simple parts so that a small team could finish and test. In simulation, in winds of 3 to 9 m/s, the boat completes single tasks at the Core tier in 94 to 100 % of runs, and all five tasks
in one run in 109 of 120. A simulator we wrote ourselves cannot prove that, so our plan is simple: repeat the easy tasks on real water until they are reliable, then add. On the water the boat has [MEASURE: hours afloat] hours and
[MEASURE: gate runs passed / tried, test T-50].

## I. Competition strategy

**Our goal** for a first year is to deploy safely every day, qualify, and finish the Core tier of the three badge tasks without touching a buoy. We would rather repeat a simple run than fail
a hard one.

**What the rules reward.** Three facts in the 2027 primer [1] shaped the boat. First, the thrust test is gone, so extra power earns nothing. Second, all three mission badges use the same three
tasks at set levels. Third, teams must prove readiness before they may deploy. Reliability is now an entry condition.

**Which tasks, in which order.** We listed what each task needs and counted how many tasks each capability unlocks.

| Capability | Tasks that need it | Cost to us | Decision |
|---|---|---|---|
| Follow a path, circle a buoy, pass on the right side | all five | software | first |
| See red, green, blue and black objects | four | one camera | first |
| RoboCommand messages | all five | shore laptop, link | first: reports work in the 2026 format, orders wait for the 2027 one |
| Hold position, move sideways | Marina, Delivery, Dynamic Response | two more thrusters | second |
| Aimed water jet | Delivery at all tiers, Marina at the top two tiers | pump, one servo | third |
| Ball delivery | Marina, top tier, when the light is blue | release gear | dropped |
| Hydrophones | Sprint, top two tiers | audio input, two sensors | last |
| Second boat | Dynamic Response, top two tiers | a whole boat | no |

The water jet serves five of the six tiers in two tasks. Hydrophones serve one task. This is why we carry a pump and leave the hydrophones to the end.
We tried an open ball ramp in simulation and dropped it: about one ball in five arrived without contact, and half the runs touched the other boat (`software/sim/results/ball.md`).

**Complexity against reliability.** We studied this trade with our simulator [2]. It places buoys at random, adds wind, position error and missed detections, and lets a referee judge
each run. Table I shows the result in 6 m/s wind.

**Table I. Simulated success (100 runs per cell; 120 for the full run, in 3 to 9 m/s)**

| | Core | Advanced | Disruptive |
|---|---|---|---|
| Safe Passage | 99 % | 100 % | 97 % |
| Sprint | 99 % | 100 % | 97 % |
| Navigate the Marina | 98 % | 98 % | 93 % of courses that ask for water, none that ask for a ball |
| Delivery Run (water) | 100 % | 99 % | 96 % |
| Dynamic Response | 99 % | needs two boats | needs two boats |
| **All five in one run** | **91 %** | not run | not run |

These numbers look better than we expect the boat to be. We wrote the simulator and guessed the course sizes, so it tests our logic, not the lake. We use it for two things: to compare versions, and to find
what fails first. In 9 m/s wind docking falls to 94 %, the lowest of the Core tasks. This gave us three rules. (1) At the event we attempt Core first and move up a tier only after seven passes in ten. (2) Safe Passage gets
the most water time, because every badge needs it. (3) We practise docking in wind, and skip it above 8 m/s.

[TEAM: which tiers were attempted in practice, and what changed after the first lake days.]

## II. Design strategy

We worked from requirements to parts. Each rule has an ID, a design answer and a test that proves it. One data file per boat feeds the CAD, the simulator and the parts list, so a change shows up
everywhere.

**A. Hull.** A catamaran gives a wide, steady deck for a camera and cases. We compared many shapes with thin-ship wave theory [3] and a friction line. Going from 1.52 to 1.78 m cut the power needed by 14 %
and raised pitch stiffness by 70 %, and still fits the 6 ft box. Drag at 2 m/s is about 13 N, so hull resistance does not size the thrusters. A flow simulation gave 10.8 N for a slightly lighter boat. It also showed that lifting the wide sterns clear of the water would cost 12 % more, so they stay in. The hulls are solid foam under glass. They cannot
flood: calculated buoyancy is 3.5 times the boat's weight. The calculated mass is 25.0 kg, 25.7 with every printed part; the built boat weighs [MEASURE: mass, test T-20].

**B. Thrusters: sized by wind.** The boat must hold still in the marina. In a steady 8 m/s side wind the force on the boat is

F = ½ ρ C A V² = ½ × 1.225 × 1.1 × 0.45 × 8² = 19 N.

Gusts and the turning moment add to this. Two thrusters at the stern cannot push sideways, so we use four, each turned 30 degrees. Together they give about 75 N ahead and 42 N sideways
after we cut the seller's thrust figures by a fifth. The busiest thruster then works at 71 % in 8 m/s wind with gusts (Fig. 1). That just misses our own limit of 70 %. With one thruster
dead, the boat can still hold its bow to the wind but not every heading. We accepted this: larger thrusters cost mass and money, and above 8 m/s we skip docking. Measured pull is
[MEASURE: bollard pull, test T-31].

![Thrusters](../../engineering/validation/propulsion/figs/roboboat_thrusters.png)

*Fig. 1. Calculated thrust and wind holding. Left: seller's data. Right: load on the busiest thruster against wind direction, with four thrusters and with one failed.*

**C. Stopping: our main original design.** The rule asks for power to be removed, not just a zero command [4]. We designed one board that stops the boat by two routes (Fig. 2).

1. *Contactor.* Its coil current passes through the red button and two transistors in series. The transistors stay on only while the radio receiver's program keeps sending a square wave. A crashed
program sends a steady level, so the contactor opens.
2. *Throttle gate.* The motor signals pass a chip that needs the receiver and a second contact in the red button. If the contactor welds shut, the thrusters still stop.

The handheld sends a signal many times a second on its own 915 MHz radio. After 0.75 s of silence the boat stops, and only a person at the boat can start it again. We put 105 single faults into a circuit model of
the board. None left both routes dead. The same study found real errors in our first version: plugging in the battery closed the contactor for a tenth of a second. We changed three parts.
It also found one cause that can beat both routes, water on a bare board, so the board gets three coats and a wet test, T-10, before it goes afloat.

![Stop times](../../engineering/validation/electrical/figs/stop_times.png)

*Fig. 2. Calculated stop times. The right half is Allegheny. Measured values replace these after test T-02.*

**D. Seeing.** We use one camera and classical colour and shape detection, not a neural network. It needs no training pictures, which we do not have, and a person can see why it failed. On images drawn by our own
program it finds 91 % of objects, with range errors of 6 to 14 %. That is an upper limit, because the same people wrote the drawing program and the detector. On real pictures it finds
[MEASURE: recall and precision, test T-37].

**E. Deciding.** One program runs ten times a second: read sensors, update a map of objects, choose a task, send a motion command. A task can be paused and resumed, which is what RoboCommand's urgent requests need. A separate
autopilot drives the thrusters, so if the computer stops the boat stops within half a second. Reports use the 2026 message format and wait in a queue until the shore confirms them. Orders to the boat wait for the 2027 format, which was not published when we wrote this. [TEAM: update.] The shore program has no way to send
steering, by design, because the rules forbid control during autonomy.

**F. Structure.** Computer models of the first frame failed: lifted by one corner, it was too weak by half and twisted 55 mm. Deeper beams and larger mounting blocks stiffen it: [TEAM: take the current figure from `docs/08-validation.md`]. A thruster mount hitting a log would have torn the
hull, so it now breaks at nylon screws first. [TEAM: say which changes were built, and show a photo.]

**Trade-offs we made**

| Choice | We gave up | Why |
|---|---|---|
| Four small thrusters | speed | wind and docking set the need |
| One camera, no lidar | certain range | cost, weight, fewer parts to fail |
| No robot middleware | ready-made tools | five parts on one computer; less to learn |
| Two sealed cases | simple wiring | everything in one case filled 104 % of its floor |

## III. Testing strategy

**Plan.** We have [MEASURE: days] days from first float to the event, so tests are ordered by danger and by what they unlock: stop systems, floating, thrust, single tasks, full runs. No propeller turns before
the stop tests pass. Each test has a set-up, a method, a number that decides, and a record sheet. The full plan has 51 tests for two boats [5].

**Four levels**

1. *On a PC.* Unit tests, plus 1,500 simulated runs of the Core tasks with random courses in 3, 6 and 9 m/s wind. The simulator judges with the same rules every time, so we can tell if a change helped.
2. *On the bench.* Stop times by high-speed video, thruster current, heat in closed cases, water mist on the kill board, pull tests on joints.
3. *In a pool.* Mass, draft, level, a flooded float, pull against a scale, stop tests again.
4. *On open water.* Compass, position holding, camera data in different light, gate runs, then each task ten times.

**Table II. The tests that decide**

| Test | Must reach | Simulated | Measured |
|---|---|---|---|
| Handheld stop, 20 times | under 0.3 s | 0.15 s | [MEASURE: T-02] |
| Handheld battery pulled, 20 times | 0.7 to 1.0 s (rule 2 s) | 0.86 s | [MEASURE: T-03] |
| Pull ahead / sideways | 75 / 42 N | 75 / 42 N | [MEASURE: T-31] |
| Hold position, 6 m/s wind | within 0.5 m, 95 % of the time | not yet run | [MEASURE: T-33] |
| 30-minute endurance, worst case | 20 % energy left | 17 %: fails | [MEASURE: T-35] |
| Both gate sets, no strike | 8 of 10 | see Table I | [MEASURE: T-50] |

**Time.** [TEAM: planned and real hours for build and test.] We hold a gate meeting on 8 February with numbers agreed in advance. If the boat misses them, it does not deploy.

**What testing changed.** So far only models have been tested, and they changed the design [6]: a wrong sign in a trim calculation, swapped port and starboard labels in the CAD, a contactor that closed by itself, and fuses that
could not break a dead short. [TEAM: add at least two changes that came from the water, with before and after numbers.]

## IV. Conclusion

[TEAM: three sentences in your own words. What works, what does not, and what you would do next.]

## Acknowledgements

[TEAM: people, what each did]. [TEAM: sponsors and amounts or parts]. The University of Pittsburgh makerspace: workspace and [TEAM: tools, training]. This team is separate from the
university's existing electric boat team. AI tools were used for [TEAM: state exactly what: design studies, software, drafts], and the team checked the work by [TEAM: how].

## References

[TEAM: open and read each source before you cite it. Check the details against IEEE style.]

[1] RoboNation, "RoboBoat 2027: Primer and Task Ideas," Nov. 2026. [Online]. Available: https://robonation.org/app/uploads/sites/3/2026/11/RoboBoat-2027_Primer-and-Task-Ideas.pdf

[2] [TEAM: name], "Simulated task success," team repository, `software/sim/results/montecarlo.md`, Dec. 2026.

[3] J. H. Michell, "The wave-resistance of a ship," *Philosophical Magazine*, ser. 5, vol. 45, no. 272, pp. 106-123, 1898.

[4] RoboNation, "RoboBoat 2026 Team Handbook," sec. 5.2.3. [Online]. Available: https://robonation.gitbook.io/roboboat-resources

[5] [TEAM: name], "Test plan," team repository, `docs/05-test-plan.md`, Dec. 2026.

[6] [TEAM: name], "Design log," team repository, `docs/03-design-log.md`, Dec. 2026.

[7] Blue Robotics, "T200 thruster public performance data," Sep. 2019. [Online]. Available: https://cad.bluerobotics.com/T200-Public-Performance-Data-10-20V-September-2019.xlsx (comparison data in Fig. 1)

[8] ArduPilot Dev Team, "ArduPilot Rover documentation." [Online]. Available: https://ardupilot.org/rover/

## Appendix A. Test plan and results (optional, outside the page limit)

In 2026 a strong appendix could win a special judges' award. Use the RoboBoat rows of `docs/05-test-plan.md` with the filled sheets from `docs/test-records/`. Cover scope, schedule, tools, place, risks and results.
Include the tests that failed.

## Where each number comes from (delete before use)

| Number | File |
|---|---|
| Size, mass, drag, buoyancy ratio | `roboboat/cad/out/summary.json` |
| Flow simulation | `engineering/validation/cfd/ROBOBOAT_NOTES.md` |
| 14 %, 70 % hull gains | `docs/03-design-log.md`, iteration 2 (fast model) |
| Thrust 75 / 42 N, 71 %, one thruster out, 17 % energy | `engineering/validation/propulsion/results.json`, `out/thrusters.json` |
| Stop times, 105 faults, wet board | `engineering/validation/electrical/report.md` |
| First frame 55 mm, hull strike | `engineering/validation/structure/parts/41_rb_frame.json`, `40_rb_local.json` |
| Detection | `software/helm/perception/results/detector.md` |
| Table I | `software/sim/results/montecarlo.md` |
