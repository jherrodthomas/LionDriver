# ADAS modules: housings, circuit and board of the safety module

**Design draft: not built, not tested, not reviewed. Not for use in a car.** The housings are real geometry.
The safety module holds all 196 parts of its circuit at their real size (see [BOARD-FIT.md](BOARD-FIT.md)). The windshield
module's electronic parts are still reserved spaces.

![Safety module, exploded](out/picture-1-safety-exploded.png)
![Safety module, cut open](out/picture-2-safety-section.png)
![Windshield module, exploded](out/picture-3-windshield-exploded.png)

| File | Use |
|---|---|
| `params.yaml` | Every dimension with its source: design choice, estimate, or taken from LionDriver |
| `PARTS.md` | Relay and connector research: what was read, what was not, open points |
| `RELAY-CHECK.md`, `relay_check.py` | Relay position check: design, logic and fault simulation |
| `SURGE.md`, `surge.py` | Surge protection for the CAN wires: design and calculation |
| `POWER-INPUT.md`, `power_input.py` | 12 V input protection: design and calculation |
| `WATCHDOG.md`, `watchdog.py` | Independent watchdog and 5 V cut-off: design and calculation |
| `SAFETY-CHIP.md`, `safety_chip.py` | Safety chip and CAN transceivers: comparison, power and heat |
| `LINK.md`, `link.py` | Link between the two modules: messages, checks, plug, fault simulation |
| `ALARM.md`, `alarm.py` | Alarm that works without the computer and the safety chip: circuit, loudness, start test |
| `SCHEMATIC.md`, `circuit.py`, `schematic.py` | **Complete circuit of the safety module:** checks, 10 page drawing, parts list |
| `BOARD-FIT.md`, `layout.py` | Places all parts on the safety board and checks that they fit |
| `chip_pins.py` | The safety chip's signals. Pin numbers are left out, because the source is marked confidential by NXP |
| `small_parts.py` | Checks transistors, diodes, crystal and fuse F2 against the circuit |
| `resistors.py` | Checks voltage and heat of every resistor |
| `capacitors.py` | Checks what is left of each capacitor under voltage |
| `detector.py` | Trip point of the relay detector from datasheet limits and resistor tolerance |
| `adas_modules.py` | Builds and checks both modules; exports only if every fit check passes |
| `render.py` | Pictures (uses the renderer in `../adas-module-concept`) |
| `out/*-assembly.step` | Whole modules, with `placeholder_` parts, for any CAD program |
| `out/*.step` | Single parts, for machining. STL files for printing: run `adas_modules.py` |
| `out/safety-board-outline.step` | Board outline and holes for the circuit board designer |

Run: `pip install cadquery pyyaml trimesh`, then `python adas_modules.py`. Pictures also need `mitsuba pillow`.

## Safety module, 120 x 75 x 24 mm plus ears and fins

- Two housing parts. The board screws to the base with four M2.5 screws; the lid drops over the connectors and is held
  by four M3 x 12 cap screws from below.
- Safety chip over a raised pad in the base, with a 1 mm thermal pad.
- The watchdog has its own corner with at least 3 mm of clear board around it, for its own supply and clock (IR-01, IR-02).
- **Height:** 24 mm, down from 30. One small relay, 5.65 mm tall, switches both CAN wires. The power input space (10.5 mm) is now
  the tallest part.
- The car connector's size is inferred, so its opening may change.

## Windshield module, 130 x 60 x 28 mm plus bracket and fins

- Housing, bezel and a bolt-on bracket angled for a 26.3 degree windshield (LionDriver estimate, not measured).
- **It needs a fan.** See the heat estimate below. Space for a 40 x 40 x 12 mm blower is reserved between the cameras.
- comma's device cannot replace this module as it is: the plug and the firmware differ, see [LINK.md](LINK.md).

## Heat, simple estimate

One average case temperature per module, 45 C cabin air, LionDriver's own (estimated) inputs. Chips run hotter than this.

| Case | Case temperature |
|---|---|
| Safety module, shade, 2.3 W | about 56 C |
| Windshield module, sun, fan on | about 65 C |
| Windshield module, sun, no fan | about 88 C, over the 80 C target |

## Decide or measure next

1. Relay: bench-test the position check in RELAY-CHECK.md. See also the open points in PARTS.md.
2. Car connector: the real Molex drawing. Sets that opening.
3. Free space, fixing points and head-impact rules behind the trim above the mirror, on the reference Corolla.
4. Cabin noise near 3.5 kHz at the top ODD speed, and the loss through trim and lid. Decides whether the alarm is loud enough, see [ALARM.md](ALARM.md).

## Not covered

Wiring of the circuit board, the circuit of the windshield module, sealing, EMC, vibration, crash and head impact, tolerances for production, and the effect on the
LionDriver safety work products (DQ-209, DQ-051 and the hardware scope in WP-M-01 T-04).
