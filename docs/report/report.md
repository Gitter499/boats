# Report

This is the package for two student-built boats: **Allegheny**, a catamaran for RoboBoat, and **Monongahela**, a race boat for Promoting Electric Propulsion (PEP). This first part takes about half an hour to read. The parts behind it are the
working documents: manuals, wiring, tests, parts, study reports and drawing sheets.

> **This is a design study for a demo. Nothing will be built, so nothing has been measured.** Every number is calculated or simulated, and an AI drafted most of it. The manuals, tests and parts lists are written as if a team were to build the boats, because that is how a design gets checked down to the last screw.

## The two boats

{{BOATS}}

![Monongahela, ready to race](../../pep/docs/img/20-finished.png)

*Monongahela. The yellow cover is the hatch; the red buttons are the disconnect and the emergency stop.*

![Allegheny afloat](../../roboboat/docs/img/step_15_afloat.png)

*Allegheny. Four ducted thrusters, each turned 30 degrees, let it move in any direction.*

## Monongahela, the race boat

### What the race asks

Two miles in four laps, 30 lb of payload, nobody steering, at most 55.5 V. The 2026 winner took 7:15, and most other boats did not post a time. So the boat has to finish first and be fast second. The real autopilot program drove the simulated boat through 28 full races, and all 28 finished:

| Weather | Fast setting, 9.5 m/s | Careful setting, 8.5 m/s |
|---|---|---|
| Ordinary: wind up to 8 m/s from anywhere, 16 random runs | {{MFAST}} | {{MSAFE}} |
| Hard: 8 m/s wind, 0.4 m/s cross current, 10 cm waves, 5 runs each | {{FAST}} | {{SAFE}} |

If the boat leans more than 30 degrees beyond the normal bank of a turn, the autopilot shuts the throttle for a moment and goes on at 6 m/s. In hard weather this happened in 1 of 11 runs and cost two minutes: that is the slowest run in the table. The fast setting is for wind up to 6 m/s and the careful one up to 8. Above that the wind can push the bow so hard that the limited rudder no longer holds the lane. Wind from about 50 degrees off the bow is the worst.

### Hull

![The bottom, seen from behind](../../pep/docs/img/22-stern.png)

*The bottom is a plain V of 20 degrees with a hard corner, the chine.*

The hull is 2.20 m long and 0.42 m wide at the chine, built from 4 mm plywood and glass by stitch and glue. Six versions were compared on paper:

| Version | What changed | What happened |
|---|---|---|
| 1 | 2.00 m long, V of 14 degrees | closed on weight and budget only |
| 2 | 2.20 m, V of 17 degrees | looked safe because of a wrongly read chart; it had no margin against bouncing |
| 3 | narrow, 0.37 m, V of 20 degrees | less drag, but it bounced from 9.5 m/s, rolled 54 degrees in a hard turn and floated nose-up when flooded. Rejected |
| 4 | wider again, 0.42 m, trim tabs | sound |
| 5 | shaft, strut, rudder and electronics drawn | could not have been assembled |
| 6 and 7 | every part drawn and fitted, strut on knees | current, {{PMASS}} kg with payload |

The optimiser changed length, width, V angle, weight and balance. **It never looked at strakes, chine flats or a stepped bottom.** The owner asked about that, so the next section answers it.

### Strakes and chine flats

A planing hull throws a thin sheet of spray across the bottom, ahead of the line where it meets the water. The spray drags on the hull. Strakes and chine flats turn it away. Flow simulations of this hull at 10 m/s, with everything else the same, gave:

| Bottom | Hull drag | Lift | Pushes back at 5 degrees of lean |
|---|---|---|---|
| Plain, as drawn | 91.7 N | 393 N | 5.1 to 5.6 N m |
| One pair of strakes | 0.6 N less | the same | 1.0 to 1.8 N m more, about 20 to 35 % |
| Two pairs of strakes | about 2 N less | the same | not run |
| Chine flats, 15 mm | about 2 N less | 10 to 15 % more | 0.1 to 0.2 N m more, 2 to 4 % |

![The bottom from below, left half only, stern at the left](img/strakes_flow.png)

*Half of the bottom seen from below, stern at the left. Dark blue carries the boat. The pale wedge in front of it is spray. The strake takes away only a part of that wedge.*

**For drag neither is worth it.** The wetted bottom of this boat is short and wide, so there is little spray to save. All gains are smaller than the error of the method, up to 7 %.

**For staying upright one pair is promising.** It adds 20 to 35 % to the moment that pushes the boat back at 5 degrees of lean. It also takes 10 % off the push into the turn when the boat slides 3 degrees sideways, 11.4 instead of 12.7 N m. A longer repeat run confirmed the first number. Three limits remain: one grid, on which a moment can be off by 29 %, a boat held at one angle, and no waves. Nobody has looked at a sudden slide, where a strake can catch and trip a boat.

