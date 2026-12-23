# Review of the race boat's first power-up and stop tests

Made on 23 December 2026 against the netlist, the firmware and the autopilot parameters. Nobody has tried these steps on real hardware. The manual carries the corrections.

## Corrections to pep/docs/build-manual.md, steps 20a to 22

I reviewed the text in the working tree now. It already fixes several points of the older version: isolator board, two supplies, 10 ohm resistor, discharge check. The numbers come from the netlist, firmware, `pep.param` and `pep_supervisor.lua`. I ran the unmodified firmware on the stub hardware for items 1, 2, 8 and the handheld. Item 3 is from reading the script, not from a SITL run.

**Wrong as written, or a dead board passes**

1. **21.6.3.** The buzzer sounds as long as you hold; it does not stop by itself. Replace with: "Say "clear". Everybody answers. Hold reset until the red lamp starts to blink (about 1 s; the buzzer sounds as long as you hold). Let go and **step back from the boat**."
2. **21.6, last sentence.** With 12 V off the board forgets the reason, and on USB alone it only reports RED BUTTON. Replace with: "If it does not close, read the handheld; its bottom line names the last stop. `PRECHARGE`: under 34 V behind the precharge resistor (supply 2, fuse F2). `WAIT PILOT` stays: autopilot not armed, 50 V side off, or servo supply off. `AUTOPILOT`: permission was lost. `WELDED`: voltage still there 10 s after a stop. Do not plug in USB for this."
3. **Hold point 20, "Armed in AUTO, GNSS unplugged".**
   - AUTO is not on the mode switch. Without a mission the supervisor kills at once ("no race mission loaded"), so the row passes without testing the GNSS. In the boat, AUTO or GUIDED would run the motor on dry bushes.
   - Replace with: "Arm in MANUAL, switch to HOLD, wait 10 s: the contactor **stays closed**. Then unplug the GNSS. 10 times | T-06 | drops within 1.5 s, stays open when the GNSS is back. If it drops before you unplug, read the message: `geofence` means the race course is loaded; set FENCE_ENABLE 0 for this test and back to 1 afterwards."
4. **Hold point 20, salt spray row.** The 50 V supply is unplugged, so the contactor cannot close and "STOP still works" proves nothing. Replace the pass column with: "No click. Volts across TEST A, then across TEST B: under 0.5 V each. Hold reset: lamp blinks; STOP: lamp steady red. Rinse, dry, 50 V supply back on: it closes once and STOP opens it."
5. **New sentence above the hold point 20 table (your point c).** "**See it switch ON before you believe that it switches off.** Every line starts with the contactor closed: clack, amber lamp, 48 V or more on the outgoing side. A dead board passes every stop test." In row 1 (never clicks), add to pass: "After the 20 times arm once: it must close. Otherwise the 20 count for nothing."
6. **Row "Throttle output J6".** Replace with: "Meter on dc volts, J6 terminal 1 against 5. Armed, throttle at zero | - | 0.3 to 0.5 V. Red button in: 0 V. Arm again, STOP: 0 V."
7. **Row STOP, "film handheld and contactor lamp".** The lamp shows the receiver's command; with a welded contactor it goes red too. Replace with: "Film the handheld and a **test LED on the outgoing side of the contactor** (LED with 10 kohm 1/2 W in series) in one picture". This works on the table only. In the boat the controller's capacitors keep the LED lit, so there listen for the clack.
8. **Row "Autopilot halted".** A restarted autopilot comes back disarmed, so this never tests today's latch. Add a row: "Disarm by radio control, then arm again without touching reset, 5 times | T-06 | drops at once, **stays open** after the second arming."
9. **Row "50 V supply off, then servo supply off".** With 50 V off, the meter reads 0 V whatever the contactor does. Replace with: "Armed: 50 V supply off. Then armed again: servo fuse F5 out | - | you hear it drop, lamp red. Supply or fuse back: 0 V on the outgoing side, stays open."
10. **Hold point 21, order.** The motor turns (T-08, T-19, direction) before the stop chain is proven in the boat. Move the last line up, above "Throttle cut and STOP", as: "**Stop here. Repeat hold point 20 in the boat, without the salt spray. The motor does not turn before every line passes.**"
11. **20a.3 against step 22.** 20a mounts the controller; step 22 sets it "on the bench before the controller goes in". End 20a.3 after "Screw the plate to its bearers, port." and add: "The controller goes on in step 22, after its settings: thin film of thermal paste, its own screws. Then ohms from the metal plate to each of its two battery leads: over 1 Mohm*. Less: stop and ask."

**Missing steps and protection**

