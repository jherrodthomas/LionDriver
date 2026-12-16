"""Safety module: every part and every connection, and checks across the separate designs.

    python circuit.py

The single source for schematic.py (drawing, parts list, connection list). Reasons: SCHEMATIC.md and the pages named per section.
Pin numbers come from the makers' datasheets, except the safety chip's signal pins: NXP lists those in a file that was not read.
"""
from collections import defaultdict
from types import SimpleNamespace

SECTIONS = {1: "Connectors and relay", 2: "12 V input", 3: "5 V converter and cut-off", 4: "Watchdog and latches", 5: "Safety chip",
      6: "CAN transceivers", 7: "Relay position check", 8: "Alarm", 9: "Windshield cable and link"}
PARTS, sec = {}, 0
NC = "NC"                                                    # deliberately not connected


def part(ref, value, kind, pins, order="", note=""):
  """pins: {number: (name, net)}. order: order code, or '' when the part is not chosen."""
  assert ref not in PARTS, ref
  PARTS[ref] = SimpleNamespace(ref=ref, value=value, kind=kind, pins=pins, order=order, note=note, sec=sec)


def two(kind, ref, value, a, b, order="", note="", names=("1", "2")): part(ref, value, kind, {"1": (names[0], a), "2": (names[1], b)}, order, note)
RES_ORDER = {"120": "Panasonic ERJP08F1200V", "100": "Panasonic ERJP08F1000V", "20": "Panasonic ERJP08F20R0V", "0.1": "Panasonic ERJ-8BWFR100V"}      # reasons: resistors.py, PARTS.md
def R(ref, value, a, b, note=""):
  """0.1 % types: Yageo AT0603, 25 ppm/K. All others 1 %: Yageo AC0603, except the ones in RES_ORDER."""
  v = value.split()[0]; num, unit = (v[:-1], v[-1].upper()) if v[-1] in "kM" else (v, "R")
  code = num.replace(".", unit) if "." in num else num + unit
  two("R", ref, value, a, b, RES_ORDER.get(value) or ("Yageo AT0603BRD07" if "0.1 %" in value else "Yageo AC0603FR-07") + code + "L", note)
CAPS = {"47 uF 63 V": "Panasonic EEH-ZC1J470V", "10 uF 75 V": "TDK CGA6P1X7R1N106M250AC", "2.2 uF 100 V": "KEMET C1210C225K1RACAUTO", "22 uF 16 V": "KEMET C1210C226K4RACAUTO",
    "10 uF 16 V": "KEMET C1210C106K4RACAUTO", "4.7 uF 16 V": "KEMET C0805C475K4RACAUTO", "1 uF 16 V": "KEMET C0805C105K4RACAUTO", "220 nF 16 V": "KEMET C0603C224K4RACAUTO",
    "100 nF 100 V": "KEMET C0603C104K1RACAUTO", "100 nF 50 V": "KEMET C0603C104K5RACAUTO", "33 nF 50 V": "KEMET C0603C333K5RACAUTO", "22 nF 50 V": "KEMET C0603C223K5RACAUTO",
    "10 nF 50 V": "KEMET C0603C103K5RACAUTO", "12 pF C0G": "KEMET C0603C120J5GACAUTO"}      # reasons: capacitors.py, PARTS.md
def C(ref, value, a, b="GND", note=""): two("C", ref, value, a, b, CAPS[value], note)
def D(ref, value, anode, cathode, order="", note=""): two("D", ref, value, anode, cathode, order, note, ("A", "K"))
def N(ref, g, d, s, note=""): part(ref, "N-FET, 60 V, logic level", "NFET", {"1": ("G", g), "2": ("S", s), "3": ("D", d)}, "onsemi 2V7002KT1G", note)
def ic(ref, value, order, pins, note=""): part(ref, value, "IC", {str(k): v for k, v in pins.items()}, order, note)


# ---- 1 Connectors and relay (RELAY-CHECK.md, SURGE.md). J1 as on comma's harness box v3, so the same harness fits
sec = 1
part("J1", "Car harness, 18 way", "IC", {str(k): v for k, v in {
  1: ("GND", "GND"), 2: ("IGN car", "IGN"), 3: ("CAN0_H select", "CAN0_H"), 4: ("CAN0_H car", "CAN0_H"), 5: ("to R6", "TERM_CAR"), 6: ("CAN0_L car", "CAN0_L"),
  7: ("CAN1_L car", "CAN1_L"), 8: ("CAN1_H car", "CAN1_H"), 9: ("CAN1_H camera", "CAN1_H"), 10: ("box supply", NC), 11: ("CAN1_L camera", "CAN1_L"),
  12: ("box supply", NC), 13: ("CAN2_L select", "CAN2_L"), 14: ("IGN camera", "IGN"), 15: ("to R8", "TERM_CAM"), 16: ("CAN2_H camera", "CAN2_H"),
  17: ("GND", "GND"), 18: ("CAN2_L camera", "CAN2_L")}.items()}, "Molex 501876-1840", "A wire loop in the harness joins 13 and 15. 3 and 5 stay open")