**Chine flats do not help the boat stay upright.** They lift more, but need new panels, so they were dropped.

**Decision: build the plain bottom, run the trials, then add one pair as the first upgrade.** They are cast on in an afternoon and add 60 grams. Repeating the same turns shows whether they do what the simulation says. The boat does not depend on them: every number in this report is for the plain bottom.

![Strakes as drawn](img/strakes_below.jpg)

*One pair of strakes as drawn: 12 mm wide, 105 mm from the centreline, cast from filled epoxy on the finished glass. They add 60 grams and no panel changes.*

A stepped bottom was not studied. It needs a longer series of tests to be safe, and nobody should start with one.

### Balance and bouncing

A planing boat that runs with its bow too high starts to bounce (porpoising). At {{PMASS}} kg the bare hull runs close to that limit, and possibly on it: the flow simulation gives 2.8 to 3.4 degrees against a limit of 3.5, and in a comparison with a tank test it ran 0.5 degrees too flat. Two fixed trim tabs, 2 degrees down, and a balance point {{PLCG}} mm from the stern give it room. **In the motion model the boat bounces without the tabs, so they are not optional.** The allowed
window is narrow, 710 to 728 mm, so the finished boat **must be weighed and balanced**; the manual shows how.

### Staying upright

This is the largest risk. In side waves of 0.10 m at 10 m/s the boat rolled over in 2 or 3 of 8 simulated runs. The autopilot now steers against the roll as well as along the course, and no run capsized. If that function is lost, the boat slows to 6 m/s by itself. A person
driving by hand has to do the same. Until the function is proven on the water, the limit in side waves is 8 m/s.

| Waves | Ahead | From the side | Bow quarter | Behind |
|---|---|---|---|---|
| 5 cm | 10 | 10 | 10 | 10 |
| 10 cm | 10 | 10 (8 until damping is proven) | 7 | 10 |
| 15 cm | 8 | 8 | 5 | 8 |
| over 15 cm | come in, 6 at most | come in, 6 at most | come in, 5 at most | come in, 6 at most |

*Highest speed in m/s, with payload. The lower of the wave study and the strength study. Without roll damping, or without the payload: 6 m/s at most, and 5 in 15 cm on the bow quarter.*

**The rudder is limited on purpose.** When the boat slides a little sideways, the water pushes it over towards the inside of the turn. A flow simulation on the last morning showed that this push is about 1.7 times stronger than the turning model had. Full rudder could then
roll the boat over from 5 m/s up. The autopilot now allows 20 degrees up to 7 m/s and less above that (14 degrees at 10 m/s), also when a person steers. With 2 kg off centre the boat then leans 29 degrees by the best estimate and 45 in the worst case, and comes back. Two more flow runs checked this: the push grows evenly with the sideways angle, and 70 % of it is still there when the boat leans 10 degrees. The first estimate had assumed about half and gave 26 degrees. The tightest normal case is a race turn in 10 cm waves with 2 kg off centre: 40 degrees, and the power opens at 45. So balance the boat side to side before every run, and start turn trials at 4 m/s.

Weight must not shift: with 5 kg on the wrong side, full rudder turns the boat over from 9 m/s up in the worst case, even with the new limit. The dock check catches less than that, and the straps are checked before every run.

If it does turn over it stays upside down. The battery and payload are strapped, and the power opens by itself at 45 degrees.

### Drive

One Flipsky 80100 motor turns a 130 mm propeller directly, at about 4,000 rpm. The propeller has three blades and is milled from aluminium, because every printed plastic blade we checked breaks too early. The weak spots are known: the shaft comes close to a vibration at turning
speed, and the motor gets too hot at 10 m/s if its resistance is at the high end of what people report. Both are measured on the bench before a fast run. The first races run at 9.5 m/s, where 96 % of randomly varied builds finish.

![Thrust, efficiency and energy](../../engineering/validation/propulsion/figs/drivetrain.png)

*Thrust available and needed, motor efficiency, launch, and energy for two miles.*

### Strength

![Strength used in four load cases](../../engineering/validation/structure/figs/pep_hull_cases.png)

*How much of the strength is used in four load cases. Dark means more.*

The bottom carries the calculated slamming at 10 m/s in 0.12 m waves with a safety factor of 2. It does not at 12 m/s in 0.15 m waves, which is why the speed table exists. Shocks in waves reach 9 g in the model, and parts on the bottom feel up to 14 g. The tow
ring is tested once with 1,250 N, straight ahead, with the hull held at the rudder bracket. Other ways of holding it would break the hull.

### Electrical and stopping

Two 6-cell packs in series give 50.4 V when full. All battery current passes one fuse, a rotary switch on deck and a contactor. Radios, autopilot and rudder run from their own 12 V battery, with no wire in common, and a judge can check that with a meter. Two independent routes
stop the boat. After a stop it stays off until somebody presses reset on the boat.

