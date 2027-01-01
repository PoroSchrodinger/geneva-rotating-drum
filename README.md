# Geneva Rotating Drum

A hand-cranked, 3D-printed mechanism that turns an eight-sided drum one face at a time, while a plate swings between the drum and a platform.

![A hand turning the crank of the printed model: the blue drum steps round while the plate swings between it and the platform](photos/printed-model.gif)

*The printed model running. There is also a [video file](photos/printed-model.mp4).*

**Status: printed, assembled and working.**

The mechanism shows how one steady input, a hand crank, can drive two different motions that stay in step.

| | |
|---|---|
| Size, including moving parts | 219 × 152 × 157 mm |
| Printed parts | 17 different parts, 19 pieces in all |
| Bought parts | None: no screws, no metal |
| Material | PLA; the printed model weighs 371 g |
| Input | Hand crank, one turn per cycle |
| CAD | SolidWorks, built by Python scripts |

## How it works

The crank drives two mechanisms at once.

![The drum turning one face while the transfer plate swings down to the platform and back (CAD animation)](mechanism/renders/rotating_drum.gif)

*CAD animation of one full turn of the handle.*

**A Geneva drive turns the drum.** A pin on the crank enters a slot in the eight-slot wheel, turns it 45° and leaves. A round locking face then holds the wheel still until the pin comes round again. The drum moves for 135° of each crank turn and rests for 225°.

**A four-bar linkage moves the plate.** The crank also rocks a bell crank back and forth, which swings the plate's carriage through 90° between the platform and the drum.

The two are timed so that the plate reaches the drum only while the drum is locked and still.

| Plate on the platform, drum turning | Plate at the drum, drum locked |
|---|---|
| ![Front view with the plate down on the platform](mechanism/guide/figures/timing_t2.png) | ![Front view with the plate against the drum](mechanism/guide/figures/timing_t4.png) |

| Motion | Value |
|---|---|
| Drum step | 45° per crank turn |
| Plate swing | 90° |
| Crank / coupler / rocker / ground link | 20.34 / 71.73 / 28.80 / 74.72 mm |
| Minimum transmission angle | 42.2° |

## The printed model

![The printed model: blue drum, Geneva wheel and plate, black base, white links and yellow crank](photos/printed-model.jpg)

In this print, the drum, Geneva wheel and transfer plate are blue, the base is black, the links and pins are white, and the crank is yellow.

## What changed after the first print

The first version was half the size. Printing and reviewing it led to these changes:

| Problem | Fix |
|---|---|
| The plate stopped 5.7 mm short of the drum | Longer carriage and a lower platform, so the gap is 0.5 mm and the play in the joints closes it |
| Fingers jammed against the table while cranking | Taller base, which leaves 30 mm under the handle |
| The handle was too short to hold | Knob lengthened from 10 to 35 mm |
| Everything was small | Scaled up 2×, with the clearances between parts kept the same |
| The crank tilted, so a pin could hit the drum | A new pin ties the handle to the crank, and the crank's own pin has a shorter tail |

## Print it

The print files are in [`mechanism/stl`](mechanism/stl), already turned the right way up. The number at the end of each file name is how many to print, including spares.

**Start with the tolerance test.** Print [`T0_tolerance_test_x1.STL`](mechanism/stl/T0_tolerance_test_x1.STL) and the small pins before the large parts. It contains T1, T2 and T3 in one job, so you don't need those files as well.

- PLA, 0.4 mm nozzle, 0.2 mm layers, 3 walls
- 100 % infill for the pins, rod, links, hubs, drum plate, wheel and driver; 25 % for the base, carriage and drum shell
- A brim on the base and the carriage
- No supports, except under the handle arm of part 13

The largest part is the base, which takes up 200 × 96 mm of the bed and stands 123 mm tall.

## Build it

The [assembly guide](mechanism/ASSEMBLY_GUIDE.md) has 11 steps with pictures, plus fixes for anything that binds.

The [engineering drawings](drawings/engineering-drawings.pdf) cover the assembly and every part.

![Assembly drawing with an exploded view and parts list](drawings/assembly.png)

## What has been checked

The printed model runs well. The figures below come from calculation and CAD, not from measurements on it.

| Check | Result |
|---|---|
| Interference in SolidWorks | None at 87 crank angles over a full turn |
| Clearance | Running fits of 0.25 mm; no overlaps |
| Strength, 10 N on the handle with the mechanism jammed | Safety factor of 10 or more for most parts |
| Weakest points in that case | 2.0 at the crank pin and 2.1 at the drum's drive lugs |
| Forces in normal use, 50 rpm | Under about 1.5 N at every joint, apart from brief contact spikes |

The joint forces come from a SolidWorks motion study, with [plots here](analysis). The full figures are in the [design notes](docs/design-notes.md) and the [check report](mechanism/check_report.txt).

## Known limits

- **Hold the base while you crank.** The model is light enough to slide or tip.
- **Don't force it if it jams.** The crank pin is the first part likely to break.
- **It's a demonstration model.** It isn't designed to carry a load.

## Change the design

All dimensions live in [`mechanism/design.py`](mechanism/design.py), and `K` near the top sets the overall scale. After a change, run these from the `mechanism` folder:

```
pip install -r ../requirements.txt
python check_motion.py
python build_solidworks.py
```

`check_motion.py` needs only Python and takes about 20 minutes. The SolidWorks model files aren't included; the build script creates them, and it needs Windows and SolidWorks. `make_guide.py` renders new guide pictures, but it also replaces the assembly guide.

## What's in this repository

| Folder | Contents |
|---|---|
| [`mechanism/`](mechanism) | Print files, pictures, assembly guide and scripts |
| [`photos/`](photos) | Photo and video of the printed model |
| [`drawings/`](drawings) | Engineering drawings as a PDF |
| [`analysis/`](analysis) | Force and torque plots from the motion study |
| [`docs/`](docs) | [Design notes](docs/design-notes.md) with the change history |
| [`first-print/`](first-print) | Dimensions of the first version, used by the checks for comparison |

The CAD scripts and documentation were developed with Claude, Anthropic's AI assistant.

## License

© 2027 PoroSchrodinger. Everything in this repository is licensed under [CC BY-NC 4.0](https://creativecommons.org/licenses/by-nc/4.0/); the full text is in [`LICENSE`](LICENSE).

You may print, share and change these designs for non-commercial purposes, as long as you give credit, link to the license and say what you changed. For example:

> Geneva Rotating Drum by PoroSchrodinger, https://github.com/PoroSchrodinger/geneva-rotating-drum, CC BY-NC 4.0
