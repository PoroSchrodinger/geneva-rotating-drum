# Assembly guide

Everything is printed, so there are no screws to buy. Allow about 30 minutes. Part numbers match the STL file names.

> [!NOTE]
> The pictures were made before the last design change. They show the earlier crank arm and pin in step 5, and they leave out the handle pin (18) in step 9. The text is up to date, so follow the text.

![All the parts pulled apart](guide/figures/overview.png)

## Before you start

1. Print the tolerance test, [`T0_tolerance_test_x1.STL`](stl/T0_tolerance_test_x1.STL), together with the small pins, and check the fits in the table below.
2. Trim off brims and stringing. Pay attention to the holes and the mouths of the wheel's slots.
3. If a hole is tight, turn an 8.1 or 8.5 mm drill through it by hand. Use a round file for the larger hub holes.

| Test piece | Row | Used for | What should fit |
|---|---|---|---|
| T1 | 8.1 hole (first row) | spare row: the locating fit printed vertical (T2's first row is the one used) | - |
| T1 | snap pin hole (8.5, 12 mm thick) | every pivot pin (06); the drum on its stub axle (15) | the spare snap pin clicks in and turns freely; the stub axle turns freely |
| T1 | wheel pin hole (8.5) | wheel pin (16) through the wheel and the drum plate's catch | the spare wheel pin slides in and its lip clicks out the far side |
| T1 | D socket | crank handle on the crank arm's D key | T3's D key slides in without play |
| T1 | rib notch (2.9 wide, last row) | the drum plate's ribs between the wheel's lugs | T3's rib slides in without play |
| T2 | locating hole (8.1, horizontal) | rod P (04) and the stub axle (15) in the base | the pin goes in with a light push and sits snug |
| T2 | slot width (8.5, horizontal) | rod P in the carriage slots | rod P slides freely |
| T2 | hub bearing (14.5, horizontal) | crank and wheel hubs, rear rocker's hub | T3's 14 mm peg turns freely |
| T2 | big hub bearing (21.5, horizontal) | front rocker's hub in the front post | T3's 21 mm peg turns freely |

In each row, the middle hole or notch is the design size.

## 1. Drum

Push the front plate into the shell, octagon to octagon, until it sits flat. It is a snug fit; once the drum is in the frame, the frame holds it together. The 4 ribs in its centre hole take the wheel's lugs in step 10.

![Step 1: drum](guide/figures/step_drum.png)

## 2. Rockers into the posts at M

Push the front rocker's big hub forward into the big hole at M in the front post, and the rear rocker's hub backward into the rear post (its pin recess faces back). They hang loose until the carriage goes in.

![Step 2: rockers into the posts at M](guide/figures/step_rockers.png)

## 3. Carriage on rod P

Lower the carriage between the posts with its slots at P. Push rod P (04) in from the back of the rear post, through both slots and the front post, until its lip clicks out at the front; turn it so its D head drops into the recess.

![Step 3: carriage on rod P](guide/figures/step_carriage.png)

## 4. Pin the carriage to the rockers

Line up the round holes at A. Push one snap pin in from the front and one from the back until each clicks.

![Step 4: pin the carriage to the rockers](guide/figures/step_pins_A.png)

## 5. Crank arm and coupler

Lay the coupler (shallow recess up) under the crank arm (deep recess up) and snap the crank pin (17, the snap pin with the short tail) down through the deep recess.

![Step 5: crank arm and coupler](guide/figures/step_crank_sub.png)

The crank pin (17) has a shorter tail than the other snap pins. Don't mix them up: a longer one can hit the drum.

![Drawing of the crank pin](../drawings/crank-pin.png)

## 6. Crank into the frame

From inside the frame, push the crank arm's hub forward through the lower right hole of the front post (O).

![Step 6: crank into the frame](guide/figures/step_crank_in.png)

## 7. Coupler to the front rocker

Swing the coupler onto the front rocker's short arm (J) and snap a pin through from the front.

![Step 7: coupler to the front rocker](guide/figures/step_pin_J.png)

## 8. Drum into the frame

Turn the crank until the plate is down on the platform. Lower the drum (blue plate to the front) between the right-hand posts and push the stub axle (15) in from the back of the rear post into its floor until it clicks; the flat of its D head goes down.

![Step 8: drum into the frame](guide/figures/step_drum_in.png)

## 9. Crank handle onto the D key

Slide the crank handle (its drive pin is printed on it) onto the D key sticking out of the front post, flat against flat, all the way. Then push the handle pin (18) into the small hole beside the middle of the handle until it clicks behind the crank arm: it ties the handle to the crank, so neither can work loose.

![Step 9: crank handle onto the D key](guide/figures/step_driver_on.png)

The handle pin (18) isn't in the picture above. This is what it looks like:

![Drawing of the handle pin](../drawings/handle-pin.png)

## 10. Geneva wheel and spacer (timing)

Turn the handle until the pin points at the upper hole (W). Hold the spacer behind the post and slide the wheel on, a slot over the pin, through the spacer. Turn the drum until the 4 lugs on the end of the wheel's hub drop between the 4 ribs in the drum plate: the wheel moves 2 mm further in. It goes in 4 ways, all correct.

![Step 10: Geneva wheel and spacer (timing)](guide/figures/step_wheel.png)

## 11. Pin the wheel to the drum

Push the wheel pin (16) through the middle of the wheel until it clicks behind the drum plate; you feel it rather than see it. Its head sits flat on the wheel.

![Step 11: pin the wheel to the drum](guide/figures/step_wheel_pin.png)

## Final check

Turn the handle slowly through three full turns. It should run evenly. The drum should click round one face per turn, and the plate should come up flat to the drum and go down flat onto the platform.

- [ ] The crank pin (17) and the three snap pins (06) have clicked, and their heads sit in their recesses
- [ ] Rod P, the stub axle, the wheel pin and the handle pin have clicked; their heads sit flat
- [ ] The handle can't be pulled off the crank, and the crank arm doesn't rock on its hub
- [ ] The handle goes round three times with no tight spot
- [ ] Between index moves the drum is locked: it won't turn by hand (only a degree or two of play)
- [ ] The drum turns every time the wheel does, without slipping
- [ ] The plate stands flat against a drum face, then lies flat on the platform

### If something binds

| What you feel | Usual cause | Fix |
|---|---|---|
| Stiff all the way round | hub holes in the posts or the snap-pin holes print small | clean the 14.5 and 21.5 mm hub holes and run the 8.5 mm drill through by hand; check every pin's head is in its recess |
| Stiff at one point each turn | two parts rub at that crank angle | turn slowly to the spot and look for the shiny mark; trim or sand it (often a brim edge) |
| Drum jams as the pin enters | Geneva slot or pin tight, or a burr at the slot mouth | file the slot mouth; slot should pass the 8.5 mm drill |
| Carriage sticks on rod P | slot narrower than 8.5 mm | run the 8.5 mm drill along the slot |
| Drum wobbles front to back | wheel pin not clicked home | push the wheel pin until it clicks; its head sits flat on the wheel |
| Wheel pin won't click | the wheel's lugs sit on the drum plate's ribs | turn the drum until the wheel drops 2 mm further in |
| Plate stops short of the drum face | a snap pin at A or J not clicked home | push the pins home: the plate stops 0.5 mm from the face in the model and the joints' play closes it |
| Handle pin won't click | the handle isn't fully on the D key | push the handle home, flat on flat, then the pin; it clicks into a pocket in the back of the crank arm |
| A pin pops out | lip broke or pin printed in the wrong orientation | print the spare lying on its flat; PETG holds better |
