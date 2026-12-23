# Operations

**Design study for a demo.** Written as if a team were to build and enter the boats; nothing is being built, bought or entered.

Thirteen sheets, one printed page each. Print `docs/07-operations.pdf`. Laminate sheets 1 to 6 and 10 to 11 and keep them with the boats.
Written before either boat exists: **walk through every sheet dry, correct it, and date the correction.** Values come from the parameter files and reports named in the text.

| Sheet | Use |
|---|---|
| 1, 2, 3 | Allegheny: before launch, launch and recovery, after the run |
| 4, 5, 6 | Monongahela: before launch, launch and recovery, after the run |
| 7, 8 | Batteries: charging and storage, transport |
| 9 | Crew roles |
| 10, 11 | Emergencies, and starting again after a kill |
| 12, 13 | Spares, tools |

**Four rules above all sheets**

1. One person holds the stop handheld and does nothing else.
2. Read the line aloud, do it, answer aloud. No line is skipped. A failed line stops the launch.
3. Hands go near a propeller only with the disconnect off (Monongahela) or both packs unplugged (Allegheny).
4. On the water or the dock: life jacket and closed shoes, always.

**Lamp:** red, power off. Amber, power on, a person steers. Green, power on and the boat steers itself.

<div style="page-break-after: always"></div>

## Sheet 1. Allegheny: before launch

Date ______ Run ______ Reader ____________ Stop holder ____________ Software commit ____________

**On the stand, packs unplugged**

- [ ] Hulls, pylons, screws, thruster ducts: no crack, nothing loose. Thrusters turn free by hand
- [ ] Tow bridle on the U-bolts, ring ahead of the front crossbeam, line on deck and not under the hull
- [ ] Both cases dry inside. Kill board coating whole. No loose wire
- [ ] Packs: no swelling, dent or smell. Both packs within **0.05 V** of each other before they are joined. Cell alarm on each balance plug
- [ ] 16.0 V or more, never over 16.8 V. The autopilot refuses to arm under its `BATT_ARM_VOLT`: change packs, do not bypass it
- [ ] Handheld battery full. **Spare handheld switched off**
- [ ] RC transmitter on: arm switch down, mode MANUAL, computer steering (ch 7) **low**, sticks centred. Heartbeat on ch 12 running: without it the boat refuses to arm

**Power on, still on the stand, people clear**

- [ ] **On the cart, on land:** red button pulled out, plug in both packs. **Never plug, change or unplug a pack afloat.** The contactor must not click. If it clicks: unplug, stop, sheet 11
- [ ] Lamp red. Handheld shows PRESS RESET
- [ ] Hold reset 1 s. Contactor closes. Lamp amber
- [ ] **Red button:** thrust stops, contactor drops. Pull it out: nothing restarts
- [ ] Arm. **Handheld STOP:** same
- [ ] Arm. Hold **TEST A**: contactor drops. Arm. Hold **TEST B**: contactor drops
- [ ] Arm. Take the handheld battery out: off in about 1 s (rule: under 2 s)
- [ ] 10 s after a stop: lamp red, receiver does not say WELDED
- [ ] RC: each stick moves the right thrusters the right way. Switch the RC off: thrust goes to zero
- [ ] Once a day: meter on J6. No throttle pulses with the red button in, none with STOP pressed

**Computer**

- [ ] Camera picture sharp, window clean. Clock right. Free space on the card
- [ ] GNSS fix, heading within 5 degrees of a known line
- [ ] Course file, geofence and task tier are today's
- [ ] `software/config/comms.yaml`, same on boat and laptop: `backend`, `team_id`, `vehicle_id`, key
- [ ] `python -m helm.run --check` ends in READY
- [ ] Shore relay running, heartbeat seen. Boat has no internet connection

**GO / NO GO** ______ Signed: reader ____________ stop holder ____________

<div style="page-break-after: always"></div>

## Sheet 2. Allegheny: launch and recovery

**Launch (26 kg, two people)**