part("K1", "Relay, 5 V coil, drawn off", "RELAY", {"1": ("coil +", "RELAY_P"), "8": ("coil -", "RELAY_N"), "3": ("COM", "CAN2_H"), "2": ("NC", "CAN0_H"), "4": ("NO", "CAN2_H_T"),
   "6": ("COM", "CAN0_L"), "7": ("NC", "CAN2_L"), "5": ("NO", "CAN0_L_T")}, "TE IM03GR", "Off: camera joined to car")
R("R6", "120", "TERM_CAR", "CAN0_L_T", "Only used if a harness joins J1 3 and 5")
R("R7", "120", "CAN2_H_T", "CAN2_L", "Ends the camera bus while intercepting")
R("R8", "120", "CAN2_H_T", "TERM_CAM", "Second end, through the loop J1 13 to 15")
for ref, bus in (("Z3", 0), ("Z4", 1), ("Z5", 2)):
  part(ref, "CAN surge diode", "IC", {"1": ("IO1", f"CAN{bus}_H"), "2": ("IO2", f"CAN{bus}_L"), "3": ("GND", "GND")}, "TI ESD2CAN24DBZRQ1")
part("Q3", "P-FET, 20 V, small", "PFET", {"1": ("G", "Q3_G"), "2": ("S", "V5_LF"), "3": ("D", "RELAY_P")}, "onsemi NTRV4101PT1G", "Relay plus side, from the watchdog's latch")
R("R10", "10k", "Q3_G", "V5", "Q3 off by default"); N("Q5", "LATCH_Q", "Q3_G", "GND"); R("R11", "100k", "LATCH_Q", "GND", "All latch users off by default")
N("Q4", "RELAY_ON", "RELAY_N", "GND", "Relay minus side, from the safety chip"); R("R12", "100k", "RELAY_ON", "GND", "Q4 off by default")
D("D4", "Small diode", "RELAY_N", "RELAY_P", "onsemi SBAS116LT1G", "Across the coil")

# ---- 2 12 V input (POWER-INPUT.md)
sec = 2
two("F", "F1", "3 A slow", "IGN", "VIN_F", "Bel 0685T3000-01")
two("Z", "Z1", "Surge diode, both directions", "VIN_F", "GND", "ST SM6T39CAY")
D("D1", "100 V 1 A Schottky", "VIN_F", "VS", "onsemi SBRS81100N", "Safety branch"); D("D2", "100 V 1 A Schottky", "VIN_F", "VW", "onsemi SBRS81100N", "Windshield branch")
C("C1", "47 uF 63 V", "VS"); C("C2", "10 uF 75 V", "VW")
R("R13", "100k", "VS", "VS_SENSE", "Input voltage, 1 : 11"); R("R14", "10k", "VS_SENSE", "GND"); C("C3", "100 nF 50 V", "VS_SENSE")

# ---- 3 5 V converter and cut-off (WATCHDOG.md)
sec = 3
ic("U1", "5 V converter, 0.6 A", "TI LMR36506MSC5RPERQ1", {1: ("MODE", "U1_VCC"), 2: ("PGOOD", NC), 3: ("EN", "VS"), 4: ("VIN", "VS"), 5: ("SW", "U1_SW"), 6: ("BOOT", "U1_BOOT"),
   7: ("VCC", "U1_VCC"), 8: ("VOUT", "V5_UP"), 9: ("GND", "GND")}, "MODE at VCC: constant 2.2 MHz")
C("C10", "10 uF 75 V", "VS"); C("C11", "100 nF 100 V", "VS"); C("C12", "1 uF 16 V", "U1_VCC"); C("C13", "100 nF 50 V", "U1_BOOT", "U1_SW"); two("L", "L1", "6.8 uH", "U1_SW", "V5_UP", "Coilcraft XGL4020-682MEC")
C("C14", "10 uF 75 V", "V5_UP"); C("C15", "10 uF 75 V", "V5_UP"); C("C24", "47 uF 63 V", "V5_UP", note="Limits the overshoot when U1 shorts in a pulse"); two("Z", "Z2", "Surge diode, both directions", "V5_UP", "GND", "ST SM6T39CAY")
part("Q2", "N-FET, 60 V", "NFET", {"4": ("G", "U3_GATE"), "1": ("S", "V5_SW"), "5": ("D", "V5_UP")}, "onsemi NVTFS5C673NLTAG", "S: pins 1 to 3, D: pins 5 to 8. Blocks towards the 5 V side")
ic("U3", "Fast cut-off", "TI LM74502QDDFRQ1", {1: ("EN", "CUT_N"), 2: ("GND", "GND"), 3: ("NC", NC), 4: ("VCAP", "U3_CP"), 5: ("VS", "V5_UP"), 6: ("GATE", "U3_GATE"), 7: ("OV", "U3_OV"), 8: ("SRC", "V5_SW")})
C("C16", "100 nF 50 V", "U3_CP", "V5_UP"); C("C17", "100 nF 100 V", "V5_UP"); R("R15", "36k 0.1 %", "V5_UP", "U3_OV"); R("R16", "10.5k 0.1 %", "U3_OV", "GND")
R("R17", "1k", "U3_GATE", "Q2_RAMP", "Keeps C18 from slowing the cut-off"); C("C18", "33 nF 50 V", "Q2_RAMP", note="Slow switch-on, limits the inrush")
ic("U4", "Precise cut-off, latching", "TI TPS3762D02OVDDFRQ1", {1: ("VDD", "VS"), 2: ("SENSE", "U4_SNS"), 3: ("GND", "GND"), 4: ("RESET", "CUT_N"), 5: ("BIST", "BIST_N"), 6: ("BIST_EN", "BIST_EN"),
   7: ("CTR", NC), 8: ("CTS", NC)})
