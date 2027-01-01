# Design notes

The detailed engineering record: changes, fits, strength and check results. Start with the
[main README](../README.md) for an overview. File names below are relative to `mechanism/`.

"DrumToleranceFix" is the working name of the final version. "RotatingDrumTolerance" is the smaller first print
it grew from; its dimensions are kept in [`first-print/design.py`](../first-print/design.py) for comparison.

The final version is the first print made **2× bigger**, with the
three points from its review fixed, a longer knob, and the crank held steady. It has the same joints, fits and timing,
plus two small new pins (17, 18).

- **Size, everything moving:** 219.3 × 151.8 × 156.7 mm (length × front-to-back × height). The limit is the
  400 × 250 × 250 mm box less 2 mm on each side, and it would also fit a 250 mm cube.
- **Every part is new** compared with RotatingDrumTolerance, so print all of it (list below). Nothing in
  `RotatingDrumTolerance` was touched: all 164 of its files hash the same as before.

## Latest change: the crank held steady (reprint 11 and 13, print the new 17 and 18)

**Print these four.** They are the only parts that differ from the version before:

| Part | Status | STL | Print |
|---|---|---|---|
| 11 Crank arm (thrust ring, handle pin hole) | reprint | `stl\11_crank_arm_x1.STL` | rear face on the bed, hub up, 100 % infill |
| 13 Geneva driver / handle (thrust face, handle pin hole) | reprint | `stl\13_geneva_driver_x1.STL` | base plate on the bed, 100 % infill, supports under the handle arm only |
| 17 Crank pin (the pin at C, short tail) | **new**, 1 + 1 spare | `stl\17_crank_pin_x2.STL` | lying on its flat, 100 % infill |
| 18 Handle pin (ties the handle to the crank) | **new**, 1 + 1 spare | `stl\18_handle_pin_x2.STL` | lying on its flat, 100 % infill |

Everything else stays, including the coupler (12). Every other SLDPRT and STL is byte for byte as before (hash check).
The old snap pin at C becomes a spare for J and the A joints.

**What went wrong in the print:**
- **The crank arm hangs on one 7.2 mm bearing** in the front post (a 14.0 mm hub in a 14.5 mm hole), so it can tilt up to 4°.
- **Nothing held it in front.** The handle only pushed it: its D socket slides off the key. So the crank could also slide back 1.6 mm, until the 0.4 mm gaps behind it closed (crank to coupler, coupler to rocker, rocker to carriage, carriage to rod P's stop).
- **The pin at C hit the drum.** Its tail (lip and lead-in, 3.1 mm behind the coupler) was only 0.5 mm from the drum plate. In the worst case the crank could move it back 3.0 mm.
- **That is the "1 mm of room" seen in the print.** The J pin is the same pin with the same 0.7 mm of designed play, and it's fine, because the front rocker is held through the carriage. The crank is the only link with nothing on its far side.

**What changed:**
- **Handle pin (18):** a Ø4 snap pin, the first print's size, 2 mm off the axis.
  - It runs from the handle's front face, through the handle, the D key, the crank's hub and arm. Its lip clicks into a pocket in the back of the crank arm, out of the coupler's way.
  - Now the handle can't come off, and the handle (in front of the post) and the crank (behind it) clamp the post between them.
  - It sits snug in 4.1 mm holes. Pulling the knob with 10 N puts 1.3 MPa on it, a margin of about 40×.
- **Thrust faces:** the crank arm has a 0.2 mm ring round its hub on its front face, and the handle's base plate is 0.2 mm thicker at the back. Each now runs 0.2 mm from the post instead of 0.4.
- **Crank pin (17):** the snap pin with a short tail. The lip has the same catch but is half as long, and so is the lead-in. Its end is now **1.9 mm** from the drum plate (0.5 before). Grip, end play and running fit are as at J, which is fine.

**Result** (a new check, which fails on the old design and passes on this one):
- **Sliding:** the crank can slide back 0.4 mm (it was 1.6) and forward 0.2 mm.
- **Tilting:** it tilts 0.6° at most (it was 4°).
- **The pin at C:** its end moves back at most 0.6 mm toward the drum, so 1.3 mm of room is always left (before: 3.0 mm of movement into 0.5 mm).
- **Wobble:** the C end now moves about 1.0 mm front to back between its extremes (up to 4.8 before).

**Fitting it to a model that is already built:**
1. Take the model apart back to step 5: reverse steps 11 to 5 of the guide. Take off the wheel pin, the wheel and spacer, and the handle. Take out the drum (the stub axle first), the pin at J, then the crank arm and coupler. Finally take the old pin at C out of the crank arm and coupler.
2. Build steps 5 to 11 again. Use the new crank arm, the existing coupler and the new crank pin (17) in step 5. In step 9, slide on the new handle, then push the handle pin (18) in until it clicks.

The handle pin clicks into the back of the crank arm, so like the wheel pin it doesn't come out easily. Keep the spares.

**Checks:**
- **check_motion: PASS.**
  - The new crank check fails on RotatingDrumTolerance and passes here.
  - The thrust faces sit at 0.2 mm as designed.
  - No overlaps, nothing closer than 0.5 mm that shouldn't touch, and every running fit at 0.25 mm.
  - The thinnest walls: 1.18 mm in the handle pin's prongs (like the other pins'), 1.61 mm in the handle at its pin hole, 1.87 mm in the crank arm.
