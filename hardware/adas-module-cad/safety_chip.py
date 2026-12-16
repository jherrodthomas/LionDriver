"""5 V budget and chip temperature with the S32K344 and four TCAN1051HG-Q1.

    python safety_chip.py

Currents are datasheet maximums, see SAFETY-CHIP.md. A calculation, not a test.
"""
V = 5.07                                        # highest normal 5 V
CHIP = {85: .180 + .0039, 105: .222 + .004}     # A, both cores at 160 MHz, example configuration 1, maximum
RELAY, REST = .028, .010                        # A; REST: detectors, pull-ups and LED on the complete schematic, estimate
V15 = 1.5                                       # V, core supply if an external transistor makes it
CAN_AVG, CAN_PEAK = .052 / 5, .070              # A, 500 kbit/s with 25 % dominant (typical); while dominant (maximum)
N_CAN, U1_MAX = 4, .6
RTH, TJ_MAX = 36.1, 150                         # K/W, 100-LQFP on NXP's four layer test board
EFF, D1_LOSS, D2_LOSS = .85, .08, .35           # converter efficiency and diode losses, estimates
CAN_BITS, CAN_BYTES = 125, 14                   # one 8 byte message on the wire; the same message packed for the link


def main():
  bad = 0
  avg = CHIP[105] + RELAY + REST + N_CAN * CAN_AVG
  peak = CHIP[105] + RELAY + REST + N_CAN * CAN_PEAK
  bad += peak >= U1_MAX
  print(f"5 V rail: {avg:.2f} A average, {peak:.2f} A with all four transceivers driving at once (converter gives {U1_MAX} A)  {'ok' if peak < U1_MAX else 'TOO MUCH'}")
  p5 = avg * V
  print(f"Power: {p5:.1f} W on the rail, {p5 / EFF + D1_LOSS:.1f} W at the input, {p5 / EFF + D1_LOSS + D2_LOSS:.1f} W of heat in the module")
  for ta, i in CHIP.items():
    tj = ta + i * V * RTH; bad += tj >= TJ_MAX
    print(f"Chip: {i * V:.2f} W, {tj:.0f} C inside with {ta} C air around it (limit {TJ_MAX})  {'ok' if tj < TJ_MAX else 'TOO HOT'}")
    print(f"      with an external transistor for the core: about {ta + i * V15 * RTH:.0f} C at best, {i * (V - V15):.1f} W moves to the transistor")
  msgs = 3 * 500e3 / CAN_BITS
  for rate in (2e6, 5e6):                     # CAN FD frame with 64 bytes: about 30 slow bits, 610 fast bits with stuffing
    share = msgs * CAN_BYTES / 64 * (30 / 500e3 + 610 / rate)
    print(f"Link by CAN FD at {rate / 1e6:.0f} Mbit/s: three completely full buses need {share:.0%} of it")
  raise SystemExit(bad > 0)


if __name__ == "__main__":
  main()
