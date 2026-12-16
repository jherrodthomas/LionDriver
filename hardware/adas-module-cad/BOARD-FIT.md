# Do all parts fit on the safety board?

**Yes: all 196 parts fit on one side of the 110 x 66 mm board, and the housing keeps its size.** Calculated only. No wires are laid out,
nothing is built, and an engineer has not reviewed it.

![All parts placed](out/board-placement.png)

| Check | Result | Aim |
|---|---|---|
| Parts placed, top side only | 196 of 196 | all |
| Board area taken, with solder pads | 46 % | below 60 % |
| Parts that must sit close to another | 98 of 98 within their limit | all |
| Clear board around the watchdog | 3.0 mm | 3 mm |
| Relay check comparators to the switching converter | 32 mm | 15 mm |
| Tallest part to the lid (C1, C24) | 1.7 mm | 1.5 mm |
| Wire space needed on two layers (rough estimate) | 12 % | below 40 % |

Run `python layout.py 12` (about 10 minutes, one try at a time), then `python adas_modules.py` for the housing. Positions: [placement.csv](out/placement.csv).
The published positions were made with the safety chip's real pins. Without their numbers a new run gives other positions. The program stops at the first try that meets every limit: the eighth. In six of the seven before it
all parts fitted, but 2 to 5 sat slightly too far away. Expect the area around the safety chip to be the hardest part of the layout.

## What changed
- **The sounder moved 6 mm away from the safety chip**, with its holes in the lid. It blocked the place of the chip's supply capacitors.
- **The watchdog's area is now 19 x 19 mm** (was 16 x 18) and sits 3.5 mm higher. It holds 25 parts, and the status LED needed the board edge.
- **The 3D model now shows the real parts** instead of reserved blocks.

## Assumptions
- Four copper layers: ground and 5 V have their own, wires use the other two.
- Body sizes are from the datasheets where the drawing was readable. Solder pads, and some bodies (both fuses, the crystal), use the usual size for the package.
- Distance limits, such as 2 mm for a small capacitor at its chip, are my own working values, not the makers' rules.
- Large ceramics stay 3 mm from the board edge and the screws, because they can crack when the board bends.

## Open
1. **Wires.** Only a real layout shows whether every connection, the 12 V paths and the heat paths work.
2. **Safety chip pins** come from a copy of NXP's list. If NXP's own list differs, parts around the chip may have to move.
3. **Car connector and USB-C pads** are missing. The car connector's size is inferred, not read from Molex's drawing (see [PARTS.md](PARTS.md)).
4. **Test points and camera marks for the assembly machine** are not placed. There is room at the right edge.
5. **Heat between neighbours** is not calculated.