- **SolidWorks:** the four new parts built with 0 failed features and one body each. The assembly check passed 21 steps with 0 failed:
  - 19 components and 39 mates, none with errors;
  - every part exactly in place through a driven full turn and after reopening;
  - no interference at 87 crank angles, run in 3 SolidWorks sessions, each made after the last design change;
  - the swept envelope unchanged at 219.3 × 151.8 × 156.7 mm.
- **Hashes:** only `11_crank_arm` and `13_geneva_driver` changed (SLDPRT and STL), and `17_crank_pin` and `18_handle_pin` are new. The other 34 files are unchanged.
- **Assembly guide:** the text of `ASSEMBLY_GUIDE.md` is up to date, but its pictures were rendered before this change, so they show the previous crank. `python make_guide.py` (about 9 minutes, needs SolidWorks) renders new ones.

## Earlier change: a longer knob on the crank handle (part 13)

The review asked for a handle that is easier to grab, with nothing else changed.

**Reprint only `stl\13_geneva_driver_x1.STL`.** Every other SLDPRT and STL is byte for byte as before (hash check).

- **What changed:** the knob is **35 mm long**, front to back (it was 10 mm). That's long enough to hold between your thumb and two fingers.
  - The knob is a hand-sized length, so it isn't scaled with the model.
  - Its diameter (13 mm) and its distance from the crank axis (26 mm) stay the same.
- **What stays the same:** the knob's lowest point doesn't move, so the finger room under it is still **30.0 mm**. The handle still passes 2.00 mm in front of the Geneva wheel.
- **Why not a longer crank arm:** a longer arm would swing the knob in a bigger circle, lower down. The base would then have to grow again to keep the finger room, so that would mean reprinting it too.
- **Size:** the knob now sticks out 25 mm further toward you, so the mechanism is 151.8 mm front to back (it was 126.8).
- **Strength,** with 10 N across the knob's outer end:
  - the knob's root on the handle arm: **18.5×**. It stands upright in the print, so its layers run across it.
  - the crank hub where it leaves the front post: **14.5×**. It's now bent from 55.8 mm in front of the post.
- **Printing:** the driver now stands 55.4 mm tall (base plate down, knob up), at 100 % infill, with supports under the handle arm as before. The knob itself needs none.
- **Swapping it in a built model:**
  1. Turn the handle until the knob points down; the drive pin then points up at the wheel's centre.
  2. Pull the wheel pin (16) out by its head. If its lip won't pass back through the drum plate's catch, pinch its split end through a drum window.
  3. Slide the Geneva wheel (10) forward off the drive pin, and keep the spacer (9).
  4. Pull the old driver off the D key and push the new one on, flat on flat.
  5. Do steps 10 and 11 of the guide again.
- **Stability:** pushing down on the knob's middle now tips the mechanism forward at 5.3 N (it was 7.9 N), so hold the base while you crank, as before.