- [ ] Sheet 1 signed. Wind ______ m/s. Over 8 m/s: no docking tasks. Gusts over 17 m/s: boat stays ashore
- [ ] Way to the water is clear. Course is clear. Judge or lead says go
- [ ] Cart in until the hulls float: about 0.5 to 0.55 m of water. Measure the cart bed first [TEAM: depth]. One person at each side. No one between boat and water on a ramp
- [ ] Walk the boat off the cart. Keep feet away from the thrusters. Cart out
- [ ] Shore line on. Arm. Reset. Lamp amber
- [ ] Handheld STOP **once afloat**: thrust stops. Reset
- [ ] Drive by RC to the start. Circle once each way. Shore line off
- [ ] Say "computer steering". ch 7 high. Lamp green. **This switch starts the run.** The boat ignores a run-start message from the judges' system

**During the run**

- [ ] Stop holder watches the boat, never a screen
- [ ] **Keep the RC transmitter on.** If it is off the boat stops, by design
- [ ] Say aloud: lamp changes, strikes, odd turns
- [ ] Below 14.0 V for 10 s the boat ends its mission, drives to the home point and holds. At 13.2 V it stops where it is. Home: `software/config/course.yaml`, else where the pilot first handed over

**Recovery**

- [ ] ch 7 low. Lamp amber. Drive back by RC at walking pace
- [ ] In reach: disarm, then STOP on the handheld. Lamp red
- [ ] Hold by the frame, never by a pylon or mast
- [ ] Cart under, lift out, move away from the water
- [ ] Unplug both packs **before** hands go near the thrusters
- [ ] **Never change a pack with the boat in the water or on a floating dock** (RoboBoat 2026 rule 5.2.2)

**If the boat is dead on the water:** press STOP, tell the judge. At RoboBoat only staff enter the course. Tell them: tow ring ahead of the front crossbeam, line on deck.

<div style="page-break-after: always"></div>

## Sheet 3. Allegheny: after the run

**Within 10 minutes**

- [ ] Packs unplugged. Feel each pack: warm is fine, **too hot to hold is not** (sheet 10)
- [ ] Pack voltages: A ______ V, B ______ V. Used ______ Ah
- [ ] Open both cases. Look for water. **Any water: dry it, find the way in, do not launch again until found**
- [ ] Kill board: no drops, no white marks
- [ ] Case temperature peak ______ C (limit 60). Processor peak ______ C (limit 80)
- [ ] Weed out of thrusters. Turn each by hand
- [ ] Pylons, nylon screws, bracket bolts: look and push
- [ ] Rinse with fresh water after salt or brackish water. Wipe the camera window

**Data**

- [ ] Copy logs and pictures to two places. Name: date, run, boat
- [ ] Fill in the test record in `docs/test-records/`. Pass and fail alike
- [ ] Write one line: what happened, what we thought would happen
- [ ] One change at a time before the next run. Write down who made it

| Run | Time | Task and tier | Result | Strikes | Fault | Change made |
|---|---|---|---|---|---|---|
| | | | | | | |
| | | | | | | |
| | | | | | | |
| | | | | | | |

**End of day**

- [ ] Packs to storage charge (sheet 7). Handheld and RC on charge
- [ ] Boat dry, cases open, out of the sun
- [ ] Weigh the boat once a week: ______ kg. A gain means water in the foam

<div style="page-break-after: always"></div>

## Sheet 4. Monongahela: before launch

Date ______ Run ______ Reader ____________ Stop holder ____________ Parameter set: safe / fast / qualify

**On the stand, disconnect OFF, propeller OFF**