C("C19", "100 nF 100 V", "VS"); R("R18", "57.6k 0.1 %", "V5_UP", "U4_SNS"); R("R19", "10k 0.1 %", "U4_SNS", "GND"); R("R20", "100k", "CUT_N", "V5_UP", "Either trip pulls this low")
R("R21", "10k", "BIST_N", "V5"); R("R22", "1k", "T_BIST", "BIST_EN"); D("D5", "Small diode", "T_OV", "T_OV_K", "onsemi SBAS116LT1G", "Test line cannot load the divider"); R("R23", "15k", "T_OV_K", "U3_OV")
two("L", "L2", "1.0 uH (LF)", "V5_SW", "V5_LF", "Coilcraft XGL4020-102MEC"); R("R26", "0.1", "V5_LF", "V5", "Stops the coil from ringing, see WATCHDOG.md"); D("D3", "100 V 1 A Schottky", "GND", "V5_SW", "onsemi SBRS81100N", "Carries the coil's current after a cut")
for i in (20, 21, 25, 26): C(f"C{i}", "22 uF 16 V", "V5")
R("R24", "470k", "U3_OV", "OV_SENSE", "High value: an unpowered chip must not pull the divider down"); C("C22", "10 nF 50 V", "OV_SENSE")
R("R25", "470k", "U4_SNS", "SNS_SENSE", "Same"); C("C23", "10 nF 50 V", "SNS_SENSE")

# ---- 4 Watchdog and latches (WATCHDOG.md)
sec = 4
ic("W2", "Own 5 V supply", "TI TPS7A1650AQDGNRQ1", {1: ("OUT", "AON"), 2: ("DNC", NC), 3: ("PG", "AON_OK"), 4: ("GND", "GND"), 5: ("EN", "VS"), 6: ("NC", NC), 7: ("DELAY", "W2_DLY"), 8: ("IN", "VS")}, "Pad to GND")
C("C30", "2.2 uF 100 V", "VS"); C("C31", "10 uF 16 V", "AON"); C("C32", "10 nF 50 V", "W2_DLY", note="Holds W5 in reset for about 18 ms"); R("R30", "10k", "AON_OK", "AON")
ic("W1", "Window watchdog, 5 V monitor", "TI TPS3850H50QDRCRQ1", {1: ("VDD", "AON"), 2: ("CWD", NC), 3: ("SET0", "GND"), 4: ("CRST", NC), 5: ("GND", "GND"), 6: ("SET1", "AON"), 7: ("WDI", "WDI"), 8: ("WDO", "TRIP_N"),
   9: ("RESET", "TRIP_N"), 10: ("SENSE", "V5")}, "Pad to GND")
C("C33", "100 nF 50 V", "AON"); R("R31", "10k", "TRIP_N", "AON"); R("R32", "100k", "WDI", "GND")
ic("W3", "Latch: relay allowed", "TI SN74LVC2G74QDCURQ1", {1: ("CLK", "LATCH_SET"), 2: ("D", "AON"), 3: ("Q_N", NC), 4: ("GND", "GND"), 5: ("Q", "LATCH_Q"), 6: ("CLR_N", "TRIP_N"), 7: ("PRE_N", "AON"), 8: ("VCC", "AON")})
C("C34", "100 nF 50 V", "AON"); R("R33", "100k", "LATCH_SET", "GND"); R("R34", "10k", "LATCH_Q", "LATCH_RB", "Read back without feeding an unpowered chip")
ic("W5", "Latch: windshield on", "TI SN74LVC2G74QDCURQ1", {1: ("CLK", "WIND_SET"), 2: ("D", "AON"), 3: ("Q_N", NC), 4: ("GND", "GND"), 5: ("Q", "WIND_Q"), 6: ("CLR_N", "AON_OK"), 7: ("PRE_N", "AON"), 8: ("VCC", "AON")},
   "New. Remembers the plug check when the safety chip dies")
C("C35", "100 nF 50 V", "AON"); R("R35", "100k", "WIND_SET", "GND"); N("Q7", "WIND_CLR", "AON_OK", "GND", "Safety chip switches the windshield off"); R("R36", "100k", "WIND_CLR", "GND")
R("R37", "100k", "AON", "AON_SENSE", "Is the own supply alive?"); R("R38", "100k", "AON_SENSE", "GND"); C("C36", "10 nF 50 V", "AON_SENSE")