## Earlier change: the first three review points

### 1. The transfer plate now reaches the drum face
**Why it stopped short:** in RotatingDrumTolerance the plate's face stopped **5.72 mm** short of the drum flat
at its closest (crank 194.6°, drum at rest). Over the platform the gap was only **2.54 mm**.
- At the platform, gravity helps: the carriage hangs down through the play in its joints (0.25 mm in each
  of O, C, J, M and the A pins) and the plate lands.
- At the drum, nothing pulls the plate toward the face, and 5.72 mm is more than the play. So it stopped short.
- At both ends the plate reaches the same distance from rod P (the carriage swings 90° about it). But the
  drum flat is 38.8 mm (×2) from P, while the platform is only 35.6 mm (×2) below it. A longer carriage alone
  would therefore have driven the plate into the platform.
- No check caught it: the old check reported the 5.74 mm gap but never tested it.

**What changed** (only the carriage 05 and the base 01, which are reprinted anyway):
- **Carriage (05):** the plate stands **10.94 mm further from A** than 2× the old one (A to plate face 20.25 → 31.19 mm). The bars and end walls lengthen with it; the slots, A holes and tail don't move.
- **Platform (part of 01):** the top is **8.40 mm lower** than 2× the old one (13.50 → 5.10 mm above the old rail bottom), so the plate still lands 2.54 mm above it.
  - The ribs under it were re-spaced so no bridge is longer than 9 mm (2× the old spacing would have been 16 mm).
  - The cross rail under P now stops inside the platform, so the longer bars pass over it.

**Result:**
- **At the drum:** the plate face stops **0.50 mm** from the drum flat at its closest (crank 194.6°, drum at rest).
- **At the platform:** it stops **2.54 mm** above the platform at crank 14.3°, as on the printed model.
- **Will it touch?** Taking every running clearance the same way, the plate can move **2.16 mm** along the bar. That is far more than 0.5, so in the print it reaches the face, but in the model it is never forced into it.
- **While the drum turns,** the plate stays 55 mm clear of the drum's swept circle.

### 2. The crank handle clears the table
**Why:** the knob's lowest point was **2.2 mm** above the table, so the finger holding it jammed. Scaling
alone doesn't help: at 2× it would be 4.4 mm.

**What changed:**
- **Base (01) only:** it stands **25.6 mm taller**. Its side frames, cross rails and platform ribs reach down to the table, and nothing else moves relative to the base.
- **Arches between the feet** save plastic. They have 45° roofs, so the base still prints upright with no supports.

**Result:** **30.0 mm** between the table and the lowest point of the knob (crank 14°), which is the
`FINGER_CLEAR` asked for.

### 3. Twice the size
`K = 2.0` in `design.py`. The rule for each kind of number:
- **Scaled by K:** every position, length, thickness and diameter.
- **Not scaled:** the fits and clearances: RUN 0.25, GAP 0.4, SLIDE 0.1, the 0.05 snug fits, SPIGOT 0.15, LOCATE 0.1, POCKET 0.15, END_PLAY 0.3, the 2.0 handle gap, and the small clearances written as offsets. So every joint fits as in the print that works.
- **Snap lips** (rod P, the snap pins, stub axle and wheel pin) scale from their hole. The catch is 0.6 mm per side (was 0.3) and the lead-in steps scale too. The prongs therefore bend as far, relative to their size, as on the printed ones.
- **Scale audit:** `check_motion.py` lists all 150 constants against RotatingDrumTolerance's. 73 are 2×, 21 unchanged (fits, clearances, angles) and 56 derived (a scaled size plus a fit, the front-to-back stack, fix 1). None is unexplained.
- **Timing and linkage:** unchanged. The drum indexes for crank 306.5–81.5°, the plate is on the platform at 14.2° and at the drum at 192.8°, and the minimum transmission angle is 42.2°.
- **Tolerance test (T0):** reprinted at the new sizes. The octagon-socket row, unused since the lugs-and-ribs change, is now a **rib-notch row**: T3 has a rib to try in it.

## Where this differs from the brief