- [ ] Hull, strut, rudder, bow eye: no crack, nothing loose. Tow strop, ring and line
- [ ] Hull dry inside. Bilge pump runs. Bilge hose clamped
- [ ] Packs strapped, no swelling, gap to the motor plate. Cells within 0.02 V
- [ ] Total ______ V. **48.0 V or more to arm. Never over 50.4 V. Rule limit 55.5 V**
- [ ] Handheld battery full. Spare handheld off. RC on, throttle centred, arm down, mode MANUAL, GPS switch off
- [ ] Meter check once per event: over 1 megohm between the two battery negatives, both batteries unplugged, both switches on (T-49)
- [ ] **12 V switch (S2) ON first: without it nothing lights up.** 12 V battery 12.8 V or more. Lamp red
- [ ] Rings off. **Upper pack in first, lower pack last.** The other way round, one contact of the open upper plug carries 25 V
- [ ] Red button out. Disconnect ON. **No click.** If it clicks: red button in, disconnect OFF, lower pack out
- [ ] Motor controller read back: **battery regeneration 0, brake 0, timeout brake 0**, battery limit 80 A
- [ ] **See it switch ON before you believe it switches off.** With 12 V alone the contactor stays open. Everybody clear, hold reset until the lamp blinks, step back, arm by RC: clack, lamp amber
- [ ] Red button drops it. Pull out: nothing restarts. After each stop: RC switch down, reset, arm
- [ ] Handheld STOP, TEST A, TEST B: each drops it. **Press TEST with a plastic stick, one hand: 50 V beside it.** Handheld battery out: off in about 1 s
- [ ] **HOLD on the stand, never AUTO or GUIDED: they run the motor on dry bushes.** Unplug GNSS: contactor drops in about 1.2 s. Plug in: stays open
- [ ] Arm, disconnect OFF: drops at once. ON again: stays open. Reset, arm, pull servo fuse F5: drops. Fuse back: stays open
- [ ] Arm, disarm by RC, arm again without reset: stays open
- [ ] Rudder follows the right stick the right way, full travel, no rubbing
- [ ] Roll damping, **disarmed**: `pep.checklist <port> --bench`. Starboard side pushed down: rudder trailing edge kicks to **port**. Not working: 6 m/s at most
- [ ] Tilt past 45 degrees: contactor opens. The 30 degree guard works here only with PRD_TEST 1: **set it back to 0**
- [ ] STOP, disconnect OFF, 12 V switch OFF. Packs stay in, strapped

**Fit the propeller (last thing before the ramp)**

- [ ] Disconnect OFF, said aloud. Shear pin, propeller, tail cone, split pin
- [ ] Two cones out. Anyone who powers it on land calls it to the neighbours first

**Ready to float**

- [ ] Mean wind ______ m/s: **fast set to 6, safe set to 8, no race above.** Waves ______ cm. Speed limit from the table on sheet 5: ______ m/s. Roll damping proven (T-47, T-48)? yes / no
- [ ] **Straps checked by a second person: a 5 kg shift can capsize it.** Tabs fitted, 2 degrees down
- [ ] Two payload blocks in, strapped. **No payload: 6 m/s at most.** Hatch closed, all eight latches
- [ ] **Before every run**, loaded, at rest: leans **1 to 3.5 degrees to starboard**. Read twice, phone turned round
- [ ] Downflooding mark visible. Both marks surveyed **today** and in `software/config/pep.yaml`
- [ ] In `software/`: `python -m pep.checklist <port> --profile safe --upload` ends in **GO**. Run it afloat at the start point

**GO / NO GO** ______ Signed: reader ____________ stop holder ____________

<div style="page-break-after: always"></div>

## Sheet 5. Monongahela: launch and recovery

**Launch: under 5 minutes from trailer to open water (rule)**

| Clock | Do | Who |
|---|---|---|
| 0:00 | Hull to the water. **Nobody between boat and water on the ramp** | Launch 1, 2 |
| 0:45 | Afloat, held at the bow, propeller clear of the bottom. Feet away from the stern | Launch 1, 2 |
| 1:15 | Payload shown and weighed if the judge asks. In, strapped, hatch closed | Launch 2 |
| 2:00 | **12 V switch (S2) ON**, lamp red. Disconnect ON. Handheld on | Launch 2 |
| 2:20 | Everybody clear, said aloud. **Then reset, last.** Lamp blinks | Launch 1 |
| 2:40 | Arm. Contactor closes. STOP test once. Reset, arm. Lamp amber | Pilot, stop holder |
| 3:00 | Drive out by RC at walking pace | Pilot |
| 4:00 | Clear of the dock | all |