# ---- 5 Safety chip (SAFETY-CHIP.md). Supply pins: NXP figure 32. Signal pins: numbers not published, see chip_pins.py
sec = 5
from chip_pins import PINS
ic("U10", "Safety chip", "NXP S32K344EHT1MLLST", {**{p: ("VDD_HV_A", "V5") for p in (10, 62, 87)}, **{p: ("VDD_HV_B", "V5") for p in (25, 37)}, 8: ("VREFH", "V5"), **{p: ("V15", "V5") for p in (12, 59)},
   11: ("V25", "V25"), **{p: ("V11", "V11") for p in (13, 60)}, 9: ("VREFL", "GND"), **{p: ("VSS", "GND") for p in (14, 16, 24, 38, 61, 86)}, 7: ("VRC_CTRL", NC),
   **{p: (n, n) for n, (p, *_) in PINS.items()}, 15: ("EXTAL", "XT1"), 17: ("XTAL", "XT2"), 98: ("SWDIO", "SWDIO"), 96: ("SWCLK", "SWCLK"), 97: ("RESET_B", "RESET_N")},
   "100-pin LQFP. All other pins stay open. V15 straight from 5 V, if the heat permits")
for i, (v, net) in enumerate((("10 uF 16 V", "V5"), ("10 uF 16 V", "V5"), ("4.7 uF 16 V", "V5"), *(("100 nF 50 V", "V5"),) * 8, ("220 nF 16 V", "V25"), ("4.7 uF 16 V", "V11"), ("100 nF 50 V", "V11"))): C(f"C{40 + i}", v, net)
two("Y", "Y1", "Crystal, 16 MHz, 8 pF", "XT1", "XT2", "Diodes Inc. XR32H1I016.0000A0Q", "3.2 x 2.5 mm, pins 1 and 3. Pins 2 and 4 to GND"); C("C56", "12 pF C0G", "XT1"); C("C57", "12 pF C0G", "XT2")
R("R40", "10k", "RESET_N", "V5"); C("C58", "100 nF 50 V", "RESET_N")
part("J3", "Programming pads", "IC", {"1": ("5 V", "V5"), "2": ("SWDIO", "SWDIO"), "3": ("SWCLK", "SWCLK"), "4": ("RESET", "RESET_N"), "5": ("GND", "GND")}, note="Pads on the board, closed lid")
R("R41", "1k", "LED", "LED_A"); D("D6", "Status LED, green", "LED_A", "GND", "ROHM CSL0901ET1C")

# ---- 6 CAN transceivers (SAFETY-CHIP.md)
sec = 6
for i, (n, name) in enumerate((("CAN0", "Car"), ("CAN1", "Radar"), ("CAN2", "Camera"), ("LINK", "Windshield link"))):
  ic(f"U{11 + i}", f"Transceiver: {name}", "TI TCAN1051HGDRQ1", {1: ("TXD", f"{n}_TX"), 2: ("GND", "GND"), 3: ("VCC", "V5"), 4: ("RXD", f"{n}_RX"), 5: ("NC", NC), 6: ("CANL", f"{n}_L"), 7: ("CANH", f"{n}_H"),
     8: ("S", "SILENT" if i < 3 else "GND")})
  C(f"C{60 + 2 * i}", "100 nF 50 V", "V5"); C(f"C{61 + 2 * i}", "4.7 uF 16 V", "V5"); R(f"R{50 + i}", "10k", f"{n}_TX", "V5", "Silent while the chip starts")
R("R54", "10k", "SILENT", "V5", "Listen only by default"); N("Q6", "LATCH_Q", "SILENT", "GND", "Latch set: sending possible")

# ---- 7 Relay position check (RELAY-CHECK.md)
sec = 7
taps = {"HM": "CAN2_H", "HC": "CAN0_H", "LM": "CAN2_L", "LC": "CAN0_L"}      # H/L wire, M camera side, C car side
for i, (t, wire) in enumerate(taps.items()):
  k = 60 + 4 * i
  R(f"R{k}", "100k 0.1 %", wire, f"N_{t}"); R(f"R{k + 1}", "14.7k 0.1 %", f"N_{t}", "GND"); R(f"R{k + 2}", "1.24k 0.1 %", f"N_{t}", f"P_{t}"); R(f"R{k + 3}", "237k 0.1 %", f"P_{t}", "V5")
for ref, w in (("U15", "H"), ("U16", "L")):
  ic(ref, f"Comparators, CAN {'high' if w == 'H' else 'low'}", "TI TLV9022QDGKRQ1", {1: ("OUT1", f"OPEN_{w}_N"), 2: ("IN1-", f"N_{w}M"), 3: ("IN1+", f"P_{w}C"), 4: ("GND", "GND"), 5: ("IN2+", f"P_{w}M"), 6: ("IN2-", f"N_{w}C"),
     7: ("OUT2", f"OPEN_{w}_N"), 8: ("VCC", "V5")}, "Low: voltage across the contact")
R("R76", "4.7k", "OPEN_H_N", "V5"); R("R77", "4.7k", "OPEN_L_N", "V5"); C("C70", "100 nF 50 V", "V5"); C("C71", "100 nF 50 V", "V5")