1. **One clearance had to scale: the Geneva driver's relief (part 13).** The relief is the cut-out in the locking disc that lets the wheel's rim pass during the index.
   - It was 0.5 mm bigger than the wheel. With that 0.5 unscaled, the rim came within **0.07 mm** of the driver at crank 21°.
   - The rim sweeps past the relief's edge on a path that strays from the relief circle in proportion to the size. That spot was 0.29 mm on the printed model and halves to 0.07 at 2×.
   - The margin is now 1.0 mm (2 × 0.5). The closest the driver and wheel come is the drive pin in its slot, 0.25 mm, as before.
2. **The plate gap is measured at the closest approach.** That is crank 194.6°, where the rocker turns back, not 192.8° where the carriage is exactly level. The old check measured at the level moment (5.74 mm), which would have left the plate 0.47 mm from the drum here.
3. **The platform's ribs were re-spaced**, as described under fix 1, so its bridges stay under 9 mm. This is in the base, which changes anyway.
4. **Play estimate at the platform:** 2.15 mm, a little under the 2.54 mm gap. On the printed model the plate does land, so the printed links and pins flex more than this estimate counts. 2.54 was kept, as the brief says.
5. **Printability at 2×, reported and not changed** (the brief allowed no other shape changes):
   - **13 driver: the handle arm hangs 21 mm over air** when printed base plate down (11 mm on the first print). It sticks out sideways past the locking disc. **Print 13 with supports under the arm only**: paint them on, or block them everywhere else. A 45° web under the arm would remove the need for them.
   - **07 drum shell:** the window tops bridge 16 mm (8 mm before). Most printers bridge that cleanly in PLA; slow the bridge speed if yours sags.
   - **13 driver:** the floor over the D socket bridges about 12 mm.
6. **Stability (reported, as asked):**
   - The mechanism weighs about 500 g printed solid, roughly half that at 25 % infill.
   - Standing free, it slides at about 1.5 N at the knob. With the longer knob, a 2.1 N pull up on the knob's middle lifts its front, a 4 N sideways push at the top of the turn tips it over sideways, and 5.3 N pushing down tips it forward.
   - So hold the base with your other hand while you crank, as with the small one (which weighed an eighth as much and tipped at an eighth of these forces). The base is no larger underneath, and nothing is under the handle.

## What to print

Print the **tolerance test first**: `stl\T0_tolerance_test_x1.STL`.
- **What it is:** the three test pieces in one job, 166 × 132 mm on the bed.
- **How to use it:** print it with the small pins (06, 15, 16 and rod P). Try each pin and peg in its row (see the table in the assembly guide); the middle hole or notch in each row is the design size.
- **If a row fits differently:** change that fit in `design.py` before printing the big parts.

T2 is a big solid block (73 cm³). Print it at 15 % infill: only its holes matter.