- [ ] Stop holder in the chase boat with the handheld, life jacket on, RC with the pilot
- [ ] At the start point: bow at mark B, boat still. Run `pep.checklist`. **GO**
- [ ] Course clear. Judge says go. Mode to **GUIDED**, both sets. Lamp green

**Highest speed, m/s, with payload and roll damping working** (simulated; lowest of roll, slam and strength limits)

| Waves | Ahead | Side | Bow quarter | Behind |
|---|---|---|---|---|
| 5 cm | 10 | 10 | 10 | 10 |
| 10 cm | 10 | 10; **6 until T-47 and T-48 pass** | 7 | 10 |
| 15 cm | 8 | 8 | 5 | 8 |
| more | come in, 6 at most | come in, 6 | come in, 5 | come in, 6 |

**No roll damping or no payload: 6 at most**, 5 in 15 cm on the bow quarter. Worst wind: about 50 degrees off the bow.

**During the race**

- [ ] **Pilot in MANUAL: no full stick above 6 m/s.** Speed drops to 6 m/s by itself: the roll guard worked, let it finish. Message "no roll damping": 6 m/s at once, no sharp turns, come in. MANUAL does not slow by itself
- [ ] First fast runs: 100 m clear beyond the fence. **STOP at the first wrong turn:** the boat cannot tell that its rudder servo is dead
- [ ] Stop at once for: a swimmer or craft inside the fence, bouncing that grows, a lean that grows or does not come back within about 2 seconds (33 to 41 degrees happens in simulated races), smoke, off the lane
- [ ] Call each half mile. Watch for the cooling water stream
- [ ] After a kill from full speed the boat runs on. Leave it room

**Recovery**

- [ ] Mode MANUAL, come home slowly. Disarm. **STOP on the handheld before anyone approaches.** Lamp red
- [ ] **Disconnect OFF, said aloud**, before anyone touches the stern
- [ ] Payload out. Lift with two people (about 28 kg empty). Out of the water at once
- [ ] Bilge pumped dry, **then 12 V switch (S2) OFF**
- [ ] Propeller off as soon as it is on land. Cones away

<div style="page-break-after: always"></div>

## Sheet 6. Monongahela: after the run

**Within 10 minutes. Disconnect OFF, propeller OFF**

- [ ] Hatch open. **Lower pack out first, then upper.** Caps on the plugs
- [ ] Water in the hull: ______ L. **Over 1 L: find the way in before the next run**
- [ ] Pump and sponge dry. 5 L costs 13 % of the stability, 20 L costs 57 %
- [ ] Peak winding ______ C (limit 100, aim 85). Controller ______ C (65). Cells ______ C (55)
- [ ] Packs ______ V and ______ V. Used ______ Ah of 8. **More than 6.4 Ah: slow down next time**
- [ ] Propeller: nicks, bends, cracks at the root. Pin whole. Cone tight
- [ ] Shaft turns freely by hand, no new noise. Strut and rudder: no play
- [ ] Bolts: motor plate, thrust block, strut, rudder bracket. Paint marks still line up
- [ ] Cooling inlet clear
- [ ] Bottom: press each panel. Any soft spot ends the day
- [ ] Rinse with fresh water. Portsmouth water is brackish

**Data**

- [ ] Copy the log. `python -m pep.analyze <log> --profile safe` from `software/`
- [ ] Lap times ______ / ______ / ______ / ______ Total ______
- [ ] Wide in the turns? ______ m. Off the line? ______ m
- [ ] Fill in the test record. One change at a time

**No charging on site.** Decide now if the pack left is enough for another run:

