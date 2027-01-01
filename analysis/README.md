# Motion study

Joint forces over one full crank turn, from SolidWorks Motion Analysis.

**Setup:** constant 50 rpm, gravity on, solid PLA parts, and one contact pair between the Geneva driver and the wheel. One turn takes 1.2 s, starting with the plate at the drum.

The study was run on the 2× model before the crank was reworked, so it doesn't include the new crank pin and handle pin.

| Plot | What it shows | Range over one turn |
|---|---|---|
| [Driving torque](driving-torque.jpg) | Torque needed at the crank | about −11 to +13 N·mm, plus one spike |
| [Geneva contact](geneva-contact.jpg) | Drive pin on the wheel | about 0.09 N while driving, plus spikes |
| [Crank pin, C](crank-pin-C.jpg) | Crank to coupler | 0 to 0.7 N |
| [Coupler pin, J](coupler-pin-J.jpg) | Coupler to front rocker | 0 to 0.7 N |
| [Rocker pivot, M](rocker-pivot-M.jpg) | Rockers on the base | front (blue) 0.6 to 1.1 N, rear (red) 0.01 to 0.11 N |
| [Carriage pins, A](carriage-pins-A.jpg) | Rockers to carriage | front (red) 0.26 to 0.40 N, rear (blue) 0.09 to 0.14 N |
| [Rod P](rod-P.jpg) | Carriage slot on the rod | 0 to 0.11 N |

**Reading the plots**

- The sharp spike at about 0.68 s is the drive pin meeting the next side of its slot. Its height depends on the solver settings, so use the smooth parts of the curves.
- The thin vertical red line is only the time marker.
- Where a joint has two bearings, SolidWorks chooses how to split the force between them. The joint's total is the two added as vectors.

![Driving torque over one crank turn](driving-torque.jpg)