| No. | Part | Qty | Print face on the bed | Infill | g (solid) | STL |
|---|---|---|---|---|---|---|
| 1 | Base | 1 | upright, on its feet | 25 % | 241 | `01_base_x1.STL` |
| 2 | Rocker, front | 1 | rear face (hub up) | 100 % | 20 | `02_rocker_front_x1.STL` |
| 3 | Rocker, rear | 1 | front face (hub and pin recess up) | 100 % | 13 | `03_rocker_rear_x1.STL` |
| 4 | Rod P | 1 | lying on its flat | 100 % | 6 | `04_rod_P_x1.STL` |
| 5 | Carriage (transfer bars and plate) | 1 | plate's outer face (bars upright) | 25 % | 23 | `05_carriage_x1.STL` |
| 6 | Snap-fit pivot pin (J and both A) | 3 + 2 spare | lying on its flat | 100 % | 1 each | `06_snap_pin_x5.STL` |
| 7 | Drum shell | 1 | floor | 25 % | 63 | `07_drum_shell_x1.STL` |
| 8 | Drum front plate (4 ribs) | 1 | plate (spigot and catch up) | 100 % | 38 | `08_drum_front_plate_x1.STL` |
| 9 | Drum spacer | 1 | either end | 100 % | 3 | `09_drum_spacer_x1.STL` |
| 10 | Geneva wheel with hub and lugs | 1 | front face (hub up) | 100 % | 34 | `10_geneva_wheel_x1.STL` |
| 11 | Crank arm with hub (thrust ring, handle pin hole) | 1 | rear face (hub up) | 100 % | 8 | `11_crank_arm_x1.STL` |
| 12 | Coupler | 1 | rear face | 100 % | 8 | `12_coupler_x1.STL` |
| 13 | Geneva driver with handle (35 mm knob, thrust face, handle pin hole) and drive pin | 1 | base plate (pin and knob up), **supports under the arm** | 100 % | 32 | `13_geneva_driver_x1.STL` |
| 15 | Drum stub axle | 1 + 1 spare | lying on its flat | 100 % | 1 each | `15_stub_axle_x2.STL` |
| 16 | Wheel pin | 1 + 1 spare | lying on its flat | 100 % | 3 each | `16_wheel_pin_x2.STL` |
| 17 | Crank pin (C, short tail) | 1 + 1 spare | lying on its flat | 100 % | 1 each | `17_crank_pin_x2.STL` |
| 18 | Handle pin (ties the handle to the crank) | 1 + 1 spare | lying on its flat | 100 % | 0.5 each | `18_handle_pin_x2.STL` |
| T0 | Tolerance test (T1, T2, T3) | 1 | as laid out | 25 % (T2 15 %) | 160 | `T0_tolerance_test_x1.STL` |

There is no 14: the drive pin is printed with the driver.

**How much plastic:** the mechanism is about 400 cm³, about 500 g of PLA if printed solid. At the settings
below, expect roughly 250–300 g, plus the test print.

**Print order:** first T0 with the small pins. Then the base, which is the longest print and 200 × 96 mm on
the bed, standing 123 mm tall. The rest can go in any order.

**Print settings:**
- PLA with a 0.4 mm nozzle; PETG is better for the snap pins.
- 0.2 mm layers; 0.16 mm for the pins, the wheel and the driver.
- 3 walls and 25 % infill, but 100 % for every pin, rod P, the links, the hubs (02, 03, 10, 11), the drum plate and the driver.
- No supports, except under the driver's arm (see above).
- A brim on the base and the carriage.

## Strength: 10 N at the knob

The same load case as before:
- **The load:** 10 N at the knob, with whatever it drives jammed at its worst position.
- **Friction:** μ 0.3 limits the jam forces.
- **What PLA can take:** 55 MPa along the filaments, 30 MPa across the layers.
- **What's new:** the weight of what each part carries is added, because parts weigh 8× as much at this size.

At 2× the parts are 8× stiffer in bending but the knob's torque only doubles, so margins grow by about 4×.