| Set | Energy per run (simulated) |
|---|---|
| Safe / fast | 201 / 234 Wh, at most 231 / 256 |
| Qualifying, 100 m | 12 Wh |
| Whole pack, full | 355 Wh. Keep 20 % back: **one race per charge** |

**Weekly**

- [ ] Dye check: propeller root, shaft at the strut
- [ ] Measure motor resistance: ______ mohm per phase. Over 18 (35 line to line): race at 9 m/s

<div style="page-break-after: always"></div>

## Sheet 7. Batteries: charging and storage

**Battery officer:** ____________ **Never charge alone and never leave a charging pack.** (RoboBoat 2026 rule 5.2.2 asks for a person at all times.)

| | Allegheny | Monongahela |
|---|---|---|
| Packs | two 4S, 10 Ah, in parallel | two 6S, 8 Ah, in series |
| Full | 16.8 V each | 25.2 V each, 50.4 V together |
| Charge at 1C | 10 A | 8 A |
| Store at 3.8 V per cell | 15.2 V | 22.8 V |
| 12 V battery (Monongahela) | none | LiFePO4: **its own charger only**, never the LiPo programme |
| Stop using at 3.5 V per cell under load | 14.0 V | 21.0 V |

The maker's sheet wins where it differs. **[TEAM: print the maker's sheets and safety data and keep a paper copy with the packs.]**

**Before**

- [ ] Bare concrete or a steel tray, 1 m from anything that burns. Extinguisher and a dry sand bucket in reach. Smoke alarm overhead
- [ ] Pack at room temperature, dry, no swelling, dent, cut or smell. **Any doubt: do not charge. Sheet 10**
- [ ] Each pack in its own LiPo bag. Balance lead connected
- [ ] Charger: LiPo, right cell count, right current. A second person reads the screen
- [ ] Charge each 6S pack **alone**, never the pair in series

**During**

- [ ] Someone in the room, awake, looking every 10 minutes. Not overnight
- [ ] Stop if a pack is warm to the hand, a cell runs ahead by 0.05 V, or it smells

**After**

- [ ] Write in the log: pack, date, Ah in, cell voltages
- [ ] Rest 10 min. Measure. **Monongahela together: ______ V, must be 55.5 or less (will be about 50.4)**
- [ ] Caps on the plugs. Back in the bag

**Storage:** at 3.8 V per cell if not used within two days. Cool, dry, steel box, not in a sleeping room. Check monthly.

**End of life:** discharge fully, tape the plugs, take to a battery recycler. Never the bin.

<div style="page-break-after: always"></div>

## Sheet 8. Batteries: transport

**Plan: go by road.** Pack energy: Allegheny 148 Wh each, Monongahela 178 Wh each.