We broke 29 things at race speed in the simulator: satellites, compass, gyros, radio, servo, autopilot. Each time the boat stopped or slowed as intended. Two results matter for whoever stands on the shore:

- **A dead rudder servo is noticed late,** because the autopilot gets no signal from the rudder. Power usually goes off after 6 to 13 seconds, and the boat stops 57 to 112 m further on. If the rudder happens to be straight, the boat runs on until it crosses the fence, up to 280 m. So keep 100 m clear beyond the fence, and do not wait for the autopilot with the stop button in your hand.
- **A rudder that jams at its full 30 degrees rolls the boat to 60 to 70 degrees** before the power is off. It comes back up in the model. A fixed stop at about 21 degrees would prevent it, but has not been designed.

## Allegheny, the catamaran

RoboBoat 2027 rewards reliable missions, not thrust. Allegheny is therefore built to stop, hold a position and move sideways. The hulls are solid foam under glass, so they cannot flood. The weight is {{RMASS}} kg.

- **Thrusters are sized by wind.** Holding still in 8 m/s of side wind with gusts takes 71 % of the busiest thruster. With one thruster dead it holds its bow to the wind but not every heading.
- **One camera, no lidar.** Colour and shape detection finds 91 % of objects on drawn test pictures. Real pictures will be harder.
- **Ball delivery was dropped.** In simulation at most 24 of 100 runs worked, and half of them touched the other boat.
- **Low battery:** at 14.0 V it goes home, at 13.2 V it stops where it is.

### Missions in simulation

{{MISSIONNOTE}}

{{MISSION}}

![One full mission](../../software/sim/results/mission_core.png)

*One full mission in 6 m/s of wind, judged by the simulated referee.*

## What the simulations say

**{{OK}} of {{ALL}} checks pass.** Each of the {{FAIL}} that fail is listed in the validation summary with what we do about it.

{{TRACKS}}

### The same number by a second method

The design uses quick formulas from published tests. Slower, independent methods checked the numbers that matter most.

{{COMPARE}}

![Drag and running angle by two methods](../../engineering/validation/cfd/figs/pep_drag.png)

*Race boat in calm water without rudder and strut: tank-based formula (Savitsky) and flow simulation (CFD). At no speed is there a drag peak the motor could not pass.*

The flow simulation was itself tested on hulls with published tank results. Its drag was within 7 % for planing hulls, and it read 13 % low for a slow, slender hull. It gives roll stiffness to about a quarter, and side force not at all. The design keeps its own drag table, which lies
above every flow result.

![Flow under the race boat at 10 m/s](../../engineering/validation/cfd/cases/pep_v10_a0_f/flow.png)

*Flow simulation at 10 m/s. Top: height of the water, with the hollow behind the stern in blue. Bottom: pressure on half of the hull bottom; grey is dry.*

### What the checks caught

{{FOUND}}

## What only tests can prove

| Question | Test | If it fails |
|---|---|---|
| Does roll damping work? | bench direction check, then side waves at rising speed | 6 m/s at most |
| Does the boat bounce? | speed steps of 1 m/s with a camera on the bow | stay below the speed where it starts; no more tab before a new calculation |
| Do strakes help? | the same turns and speed runs before and after fitting them | grind them off |
| Is the motor good? | resistance 35 milliohms or less, wire to wire, on arrival | race at 9 m/s |
| Does the shaft shake? | accelerometer in the first motor run, stop at 2 g | rebalance the motor |
| Do both stops work, every time? | T-01 to T-10, on land first | no launch |
| Is the energy enough? | full distance at 9.5 m/s, 15 % of the usable energy must be left | race slower |

## Budget

{{BUDGET}}

That leaves ${{LEFT}} of $10,000, which is thin. It counts on the Pitt makerspace for tools and consumables worth ${{SHOP}}. Travel, hotel and food are not included.

## Schedule

If the boats were built for 2027, the event dates would be 18 to 23 February (RoboBoat, Sarasota) and 13 to 16 April (PEP, Portsmouth, Virginia). The first gate is written confirmation of entry. The thrusters can take 20 days from Shenzhen, so RoboBoat has no slack. RoboBoat's proof
video may be due on 13 January, and no new boat can make that date. If only one boat gets built, the schedule advises Monongahela.

## How sure are we?

| Statement | Confidence |
|---|---|
| The boats float, carry their load and stay afloat when flooded | high; simple physics, checked twice |
| Both stop systems open on any single fault | high on paper; must be tested on every boat |
| Race boat drag at 10 m/s, within about 10 % | fair; two methods agree |
| Race boat stays upright at 10 m/s in side waves | low until tested; it depends on software |
| Mission success of 94 to 100 of 100 | low as an absolute value; the course and the camera pictures are our own guesses |
| This is the best possible hull | not claimed |

## If anyone builds one later

{{DECIDE}}
