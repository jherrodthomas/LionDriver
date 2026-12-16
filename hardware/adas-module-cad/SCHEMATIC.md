# Complete schematic of the safety module

**Design draft from datasheets. Not built, not tested, not reviewed by an electronics engineer. Not for use in a car.**

| File | Use |
|---|---|
| [schematic.pdf](out/schematic.pdf) | 10 pages: overview and one page per part of the circuit |
| [parts-list.csv](out/parts-list.csv) | Every part with value, order code and status |
| [connections.csv](out/connections.csv) | Every wire and the pins it joins, for drawing the circuit board |
| `circuit.py` | The source: all parts and connections, and the checks. `python circuit.py` |
| `schematic.py` | Draws the pages and writes the lists from `circuit.py`. `python schematic.py` |

![Overview](out/schematic-01.png)

## Conflicts found by joining the separate designs

| Conflict | Fix |
|---|---|
| **CAN termination.** The relay check assumed 120 ohm on both sides while intercepting. comma's box has 60 ohm on the camera side (through a wire loop in the harness) and none on the car side | Wired as in comma's box. [Simulation](RELAY-CHECK.md) corrected and repeated |
| **Core supply of the safety chip.** It needs one, the earlier design did not mention it | Fed from 5 V, which NXP allows for this chip if it stays cool enough. See [SAFETY-CHIP.md](SAFETY-CHIP.md) |
| **Windshield switch forgot the plug check** when the safety chip stopped | New latch W5 remembers it, so the computer stays on and can warn the driver |
| **Windshield switch could turn on by itself** before any plug check, if the watchdog's supply came late or failed | Q11 and Q12 hold it off until W5 says otherwise |
| **The charged alarm capacitor would feed the safety chip** while that has no power | Q10 cuts the line |

Added for the same reasons: high-value resistors in the measuring lines, so an unpowered chip cannot shift the 5 V cut-off; slow switch-on
for both power switches; a diode at the windshield cable.

## What the checks cover

`python circuit.py`, full output: [results](out/circuit-results.txt). All pass.

- **Wiring:** every wire joins at least two pins, one driver per wire, a capacitor at every supply pin, a safe default on every control line.
- **Voltages:** 143 chip pins against their absolute limits, in the worst case of the separate designs. One exception is accepted: U1's output pin
  after U1 itself has failed. The worst-case voltages were entered by hand.
- **Stock camera path:** with the relay off, both CAN wires and the camera's ignition wire pass straight through, before the fuse.
- **Behaviour:** eight situations, for example:

| Situation | Relay | CAN chips | Alarm | Windshield module |
|---|---|---|---|---|
| Power just came | off | listen only | silent | off |
| Engaged | on | can send | silent | on |
| Safety chip hangs with everything on | off | listen only | **sounds** | on |
| 5 V cut off while engaged | off | no power, cannot send | **sounds** | on |
| Watchdog's own supply lost while engaged | off | listen only | **sounds** | off |

The behaviour check is simple on/off logic. It does not cover timing, noise or analog values.

## Parts

196 entries. **Every part has an order code.** Reasons: [PARTS.md](PARTS.md). One is not final: the crystal's, which is put
together from the maker's scheme.

## Open points

1. **Safety chip:** its signal pins are assigned, but their numbers are not published here, because the source is marked confidential by NXP. Those pins have no number in the drawing.
2. **All parts fit on the board** (see [BOARD-FIT.md](BOARD-FIT.md)), but no wires are laid out yet.
3. **The KiCad project** is made but not routed. It is not published here, because it contains the pin numbers.
4. **An electronics engineer must review this** before a board is ordered.
5. **The windshield module's circuit** is not drawn. It must have 10k to ground on the plug-check pins and 120 ohm across the link.
