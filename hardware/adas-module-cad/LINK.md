# Link between the two modules

**Design draft. Simulated only, not built, not tested, not reviewed.** Replaces the short board link (SPI) that LionDriver uses today inside comma's device.

![Circuit](out/link-circuit.png)

## In short

- One cable with CAN FD, 12 V and ground. Both ends use TI TCAN1051HGDRQ1. 1 Mbit/s start of frame, 5 Mbit/s data.
- **Both sides watch each other all the time.** Every loss ends with no commands to the car, and the side still alive warns the driver.
- **The car's own CAN wires no longer run up to the windshield.** A pinched windshield cable can no longer disturb the car or the camera.

## What is sent

| Name | Direction | When | Content |
|---|---|---|---|
| STATUS | Safety to windshield | Every 5 ms | Counter, commands allowed or not, relay position, fault reason |
| COMMAND | Windshield to safety | Every 10 ms | Up to four car messages (steering, acceleration), "engaged", proof that the control loop is alive |
| BUS | Safety to windshield | As received, collected for 1 ms | Messages from the three car buses |
| REQUEST, REPLY | Both | On demand | Mode, health, versions. Only what LionDriver allows while driving (TSR-512, 513) |

The order is also the priority: a STATUS or COMMAND waits for at most one frame already being sent.

**The commands stay ordinary car messages.** LionDriver's safety rules check them in the safety chip exactly as today. The link only decides
whether a command is intact, new and recent enough to be checked at all.

**Each frame:** type, session of both sides, counter, the last counter received from the other side, control loop counter, flags, up to four messages, then CRC-32C
(LionDriver's choice, TSR-410). The CRC also covers the frame's identifier and length.

## When a command is refused

| Check | Rule | LionDriver |
|---|---|---|
| Damaged | CRC wrong | TSR-410 |
| Repeated or out of order | Counter did not advance | TSR-410, 411 |
| Too old | Based on a STATUS older than 20 ms. Needs no common clock | TSR-411 |
| Old session | One side has restarted | New engagement needed |

| Then | Rule | LionDriver |
|---|---|---|
| No good command for 50 ms | Commands to the car stop | TSR-408 |
| Five refused within 0.3 s | Commands to the car stop | TSR-413 |
| Control loop counter stands still for 0.28 s | Commands to the car stop | TSR-409 |
| No good command for 1.9 s | Relay off, stock camera connected | TSR-510 |
| Windshield gets no STATUS for 50 ms | "Take over" on the display, with sound | TSR-606 |

## Results

`python link.py`, full output: [results](out/link-results.txt).

| Normal running | Cable busy | Command on the way |
|---|---|---|
| Typical traffic, 2000 messages/s | 16 % | 0.3 ms |
| Three car buses completely full, 1 bit in 100000 damaged | 57 % | 0.5 ms |

Commands were never interrupted in these runs. The computer may take up to 18 ms per command; at 25 ms the link disengages.

| Fault, worst of 50 runs | Commands stop after | Relay off after | Windshield warns after |
|---|---|---|---|
| Computer stops | 62 ms | 1.9 s | It cannot. The [safety module's alarm](ALARM.md) does |
| Cable cut | 57 ms | 1.9 s | 60 ms |
| Safety module dead | At once (watchdog, relay) | | 60 ms |
| Control loop frozen, link still running | 292 ms | | |
| Same command repeated, or damaged in memory | 60 ms | 1.9 s | |
| Commands 45 ms late | 62 ms | 1.9 s | |
| Computer restarts | 23 ms | | |
| Computer floods the cable | 62 ms | | 60 ms |

## Plug and cable

USB-C receptacle as in the CAD. **It is not a USB port.**

| Pins, safety module side | Use |
|---|---|
| A4, A9, B4, B9 / A1, A12, B1, B12 | 12 V / ground |
| A11 and B11 joined, A10 and B10 joined | Link high, link low. Works with the plug either way round. The cable crosses them over to B2 and A2, B3 and A3 |
| A8 and B8 joined | Plug check: the windshield module has 10k to ground here |
| All others | Not connected |

- **12 V is switched on only if the 10k is found.** Otherwise a phone or laptop plugged in here would get battery voltage.
- 120 ohm at each end, no branches, cable up to 3 m, all wires of a full USB-C cable.
- **Surge protection:** a fourth ESD2CAN24DBZRQ1 at the safety module's plug, one more in the windshield module. The transceivers survive 12 V on either wire.

## What this means for comma's device

**It cannot be plugged in as it is.** Its pins and firmware expect the car's CAN buses on this plug. The plug check keeps it
unpowered. It could become the windshield computer only with a small adapter board and new firmware.

## Open points

1. **If the computer dies, the safety module must warn the driver.** Its alarm is designed, see [ALARM.md](ALARM.md).
2. **USB-C can shake loose.** It needs a screw-locked plug or a cable clamp. Not chosen.
3. **The other end is not designed:** the windshield computer needs a CAN FD controller for 5 Mbit/s.
4. **5 Mbit/s** needs the S32K344's delay compensation. Its CAN clock limits are in the reference manual, not read. Fallback: 2 Mbit/s, which is too slow for
   three completely full buses.
5. **No protection against manipulation.** Someone with access to the cable can send valid commands. The safety chip's limits still apply, but
   authentication should be decided in LionDriver's cybersecurity work.
6. **The proof of life comes from the computer itself**, which is not safety rated. It shows that the loop runs, not that it steers well.
7. **Firmware updates** over the link are not designed. They must be signed (TSR-511) and refused while driving.
8. The 5 ms, 20 ms and 50 ms values need checking against real logs.