| Part | RotatingDrumTolerance | DrumToleranceFix |
|---|---|---|
| 04 rod P (plus the carriage's weight) | 4.6× | **20.5×** |
| 10 wheel hub where it leaves the front post (new row: the Geneva force, plus the wheel's and the drum's weight) | not checked | **10.0×** |
| 13 drive pin, printed with the driver | 2.4× | **10.1×** |
| 15 drum stub axle (plus its share of the drum's weight) | 3.4× | **14.3×** |
| 02 front rocker hub | 3.1× | **13.3×** |
| 03 rear rocker hub | 12× | **52.6×** |
| 10 lugs / 08 ribs, drive to the drum, mid-index | 3.05× | **10.65×** |
| the same, at the slot entry (only friction holds the crank) | 0.61× | **2.14×** (the hub tube itself 3.85×) |
| 17 crank pin at C (the snap pin's section), carriage jammed at the toggle / away from it | 0.5× / 1.1× | **2.0× / 4.4×** |
| 18 handle pin, 10 N pulling the knob (tension in its split shank; latest change) | | **about 40×** |
| 13 knob at its root (10 N across its outer end; latest change) | not checked | **18.5×** |
| 11 crank hub at the front post, bent by that knob force (latest change) | not checked | **14.5×** |

Two margins are below 3×:
- **The snap pin at C at the toggle (2.0×).** It was 0.5× before and wasn't redesigned, as the brief said. Turning the handle normally takes far less than 10 N.
- **The lugs and ribs at the slot entry (2.14×).** That is a jammed drum with the pin just entering a slot, the worst case there is.

## Fits (the same values as RotatingDrumTolerance, at the new sizes)

| Fit | Where | Design | Clearance |
|---|---|---|---|
| Hub in a post bearing | crank hub at O, wheel hub at W, rear rocker's hub at M | Ø14.0 in Ø14.5 | 0.25 radial |
| Big hub in the front post | front rocker's hub at M | Ø21.0 in Ø21.5 | 0.25 radial |
| Rod P sliding in a slot | carriage on rod P | 8.5 slot | 0.25 per side |
| Drum on its stub axle | drum floor and hub on the stub | Ø8.0 in Ø8.5 | 0.25 radial |
| Geneva pin in a wheel slot | drive pin | 8.5 slot | 0.25 per side; 0.62 to the slot bottom |
| Locking disc in a locking arc | driver crescent, wheel | R 11.30 in R 11.60 | 0.30 |
| Wheel rim past the driver relief | | | 1.0 at mid-index (scaled, see above) |
| Snap pin in a link | J, A front, A rear; and the crank pin (17) at C | Ø8.0 in Ø8.5 | 0.25 radial, 0.3 end play; lip Ø9.7 catches 0.6 per side (17: its lip and lead-in are half as long, so its end stays 1.9 mm from the drum) |
| Handle pin (18) in the handle and the crank | Ø4.1 holes, 2 mm off the crank axis | Ø4.0 in Ø4.1 | 0.05 radial (snug; head and lip hold it), 0.2 end play into a pocket in the crank arm's back |
| Snap pin head in its recess | | Ø12.8 in Ø13.2 | 0.2 |
| Printed pin located in a printed hole | rod P and the stub axle in the base | Ø8.0 in Ø8.1 | 0.05 radial (snug; heads and lips hold them) |
| D heads in D recesses | rod P, stub axle | | 0.15 per side |
| Drive pin's root collar in a wheel slot | | Ø8.2 in an 8.5 slot | 0.15 per side |
| Crank handle (arm and knob) in front of the Geneva wheel | | | 2.0 front to back |
| Wheel pin through the wheel and the catch | | Ø8.0 in Ø8.5 | 0.25 radial |
| Drum spacer on the wheel hub | | Ø14.5 bore on Ø14.0 | 0.25 |
| D key (crank to handle) | | socket bigger per side | 0.05 (snug: no tilt) |
| Wheel's lugs between the drum plate's ribs | wheel to drum | 2.8 ribs in 2.9 notches; Ø14.0 lugs in a Ø14.2 hole | 0.05 per side (the drum turns at most 0.42° on the wheel each way; it was 0.84°) |
| Drum front plate spigot | in the shell | | 0.15 per side (snug) |
| Front-to-back gaps between neighbouring moving faces | everywhere | 0.4 | at least 0.3 accepted |
| Thrust faces on the front post (latest change) | crank arm's ring behind it, handle's base plate in front | 0.2 | 0.2 each side: the crank slides 0.4 back / 0.2 forward and tilts 0.6° at most |
| **Plate face to the drum flat** (new) | drum at rest | 0.5 | the joint play (2.16) lets it touch |
| Plate face above the platform | carriage vertical | 2.54 | as on the printed model |
| Parts that shouldn't touch | over the full cycle | at least 0.5 | closest: the plate at the drum (0.50, by design), then the coupler over the base (1.96) |

## Link lengths and pivots (mm)

| | |
|---|---|
| Ground pivots | P (0, 84.60), M (45.90, 38.70), O (120.60, 36.90), W (120.60, 84.60) (X along, Z up; the table is at Z −25.6) |
| Ground link O–M | 74.72 |
| Crank O–C | 20.34 |
| Coupler C–J | 71.73 |
| Rocker M–J / M–A | 28.80 / 45.90, 150° apart (bell crank) |
| Carriage | A to the plate face 31.19 (fix 1), plate 33.3 × 38 × 4; rod P travels 19.01–45.93 mm from A in the slot |
| Geneva | centre distance O–W 47.70, pin circle radius 18.25, 8 slots 8.5 wide, wheel radius 44.55 |
| Drum | 85.95 across flats (corners at radius 46.52), 61.6 long |
| Crank handle | knob Ø13 × 35 long at radius 26 (the knob was 10 long before the latest change) |

## Checks

From `check_report.txt` (geometry, every 1–2° of a full crank turn) and `build_log.txt` / `mate_check.txt`
(SolidWorks):

- **check_motion: PASS.**
  - **The review points:** each check fails on RotatingDrumTolerance and passes here.
    - **Plate to the drum flat:** 5.72 mm before, 0.50 mm now.
    - **Finger room:** 2.2 mm before, 30.0 mm now.
  - **Scale audit:** OK. **Timing and kinematics:** identical to RotatingDrumTolerance.
  - **Print bed:** every part, standing on its print face, fits 220 × 220 × 250. The biggest is the base: 200 × 96 on the bed, 123 tall.
  - **Clearances:** 0 overlaps, and no pair closer than 0.5 mm that shouldn't touch. Every running fit is 0.25 mm (0.23–0.24 where sampled on curves), and every front-to-back gap is 0.3 mm or more.
  - **Crank handle:** at least 2.00 mm from the Geneva wheel all the way round.
  - **Wheel-to-drum drive:**
    - The lugs lock within 0.42° each way, 2.55 mm deep.
    - The plate spigot locks within 0.53° each way.
    - The drum turns at most 0.95° on the wheel each way.
    - The test still tells a key that locks from one that doesn't: the D key locks, the old octagon key turns 15° free.
  - **Walls:** the thinnest in any part is 2.13 mm (minimum 1.2).
- **SolidWorks build: 40 steps, 0 failed** (the full build). For the longer knob, only the driver was rebuilt (`--only geneva_driver`): 10 features, 0 failed, 1 body, 24,830 mm³. Then the assembly was re-verified: 21 steps, 0 failed.
  - Every part is one body with no failed features. There are 18 components and 36 mates, none with errors.
  - Every component sits exactly where design.py puts it (worst 0.0000 mm / 0.0000°):
    - right after mating;
    - at every 3° step of a driven full turn;
    - after save, close and reopen;
    - after moving the crank and back.
  - **Interference detection** at 87 crank angles found none. That includes 1° steps through the Geneva pin's entry and exit, through the plate at the drum face (crank 185–200°) and on the platform (crank 8–20°).
    - With the longer knob, a single SolidWorks session passed the 6 GB limit partway through, because each interference check keeps about 100 MB.
    - The 87 angles were therefore checked in 3 fresh sessions (29 each, at most 3.2 GB), and the full check combined them: `build_solidworks.py --interf-chunk i/3`, then `--interf-chunks 3`.
  - **Swept envelope** of the real bodies: 219.32 × 151.80 × 156.72 mm (126.80 deep before the longer knob).
  - **Lug backlash test** (a two-part test assembly): no interference at the drum plate's place or 0.12° either side of it. At 0.92°, which is 0.5° past the 0.42° backlash, the lugs and ribs interfere (0.78 mm³).
  - **Memory:** each run started its own SolidWorks session and closed it afterwards.
- **Hashes:** all 164 files in `RotatingDrumTolerance` (every subfolder) are byte for byte as before.

## Files

| File | What it is |
|---|---|
| `design.py` | all the geometry; `K`, `FINGER_CLEAR`, `PLATE_DRUM_GAP`, `PLATE_PLATFORM_GAP`, `ENVELOPE` and `PRINT_BED` at the top |
| `check_motion.py` | the geometry checks, including the review points proved both ways, the scale audit and the print-bed check |
| `build_solidworks.py` | builds `parts\`, `stl\` and `DrumToleranceFix.SLDASM`, then checks it in SolidWorks |
| `make_guide.py`, `guide_studio.py`, `pngio.py` | the assembly guide (`ASSEMBLY_GUIDE.md`) |
| `check_report.txt` / `.json`, `build_log.txt`, `mate_check.txt` | the results above |

To try another size, change `K` in `design.py`, then run `check_motion.py`, `build_solidworks.py` and
`make_guide.py`.