# ---- 8 Alarm (ALARM.md)
sec = 8
R("R80", "1k", "ALM_ARM", "ARM_A"); D("D7", "Small diode", "ARM_A", "ALM_HOLD", "onsemi SBAS116LT1G", "Must have low leakage")
for i in (0, 1, 2, 6): C(f"C{80 + i}", "22 uF 16 V", "ALM_HOLD", note="Remembers 'engaged'")
R("R81", "100", "ALM_HOLD", "DIS_D"); N("Q8", "ALM_DISARM", "DIS_D", "GND"); R("R82", "100k", "ALM_DISARM", "GND")
R("R83", "47k", "ALM_HOLD", "ALM_X"); N("Q9", "LATCH_Q", "ALM_X", "GND", "Latch set: silent"); D("D8", "Small diode", "ALM_X", "ALM_EN", "onsemi SBAS116LT1G")
R("R84", "1k", "ALM_SOUND", "SND_A"); D("D9", "Small diode", "SND_A", "ALM_EN", "onsemi SBAS116LT1G"); R("R85", "330k", "ALM_EN", "GND"); C("C83", "10 nF 50 V", "ALM_EN")
part("Q10", "N-FET, 60 V, logic level", "NFET", {"1": ("G", "V5"), "2": ("S", "ALM_HOLD_S"), "3": ("D", "ALM_HOLD")}, "onsemi 2V7002KT1G", "New. Cuts the reading line when the chip has no power")
R("R86", "1M", "ALM_HOLD_S", "GND")
ic("W4", "Alarm switch, 12 V limiter", "TI TPS7A1601AQDGNRQ1", {1: ("OUT", "SND_P"), 2: ("FB", "W4_FB"), 3: ("PG", NC), 4: ("GND", "GND"), 5: ("EN", "ALM_EN"), 6: ("NC", NC), 7: ("DELAY", NC), 8: ("IN", "VS")}, "Pad to GND")
C("C84", "2.2 uF 100 V", "VS"); C("C85", "10 uF 75 V", "SND_P"); R("R87", "90.9k", "SND_P", "W4_FB"); R("R88", "10k", "W4_FB", "GND", "With R87: 12.0 V")
part("LS1", "Sounder, 90 dB at 30 cm", "IC", {"1": ("+", "SND_P"), "2": ("-", "SND_N")}, "VCC PI-TH22-1235-RK"); R("R89", "20", "SND_N", "GND"); R("R101", "20", "SND_N", "GND", "With R89: 10 ohm. Two, to share the heat if the sounder is shorted"); R("R90", "10k", "SND_N", "ALM_I_S")

# ---- 9 Windshield cable and link (LINK.md, POWER-INPUT.md)
sec = 9
ic("U2", "Windshield switch", "TI LM74502QDDFRQ1", {1: ("EN", "U2_EN"), 2: ("GND", "GND"), 3: ("NC", NC), 4: ("VCAP", "U2_CP"), 5: ("VS", "VW"), 6: ("GATE", "U2_GATE"), 7: ("OV", "U2_OV"), 8: ("SRC", "WIND_SW")})
part("Q1", "N-FET, 60 V", "NFET", {"4": ("G", "U2_GATE"), "1": ("S", "WIND_SW"), "5": ("D", "VW")}, "onsemi NVTFS5C673NLTAG", "S: pins 1 to 3, D: pins 5 to 8")
C("C90", "100 nF 50 V", "U2_CP", "VW"); C("C91", "100 nF 100 V", "VW"); R("R91", "150k", "VW", "U2_OV"); R("R92", "10k", "U2_OV", "GND"); R("R93", "51k", "VW", "U2_EN"); R("R94", "10.2k", "U2_EN", "GND")
N("Q11", "WIND_HOLD", "U2_EN", "GND", "Holds the switch off. Needs no other supply"); R("R95", "220k", "VW", "WIND_HOLD"); two("Z", "Z7", "Zener diode, 10 V", "GND", "WIND_HOLD", "onsemi SZBZX84C10LT1G", "Protects the gate of Q11", names=("A", "K"))
N("Q12", "WIND_Q", "WIND_HOLD", "GND", "New. Plug check passed: releases Q11"); R("R100", "100k", "WIND_Q", "GND")
R("R96", "1k", "U2_GATE", "Q1_RAMP"); C("C92", "22 nF 50 V", "Q1_RAMP", note="Slow switch-on"); D("D10", "100 V 1 A Schottky", "GND", "WIND_SW", "onsemi SBRS81100N", "Cable inductance after switch-off")
two("F", "F2", "2 A fast", "WIND_SW", "WIND_12V", "Bel 0685P2000-01", "Melts before F1")
usb = {p: ("GND", "GND") for p in ("A1", "A12", "B1", "B12", "SH")} | {p: ("12 V", "WIND_12V") for p in ("A4", "A9", "B4", "B9")} | {"A11": ("link H", "LINK_H"), "B11": ("link H", "LINK_H"), "A10": ("link L", "LINK_L"),
     "B10": ("link L", "LINK_L"), "A8": ("plug check", "PLUG"), "B8": ("plug check", "PLUG")} | {p: ("", NC) for p in ("A2", "A3", "A5", "A6", "A7", "B2", "B3", "B5", "B6", "B7")}