- The [FAA](https://www.faa.gov/hazmat/packsafe/lithium-batteries) lets a passenger carry spare lithium-ion batteries over 100 Wh and up to 160 Wh **only with airline approval, two at most, in the cabin**.
  It lists none over 160 Wh, so the Monongahela packs cannot fly with a passenger.
- Shipping by carrier needs dangerous-goods handling. Ask the carrier. Do not post packs in a normal parcel.

**Load**

- [ ] Packs at storage charge, not full
- [ ] **Unplugged from the boat.** Plugs capped or taped. Balance leads covered
- [ ] One LiPo bag per pack, all in a steel or hard case with a loose lid, padded so nothing moves
- [ ] Case in reach from outside the vehicle, away from people, heaters and sun. Nothing on top
- [ ] Extinguisher in the cab. Paper copy of the safety data sheets with the driver
- [ ] No loose metal, tools or screws in the battery case

**On the way**

- [ ] Look and smell at each fuel stop
- [ ] Never leave packs in a closed car in the sun
- [ ] Smell or smoke: stop, everyone out, 911, stay upwind

**At RoboBoat (2026 rules; check 2027)**

- [ ] Specifications, safety data sheets and disposal steps sent with the event forms, and a paper copy at the team table
- [ ] LiPo bags at the venue **and** at the hotel
- [ ] Battery safety briefing attended
- [ ] Charge in the team area by day only, never overnight
- [ ] Look at every pack daily. Report heat, swelling or a pack that will not hold charge to the Technical Director

**At PEP**

- [ ] **No charging on site.** Bring packs charged that morning, and the spare set
- [ ] ASNE has a storage container for unsafe batteries at the ramp. Know where it is

<div style="page-break-after: always"></div>

## Sheet 9. Crew roles

One person per role during a run. Names change by the day; roles do not.

| Role | Does | Never does | Name today |
|---|---|---|---|
| **Run lead** | Reads the checklist. Says GO or NO GO. Only voice to the judges | Touches the boat during a run | |
| **Stop holder** | Holds the handheld. Eyes on the boat. Stops without asking | Anything else. Not on the phone | |
| **Pilot** | RC transmitter. Drives out, drives home, takes over | Puts the transmitter down or switches it off | |
| **Launch 1 and 2** | Cart, lift, line, propeller, payload, disconnect | Reach near a propeller before "disconnect off" | |
| **Battery officer** | Charging, voltage log, bags, transport | Leaves a charging pack | |
| **Shore computer** | Relay, logs, messages. Allegheny only | Sends control data in auto | |
| **Recorder** | Test sheet, video, times | Fills in numbers from memory | |
| **Safety officer** | Life jackets, cones, public, weather, first aid. **Can stop anything** | Takes a second role on the water | |

**Smallest crew**

- Bench test with power: 2. Water test: 4 (run lead and recorder may be one; safety officer may not hold another role).
- Allegheny at Sarasota: at least 3 people must travel (rule). With 3, run lead is also recorder, pilot is also launch 1.
- Monongahela at Portsmouth: stop holder in the chase boat, two at the ramp, one pilot. Team lead and captain attend the safety meeting (rule).

**Anyone may call STOP. Nobody has to explain first.**

**Words we use**

| Say | Means |
|---|---|
| "Stop, stop, stop" | Press the handheld now |
| "Disconnect off" / "Off, confirmed" | Safe to touch the propeller |
| "Power on, clear" | Everyone two steps back |
| "Computer steering" / "My boat" | The boat steers / the pilot steers |

Weather hold: wind over 8 m/s (race boat, fast set: over 6), lightning within 30 minutes, ice, fog that hides the far mark.

<div style="page-break-after: always"></div>

## Sheet 10. Emergency actions

**911 first if a person is hurt.** Site address: ______________________________ Nearest hospital: ______________________________
Run lead phone ______________ Event safety contact ______________ Advisor ______________

| What | Do this |
|---|---|
| **Boat will not stop** | Handheld STOP. RC off. Handheld battery out. Shout. Clear the water. Red button only with a pole from a craft, never by a swimmer |
| **Boat runs at people** | STOP. Shout. People move sideways, not away along its path |
| **Person in the water** | STOP all boats. Reach or throw, do not go in. Get out, dry, warm. Cold water: 911 even if they feel fine |
| **Propeller cut** | Disconnect off. Press hard on the wound. 911 |
| **Battery hot, swelling, smoking** | Everyone back 10 m, upwind. 911 if smoke or flame. **Do not carry a smoking pack.** If only warm and swollen: outside on bare ground, into the sand bucket with a long tool, watch for hours. Tell event staff |
| **Battery fire** | Out, upwind, 911. The smoke is poisonous. Extinguisher only for things around it, only with a way out behind you |
| **Boat on fire afloat** | STOP. Leave it. Keep people and craft away, upwind |
| **Pack got wet** | Treat it as damaged. Outside, in the bag, away from the others. Never charge it again |
| **Electric shock (50 V)** | Disconnect off before touching the person. 911 if in doubt |
| **Boat upside down** | STOP. Monongahela **stays** upside down. Wait 1 min, look for smoke. Tow by the bow ring at walking pace (about 60 N at 1 m/s, calculated). Disconnect off before turning it over |
| **Boat full of water** | It floats (calculated, 1.52 times its weight). Tow at 1 m/s or less. Do not lift it full |
| **Boat lost from sight** | STOP. Last position from the log. Tell event staff. At RoboBoat only staff enter the water |
| **Resin in the eye** | Rinse 15 min, then a doctor. Bring the data sheet |
| **Lightning** | Out of the water, into a building or car. Wait 30 min after the last thunder |

**Afterwards:** nobody powers the boat until the safety officer agrees. Write down what happened the same day. Tell the advisor and the event staff.

Kit at the water: phone, first aid, throw line, two spare life jackets, blankets, sand bucket, extinguisher, long tongs or a pole, cones.

<div style="page-break-after: always"></div>

## Sheet 11. Starting again after a kill

**Find out why first. A kill is information.** A judge must agree before any restart at an event.

**A. The boat is safe**

- [ ] STOP pressed on the handheld. Lamp red
- [ ] Boat held or towed in, if it is in anyone's way
- [ ] Mode switch out of AUTO or GUIDED. RC disarmed. Throttle centred. Allegheny: ch 7 low

**B. Why did it stop?**

| Sign | Cause | Fix |
|---|---|---|
| Red button is in | Someone pressed it, or it was knocked | Twist or pull it out |
| Handheld says RADIO FAULT, or is blank | Battery, range, antenna | Change the battery. Under 3.6 V it will not arm |
| WELDED | Contactor is stuck closed | **Do not run.** Unplug. New contactor |
| Lamp red, handheld fine, reset refused | Receiver restarted, or a supply dipped | Read the USB status line. Find the reason |
| Monongahela: ground station says `KILL:` and a reason | GNSS, compass, off course, fence, battery, no way on | Fix that cause. Three kills for one cause: stop for the day |
| Monongahela: no lamp at all | 12 V switch S2 off, 12 V battery flat or its fuse | Switch on, measure 12.8 V or more |
| Contactor clicks when the pack is plugged in | Water or a fault on the kill board | **Do not run.** Unplug. Open, dry, inspect |
| Allegheny: `RC LINK LOST` | Transmitter off or out of range | Transmitter back on, then move the mode switch |

**C. Start again**

- [ ] Cause named and fixed: ________________________________
- [ ] Monongahela: 12 V switch (S2) on, disconnect on
- [ ] Red button out. Handheld STOP pulled out. It shows **PRESS RESET**
- [ ] **Everybody clear. Reset is the last thing you touch**
- [ ] **Hold reset on the boat for 1 s.** The buzzer sounds
- [ ] Allegheny: closes after 1 s. Monongahela: lamp blinks, handheld shows WAIT PILOT. Arm by RC. It closes after 1.5 s
- [ ] STOP once more, to prove it. Reset again
- [ ] Judge says go. Pilot steers first. Then hand over to the computer

**No radio message can restart the boat.** From a chase boat: STOP on the handheld, come alongside, disconnect off, red button in, then start at C.

**Monongahela, navigation or roll kill:** the contactor stays open until reset is pressed, even if navigation returns (prove it in T-06). **After reset it closes by itself when the RC is armed.** So: STOP first, RC arm switch down, then approach.

<div style="page-break-after: always"></div>

## Sheet 12. Spares

**On the parts list** = bought by `bom/select.yaml`. **Add** = not on it. Second person ticks at packing.

| Boat | Spare | Number | Status | Packed |
|---|---|---:|---|---|
| both | Autopilot, with both parameter sets on two marked cards | 1 | on the list | ☐ |
| both | GNSS and compass | 1 | on the list | ☐ |
| both | RC receiver | 1 | on the list | ☐ |
| both | Kill handheld, paired and tested, **switched off** | 1 | add | ☐ |
| both | Kill board, built, coated and tested | 1 | add | ☐ |
| both | Red button and reset button | 1 each | one button set shared | ☐ |
| both | 5.2 V supply, already set | 1 | add | ☐ |
| both | Wire, lugs, plugs, heat shrink, fuse links of each size | kit | partly | ☐ |
| both | Handheld and RC batteries | 2 sets | partly | ☐ |
| A | Thruster (check left or right rotation) | 1 | on the list | ☐ |
| A | Thruster controller | 1 | on the list | ☐ |
| A | Contactor | 1 | on the list | ☐ |
| A | Pylons, pads, nylon screws | 2 / 2 / 20 | print | ☐ |
| A | Boat computer card, copied; camera and cable | 1 each | add | ☐ |
| A | 20 A links | 3 | on the list | ☐ |
| M | **Battery set, second 12S pair** (no charging on site) | 1 | on the list | ☐ |
| M | Propeller. The list has a second blank: it must be milled before it is a spare | 1 | blank on the list | ☐ |
| M | Brass shear pins, split pins | 10 / 10 | pins on the list, split pins add | ☐ |
| M | Rudder servo | 1 | on the list | ☐ |
| M | Coupling spider, shaft seal, tail cone, bushes | 2 / 1 / 1 / 3 | bushes on the list | ☐ |
| M | Class T 80 A fuse | 1 | add | ☐ |
| M | Contactor | 1 | add | ☐ |
| M | Bilge pump, hatch latches, seal strip | 1 / 2 / 1 | add | ☐ |
| both | Hull repair: glass, 5-minute epoxy, foam, tape, sandpaper | kit | from the build | ☐ |

<div style="page-break-after: always"></div>

## Sheet 13. Tools and gear

**Tools**

| ☐ | Item | ☐ | Item |
|---|---|---|---|
| ☐ | Hex keys 1.5 to 6 mm, two sets | ☐ | Multimeter and spare |
| ☐ | Sockets and spanners 7 to 19 mm | ☐ | Clamp meter |
| ☐ | Torque wrench, small | ☐ | Soldering iron, solder, flux |
| ☐ | Screwdrivers, insulated | ☐ | Crimpers, wire strippers, cutters |
| ☐ | Pliers, side cutters, tweezers | ☐ | Heat gun |
| ☐ | Feeler gauges, dial gauge | ☐ | USB cables for autopilot, controller, handhelds |
| ☐ | Files, saw, drill and bits | ☐ | Laptop, charger, spare laptop with the same software |
| ☐ | Propeller spanner, pin punch | ☐ | Cell checker |
| ☐ | Tape measure, ruler, inclinometer | ☐ | Charger, balance leads, LiPo bags |
| ☐ | Luggage or crane scale | ☐ | Thread locker, anti-seize, silicone grease |
| ☐ | Head torch | ☐ | Coating spray, contact cleaner, alcohol, cloths |

**Water and safety**

- [ ] Life jackets for all, throw line, long pole, 50 m floating line
- [ ] Closed shoes that can get wet, one pair each. Dry clothes. Gloves, safety glasses
- [ ] First aid kit, blankets, water, sun cream
- [ ] Two cones or more, extinguisher, sand bucket, tongs
- [ ] Wind meter, watch, whistle, two radios or phones in dry bags

**Allegheny**

- [ ] Garden cart: solid handle, under 36 in wide, **checked that it sinks**. Stand. Practice buoys and anchors
- [ ] Shore laptop, wired network adapter, shore radio, 100 ft extension cord
- [ ] Display adapter (HDMI) for the interview. Printed poster if used

**Monongahela**

- [ ] Two 15 lb payload blocks, each with its weight painted on. Cradle that keeps the strut clear
- [ ] Propeller and pin carried **separately**, fitted last
- [ ] Surveyed mark positions, on paper and in `software/config/pep.yaml`

**Papers**

- [ ] These sheets, laminated. Battery data sheets. Wiring drawings. Signed releases and waivers
- [ ] Entry confirmation. Student IDs. Insurance [TEAM]. Radio channel plan: 904.6 MHz and 911.0 MHz, 500 kHz wide
- [ ] Design report, white paper, risk register, test records