12. **21.3, before flashing.** "**The small converter on the kill board first:** radio board out of its sockets, 12 V on, limit 0.1 A, turn the converter to **5.0 V**, 12 V off. Only then fit the radio board. Any other voltage can destroy it. **Antenna on every radio board before it gets power.**"
13. **21.3 (your point b).** "Build and test the handheld now: [electrical guide](../../shared/electrical/README.md), section "The stop handheld". 2 people, 4 h."
14. **21.5, wire list.** C1 to C14 are not enough. "Use every wire of `harness.csv` except P1 to P3, P5, P7 to P10, G12 to G14, H14 and H15. Supply 2: plus on the input of the main disconnect, minus on shunt terminal B. Order on: 12 V, then 50 V. Order off: STOP, 50 V, then 12 V."
15. **21.6.4.** "Radio control on, throttle centred, mode MANUAL. Arm. After every stop the autopilot disarms itself: switch down, reset, switch up. It also disarms if the contactor has not closed 5 s after arming."
16. **TEST A and TEST B row.** "Press with a plastic or wooden stick, one hand only: bare terminals with 50 V are on the same board."
17. **21.5, supplies bullet.** "**One earthed thing at a time.** Laptop, debugger, oscilloscope and some bench supplies tie their minus to earth. Never one on the 12 V side and another on the 50 V side. Oscilloscope clip only on the 50 V minus." After "water must run on the bushes": "Mains supplies and laptop on a dry table away from the hose, on a GFCI outlet. Hatch closed."
18. **22.1, add.** "The 12 V battery goes in last, both plugs taped. It stays unplugged until First power-up, line 9."
19. **22.2, add.** "**There are two minus sides and both are black.** Yellow tape on both ends of P6, P7, C5, C7, C12, G13, N25, N26: 50 V side. A yellow one never goes to the 12 V minus bar. Five lugs meet on the outgoing stud of the contactor: the 8 AWG lug first, flat on the copper, small ones on top." `harness.csv` now carries the tape note.
20. **22.4, add.** "The pack gets the half whose contacts sit in **holes**: no live metal to touch. Cap on it at once. Do it at storage charge." The limit "18 to 25.2 V" becomes "**21 to 25.2 V**. Below 19.8 V: do not use or charge that pack, ask."
21. **22.5.** The claim "the only unfused positive wire" is false, and it came from my netlist. Replace the last sentence with: "Two shorts no fuse can see: P1 to P6 at the lower pack, P2 to P3 at the upper pack (both red). Double sleeve P1. Give P2, P3 and P6 a sleeve of their own."
22. **22.10.** The pump runs before the first power-up checks. Replace "Try it" with: "Try it **before** you splice it, its two wires straight on a bench supply, 12 V, 5 A".
23. **Controller settings, add.** "Afterwards switch the supply off and wait until the controller's plug reads under 5 V: there is no bleed resistor on the bench." And: "**Read all values back after every motor detection too:** the wizards can write their own limits, battery regeneration included."
24. **First power-up:**
    - Line 4, before switching on: "Check the polarity at the plug with the meter twice." "Current well under 1 A" becomes "about 0.3 to 0.6 A".
    - Line 5: "12 V switch OFF, plug the servo in, fingers away from the rudder arm, switch ON."
    - Line 8: "Switch everything off, unplug **both** bench supplies and put them away. Wait 30 s. Meter at the controller: under 5 V. Only then connect the motor leads."
    - Line 9, the reason and warning (your point a): "Upper pack first, lower pack last. **The other way round, one contact of the open upper plug carries 25 V.**" "If it does [click]" becomes "red button in, disconnect OFF, lower pack out".
    - Line 10, add: "Caps on all plugs. Wait 30 s, under 5 V at the controller, before a hand goes to the controller, the motor leads or the shaft."
    - New line: "**Stop at once** (red button, disconnect OFF, 12 V switch OFF) for: a click nobody asked for, a supply at its limit, smell, smoke, anything warm, a lamp that does not match the text. Do not try again before you know why."
25. **Hold point 21:**
    - 12 V rail: "At rest 12.8 V or more: below that the autopilot refuses to arm. 11.4 V* or more with the contactor closed".
    - "0 V at the controller": add "then armed: pack voltage at the same two points, otherwise the meter lead is off".
    - Motor direction: "power off" becomes "packs out, under 5 V at the controller".

**Answers to your three additions**
- **(a) Yes, one case is live.** With only the lower pack in, the upper harness plug has one contact at 25 V, behind the 80 A fuse. With only the upper pack in and the disconnect OFF, the lower plug is dead. The manual has the right order in and out, but no reason or warning (item 24). RoboBoat: with one pack in, both contacts of the other plug are live at 16.8 V. Both are now in the shared README.
- **(b) It was nowhere.** Only the pin table and flashing were in `firmware/README.md`. I wrote "The stop handheld" in `shared/electrical/README.md`: parts, wiring, 7 steps, a 6-line bench test. Most of the displays and lamp states in the test match the firmware run on stub hardware. The build itself is untested.
- **(c) See items 3 to 9.** The README launch check and bench tests now also start with ON.

## For other owners
- **`docs/07-operations.md`, sheet 4:**
  - "AUTO on the stand": use HOLD; AUTO runs the motor on dry bushes.
  - "Tilt by hand in AUTO": the damper does nothing below 1 m/s. Use `python -m pep.checklist <port> --bench`, disarmed.
  - "Tilt past 25 degrees: throttle shuts" cannot show on the stand; that guard works only above 7 m/s. The 45 degree cut does work there.
  - Pack order in and out is missing.
- **`docs/05-test-plan.md`:** T-02 films the lamp (item 7), T-06 says AUTO (item 3), T-01 reads 0 V with no supply on the 50 V side.
- **`docs/06-risk-register.md`:** "2 of 6 capsized" is now 1 of 6.
- **BOM:** the two handhelds' STOP buttons are missing. `estop_button_2nc` is bought once (a 2-pack), and both go on the boats. A second pack is needed, $11.99.
- **Software owner:** does the autopilot arm in a workshop with the race fence loaded? I could not check that.