part("J2", "Windshield cable. Not a USB port", "IC", usb, "JAE DX07S024XJ1R1100")
R("R97", "120", "LINK_H", "LINK_L"); part("Z6", "Link surge diode", "IC", {"1": ("IO1", "LINK_H"), "2": ("IO2", "LINK_L"), "3": ("GND", "GND")}, "TI ESD2CAN24DBZRQ1")
R("R98", "10k", "PLUG", "V5", "Windshield module has 10k to ground"); R("R99", "100k", "PLUG", "PLUG_SENSE"); C("C93", "10 nF 50 V", "PLUG_SENSE")

# ======================================================================================================================
# Highest voltage a net can see in any single fault or pulse, and what the pins on it allow (datasheet absolute maximum)
V_MAX = defaultdict(lambda: 5.91, {"IGN": 47, "VIN_F": 47, "VS": 47, "VW": 47, "V5_UP": 54, "V5_SW": 5.93, "CUT_N": 54, "U1_SW": 47, "U1_BOOT": 52, "U1_VCC": 3.3, "U3_CP": 68, "U3_GATE": 61, "U3_OV": 54 * 10.5 / 46.5,
                   "U4_SNS": 54 * 10 / 67.6, "Q2_RAMP": 20, "U2_CP": 61, "U2_GATE": 35, "Q1_RAMP": 35, "WIND_SW": 22, "WIND_12V": 22, "U2_OV": 47 / 16, "U2_EN": 47 / 6, "AON": 5.1, "AON_OK": 5.1, "TRIP_N": 5.1, "LATCH_Q": 5.1,
                   "WIND_Q": 5.1, "WIND_HOLD": 10.6, "LATCH_RB": 5.1, "SND_P": 12.4, "W4_FB": 1.3, "SND_N": 4.0, "ALM_I_S": 4.0, "V25": 2.6, "V11": 1.2, **{n: 18 for n in taps.values()}, "CAN2_H_T": 18, "CAN0_L_T": 18, "CAN1_H": 18, "CAN1_L": 18,
                   "LINK_H": 22, "LINK_L": 22, "PLUG": 22, "TERM_CAR": 18, "TERM_CAM": 18, "VS_SENSE": 47 / 11, "PLUG_SENSE": 5.91, "N_HM": 4, "N_HC": 4, "N_LM": 4, "N_LC": 4, "P_HM": 4, "P_HC": 4, "P_LM": 4, "P_LC": 4})
LIMIT = {"U1": {"MODE": 5.5, "EN": 70, "VIN": 70, "VOUT": 16, "VCC": 5.5}, "U2": {"EN": 65, "VS": 65, "OV": 65}, "U3": {"EN": 65, "VS": 65, "OV": 65}, "U4": {"VDD": 70, "SENSE": 70, "RESET": 70, "BIST": 6, "BIST_EN": 6},
     "W1": defaultdict(lambda: 7), "W2": {"IN": 62, "EN": 62, "PG": 5.5}, "W4": {"IN": 62, "EN": 62, "FB": 3}, "W3": defaultdict(lambda: 6.5), "W5": defaultdict(lambda: 6.5), "U10": defaultdict(lambda: 6.0, V25=2.9, V11=1.26),
     **{f"U{i}": defaultdict(lambda: 7, CANH=70, CANL=70) for i in (11, 12, 13, 14)}, "U15": defaultdict(lambda: 6), "U16": defaultdict(lambda: 6), "D1": {"A": 100}, "D2": {"A": 100}}
KNOWN = {("U1", "VOUT"): "U1 has already failed when this happens"}
OPEN_DRAIN = {("U4", "RESET"), ("U4", "BIST"), ("W1", "WDO"), ("W1", "RESET"), ("U15", "OUT1"), ("U15", "OUT2"), ("U16", "OUT1"), ("U16", "OUT2"), ("W2", "PG")}
PUSH = {("W3", "Q"), ("W5", "Q"), ("W2", "OUT"), ("W4", "OUT"), *((f"U{i}", "RXD") for i in (11, 12, 13, 14))}
CHIP_OUT = set("CAN0_TX CAN1_TX CAN2_TX LINK_TX RELAY_ON LATCH_SET WDI T_OV T_BIST ALM_ARM ALM_DISARM ALM_SOUND WIND_SET WIND_CLR LED".split())
ALIVE = {"VS", "AON", "V5_UP", "ALM_HOLD", "LATCH_Q", "VIN_F", "IGN", "WIND_12V"}         # can have voltage while the chip has none


def nets():
  out = defaultdict(list)
  for p in PARTS.values():
    for num, (name, net) in p.pins.items():
      if net != NC: out[net].append((p.ref, num, name))
  return out


def ohms(v):
  v = v.split()[0]; return float(v[:-1]) * {"k": 1e3, "M": 1e6}[v[-1]] if v[-1] in "kM" else float(v)


