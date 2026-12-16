# Relay check, safety chip code

**Draft. Tested on a PC only, never on a chip, a bench or a car. Not reviewed. Not part of LionDriver.**

Decides whether the relay really is where it was told to be, and what the module may do. Design and reasons:
[RELAY-CHECK.md](../adas-module-cad/RELAY-CHECK.md).

| File | Use |
|---|---|
| `relay_check.h`, `relay_check.c` | The module: C11, no dynamic memory, no hardware access, no global state |
| `test_relay_check.py` | 43 tests. Run: `pip install ziglang pytest numpy`, then `pytest -q` |

Built for a Cortex-M7 without warnings: about 1 KB flash, 660 bytes RAM.

## How to use it

```c
static rc_state_t rc;                            // rc_init(&rc) once per power cycle, never again

// receive interrupt, both sides, before the forwarding decision
bool twin = rc_on_receive(&rc, side, addr, extended, data, len, now_us);
bool forward = !twin && rc_get(&rc, now_us).forward_allowed && existing_filter(addr);   // TSR-704 block list

// every 10 ms
rc_slot(&rc, talk_us, open_high_us, open_low_us, now_us);
if (!rc_get(&rc, now_us).relay_allowed) { rc_command(&rc, false); relay_off(); }

// switching
if (want_intercept && rc_get(&rc, now_us).relay_allowed) { rc_command(&rc, true); relay_on(); }

// before every own steering or braking message
if (rc_get(&rc, now_us).actuation_allowed) { send(); }
```

| Answer | Meaning |
|---|---|
| `relay_allowed` | Switch to intercept, or stay there. False: release the relay |
| `forward_allowed` | In intercept after the first good slot, or pass-through after "not joined" |
| `actuation_allowed` | In intercept after three good slots in a row |
| `fault` | Show it to the driver. Latched |

The caller must:

1. **Keep calls apart.** An interrupt must not run `rc_on_receive` in the middle of `rc_slot`, `rc_command` or `rc_get`.
   Wrap those three in a critical section.
2. **Measure three times in hardware** since the last slot, in microseconds: either CAN receive line dominant
   (`talk_us`), and voltage across each contact (`open_high_us`, `open_low_us`). The detector outputs are active low. Pulses under 0.5 us must not count.
3. **Feed only received messages** to `rc_on_receive`, never the module's own, and use one clock for both sides.
   Both sides must be processed within 1 ms of each other, or a twin message is missed.
4. **Use a free-running 32-bit microsecond clock.** Wrap-around is handled.
5. **Not call `rc_init` on a safety-mode change.** Today's code clears the relay fault there; TSR-506 does not allow it.
6. **Keep the existing checks.** This adds to them, and does not replace the watchdog or the message checks.

If the 10 ms call stops for more than 30 ms, every answer turns to "not allowed".

## What was tested

- Each rule on its own, including start-up order, latching, silence, impossible readings and clock wrap.
- 320,000 random slots compared with the Python logic used in the simulation. This found one mistake in the Python: it
  ignored a twin message in a nearly silent slot. The Python was corrected.
- The circuit simulation feeding the C code: 60 runs of drive, failed return and the relay freeing itself.
- Test strength: 94 deliberate one-place changes to the code; the tests caught 89. The other 5 were reviewed: three do
  not change behaviour, one only makes the message memory larger, and one reads a single entry too far, which the
  tests cannot see.

Not done: run on the chip, timing measurement in the interrupt, a MISRA checker, coverage measurement, code review.
All limits (10 ms, 0.2 V, 1 ms and so on) come from simulation and need bench values.