def joined(relay_on, loop=True):
  """Groups of J1 and bus nets that are joined by metal, with the resistors between them."""
  par = {}
  def find(x):
    while par.setdefault(x, x) != x: x = par[x]
    return x
  k = {n: net for n, net in ((num, p[1]) for num, p in PARTS["K1"].pins.items())}
  for a, b in ((("3", "4"), ("6", "5")) if relay_on else (("3", "2"), ("6", "7"))): par[find(k[a])] = find(k[b])
  if loop: par[find("CAN2_L")] = find("TERM_CAM")
  res = defaultdict(float)
  for p in PARTS.values():
    if p.kind == "R" and ohms(p.value) < 1000:
      a, b = (find(p.pins[i][1]) for i in "12")
      if a != b: res[frozenset((a, b))] += 1 / ohms(p.value)
  return find, lambda a, b: 1 / res[frozenset((find(a), find(b)))] if res[frozenset((find(a), find(b)))] else None


def levels(known, off=()):
  """Switch level simulation: 1, 0 or None per net. known: driven nets. Strong beats resistor, smaller resistor beats larger."""
  v = dict(known); v["GND"] = 0
  for _ in range(12):
    new = dict(known); new["GND"] = 0
    for p in PARTS.values():
      if p.kind in ("NFET", "PFET") and p.ref not in off:
        g, s, d = (next(n for nm, n in p.pins.values() if nm == x) for x in "GSD")
        on = v.get(g) == 1 and v.get(s) == 0 if p.kind == "NFET" else v.get(g) == 0 and v.get(s) == 1
        if on and d not in new: new[d] = v[s]
    weak = {"U2_EN": (0, 1)} if v.get("VW") == 1 else {}      # divider R93/R94: above the threshold with 12 V
    for p in PARTS.values():
      if p.kind == "R": pairs, r = [(p.pins["1"][1], p.pins["2"][1]), (p.pins["2"][1], p.pins["1"][1])], ohms(p.value)
      elif p.kind == "D": pairs, r = ([(p.pins["1"][1], p.pins["2"][1])] if v.get(p.pins["1"][1]) == 1 else []), .7
      else: continue
      for a, b in pairs:
        if v.get(a) is not None and b not in new and (b not in weak or r < weak[b][0]): weak[b] = (r, v[a])
    for n, (_, x) in weak.items(): new.setdefault(n, x)
    if new == v: break
    v = new
  return v


def checks():
  bad, n = 0, nets()
  def say(text, problems):
    nonlocal bad; bad += bool(problems); print(f"  {text}: " + ("ok" if not problems else "PROBLEM  " + "; ".join(problems)))
  parts = PARTS.values()
  print(f"{len(PARTS)} parts, {len(n)} nets, {sum(len(x) for x in n.values())} connections")
  print("Wiring")
  say("every net joins at least two pins", [f"{k} only at {v[0][0]}" for k, v in n.items() if len(v) < 2])
  say("one driver per net, chip outputs included", [f"{k}: {len(x)}" for k, v in n.items() if len(x := [p for p in v if (p[0], p[2]) in PUSH or (p[0] == 'U10' and k in CHIP_OUT)]) > 1])
  pulled = lambda net, to=None: [p for p in parts if p.kind == "R" and net in (a := [p.pins["1"][1], p.pins["2"][1]]) and (to is None or (set(a) - {net}) & set(to))]
  say("every open-drain output has a pull-up", [f"{r}.{x}" for r, x in OPEN_DRAIN if not pulled(next(nt for nm, nt in PARTS[r].pins.values() if nm == x), ("V5", "AON", "V5_UP"))])
  say("every supply pin has a capacitor", [f"{p.ref}.{nm}" for p in parts if p.kind == "IC" and p.ref[0] in "UW" for nm, nt in p.pins.values() if nm in ("VCC", "VDD", "VS", "VIN", "IN", "VDD_HV_A", "VDD_HV_B", "VREFH", "V15", "V25", "V11")
     and not any(c.kind == "C" and nt in (c.pins["1"][1], c.pins["2"][1]) for c in parts)])
  say("every transistor gate has a resistor or a driver that is never floating", [p.ref for p in parts if p.kind in ("NFET", "PFET") for nm, nt in p.pins.values() if nm == "G" and nt != "V5" and not pulled(nt) and not any(q[0][0] == "U" and q[2] == "GATE" for q in n[nt])])
  say("every safety chip output that switches something has a safe default", [x for x in sorted(CHIP_OUT - {"LED", "T_OV", "T_BIST", "ALM_ARM", "ALM_SOUND"}) if not pulled(x, ("GND", "V5"))])
  print("Voltages, worst case of every fault and pulse in the separate designs")
  over, seen = [], 0
  for p in parts:
    for nm, nt in p.pins.values():
      lim = LIMIT.get(p.ref, {}); lim = lim[nm] if isinstance(lim, defaultdict) else lim.get(nm)
      if nt == NC or lim is None: continue
      seen += 1
      if V_MAX[nt] > lim and (p.ref, nm) not in KNOWN: over.append(f"{p.ref}.{nm} on {nt}: {V_MAX[nt]:.1f} V, limit {lim} V")
  say(f"{seen} chip pins within their absolute limit", over)
  say("every capacitor rated above the voltage it can see", [f"{p.ref} on {p.pins['1'][1]}" for p in parts if p.kind == "C" and "V" in p.value
     and (14 if p.pins["2"][1] != "GND" else V_MAX[p.pins["1"][1]]) > float(p.value.split()[2])])        # 14 V: gate supplies sit on top of their net
  for (r, nm), why in KNOWN.items(): print(f"    accepted: {r}.{nm} above its limit. {why}")
  feed = []
  for nm, nt in PARTS["U10"].pins.values():
    if nt in ("V5", "GND", NC): continue
    if nt in ALIVE: feed.append(f"{nt} direct")
    for p in pulled(nt):
      o = p.pins["2"][1] if p.pins["1"][1] == nt else p.pins["1"][1]
      if o in ALIVE and ohms(p.value) < 10e3: feed.append(f"{nt} from {o} through {p.value}")
    for p in parts:
      if p.kind == "NFET" and p.ref != "Q10" and nt == p.pins.get("2", (0, 0))[1]: feed.append(f"{nt} through {p.ref}")
  say("nothing feeds the safety chip while it has no power (10k at least)", feed)
  print("Stock camera path")
  find, res = joined(False)
  say("relay off: both CAN wires joined, nothing in series", [] if find("CAN0_H") == find("CAN2_H") and find("CAN0_L") == find("CAN2_L") else ["open"])
  say("ignition passes from car to camera before the fuse", [] if PARTS["J1"].pins["2"][1] == PARTS["J1"].pins["14"][1] == PARTS["F1"].pins["1"][1] else ["no"])
  say("no resistor below 1k across the joined bus", [] if not res("CAN0_H", "CAN0_L") else [f"{res('CAN0_H', 'CAN0_L'):.0f} ohm"])
  find, res = joined(True)
  say("relay on: both wires apart", [] if find("CAN0_H") != find("CAN2_H") and find("CAN0_L") != find("CAN2_L") else ["joined"])
  r2, r0 = res("CAN2_H", "CAN2_L"), res("CAN0_H", "CAN0_L")
  say(f"relay on: camera bus ended with {r2:.0f} ohm, car bus with {'nothing' if not r0 else f'{r0:.0f} ohm'}, as in comma's box", [] if abs(r2 - 60) < 1 and not r0 else ["wrong"])
  print("What happens in each situation (relay / CAN chips / alarm / windshield)")
  chip = {x: 0 for x in CHIP_OUT}
  def state(**kw):
    v = levels(kw); rel = "on" if v.get("RELAY_P") == 1 and v.get("RELAY_N") == 0 else "off"
    return rel, {1: "listen", 0: "send", None: "listen"}[v.get("SILENT")], "ALARM" if v.get("ALM_EN") == 1 else "silent", "off" if v.get("U2_EN") == 0 else "on"
  on = dict(V5=1, AON=1, VS=1, V5_UP=1, VW=1)
  for name, kw, want in (
    ("power just came, chip not started", {**on, "LATCH_Q": 0, "WIND_Q": 0, "ALM_HOLD": 0}, ("off", "listen", "silent", "off")),
    ("running, not engaged", {**on, **chip, "LATCH_Q": 1, "WIND_Q": 1, "ALM_HOLD": 0}, ("off", "send", "silent", "on")),
    ("engaged", {**on, **chip, "LATCH_Q": 1, "WIND_Q": 1, "RELAY_ON": 1, "ALM_ARM": 1, "ALM_HOLD": 1}, ("on", "send", "silent", "on")),
    ("chip hangs with everything on", {**on, **chip, "LATCH_Q": 0, "WIND_Q": 1, "RELAY_ON": 1, "ALM_ARM": 1, "ALM_HOLD": 1}, ("off", "listen", "ALARM", "on")),
    ("5 V cut off while engaged", {"AON": 1, "VS": 1, "V5_UP": 1, "VW": 1, "V5": 0, "LATCH_Q": 0, "WIND_Q": 1, "ALM_HOLD": 1}, ("off", "listen", "ALARM", "on")),
    ("watchdog's own supply lost while engaged", {"V5": 1, "AON": 0, "VS": 1, "V5_UP": 1, "VW": 1, **chip, "RELAY_ON": 1, "ALM_ARM": 1, "ALM_HOLD": 1}, ("off", "listen", "ALARM", "off")),
    ("latch stuck on 'allowed', chip says off", {**on, **chip, "LATCH_Q": 1, "WIND_Q": 1, "ALM_HOLD": 0}, ("off", "send", "silent", "on")),
    ("chip sounds the alarm", {**on, **chip, "LATCH_Q": 1, "WIND_Q": 1, "ALM_SOUND": 1, "ALM_HOLD": 0}, ("off", "send", "ALARM", "on"))):
    got = state(**kw)
    if kw["V5"] == 0: got = (got[0], "listen", *got[2:])      # transceivers have no supply
    say(f"{name}: {' / '.join(got)}", [] if got == want else [f"wanted {want}"])
  print("\n" + ("ALL CHECKS PASS" if not bad else f"{bad} PROBLEM(S)")); return bad


if __name__ == "__main__":
  raise SystemExit(checks() > 0)
