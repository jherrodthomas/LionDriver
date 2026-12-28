// Replays a randomRun CSV through LionDriver's real C safety code and compares it with Simulink at every 10 ms step.
// Usage: compare_with_c <csv> <panda: 0|1>. Built by compare_with_c.sh, reference build.
// Real C: opendbc safety.h and modes/toyota.h (through libsafety's safety.c) and panda's engaged_mismatch.h,
// heartbeat_monitor.h and heartbeat_siren.h. Copied by hand from panda main.c: the order of calls in safetyTask().
#include <string.h>
#include "opendbc/safety/tests/libsafety/safety.c"
#include "board/drivers/engaged_mismatch.h"
#include "board/drivers/heartbeat_monitor.h"
#include "board/drivers/heartbeat_siren.h"

enum { CRUISE, MAIN_OFF, BRAKE, STANDING, NOT_ENGAGED, HB_LOST, STEER_STOPS, ACCEL_STOPS, CRUISE_LOST, WHEEL_BAD, FLOOD,
       REFUSED, MODE_RESET, OVERRIDE, PLATFORM, PLANNED, INPUTS };

static CANPacket_t frame(unsigned int addr, unsigned char len) {
  CANPacket_t p; memset(&p, 0, sizeof(p)); p.addr = addr; p.data_len_code = len; return p;
}
// Wheel speeds (0x0AA) and brake (0x226) carry no checksum: the last wheel speed ends in byte 7
static void rx(CANPacket_t p) {
  if (p.addr != 0x0AAU && p.addr != 0x226U) p.data[7] = (unsigned char)toyota_compute_checksum(&p);
  safety_rx_hook(&p);
}

static void set_mode(void) {
  if (set_safety_hooks(SAFETY_TOYOTA, 73) != 0) { printf("mode not accepted\n"); exit(2); }
  engaged_mismatch_reset(); heartbeat_siren_reset();
}

static bool safety_task(bool panda) {
  safety_tick();
  if (!panda) return false;
  const bool heartbeat_revoke = heartbeat_monitor_tick();
  bool mismatch_siren = false;
  const bool mismatch_revoke = engaged_mismatch_tick(controls_allowed, heartbeat_engaged, cruise_engaged_prev, &mismatch_siren);
  const bool siren = heartbeat_siren_tick(heartbeat_revoke, controls_allowed, safety_tx_arrival_revoked || mismatch_siren);
  if (heartbeat_revoke || mismatch_revoke) controls_allowed = false;
  return siren;
}

int main(int argc, char **argv) {
  if (argc != 3) return 2;
  const bool panda = argv[2][0] == '1';
  FILE *f = fopen(argv[1], "r"); if (f == NULL) return 2;
  char line[512]; if (fgets(line, sizeof(line), f) == NULL) return 2;
  init_tests(); heartbeat_engaged = false; set_mode();
  int n = 0, state_diffs = 0, siren_diffs = 0, shown = 0, visits[3] = {0}, siren_on = 0, runs = 0, longest = 0, run = 0;
  bool reset_prev = false, siren = false;
  for (; fgets(line, sizeof(line), f) != NULL; n++) {
    int v[INPUTS + 2]; char last[16] = ""; char *s = line;
    for (int k = 0; k < INPUTS + 2; k++) v[k] = (int)strtol(s, &s, 10), s++;
    sscanf(s, "%15[^\r\n]", last);
    set_timer((uint32_t)n * 10000U);
    if (!v[HB_LOST]) { heartbeat_engaged = !v[NOT_ENGAGED]; heartbeat_monitor_reset(); }
    if (v[MODE_RESET] && !reset_prev) {
      set_mode(); siren = false;
    } else {
      CANPacket_t p = frame(0x0AA, 8);
      const int raw = v[STANDING] ? 6767 : 7767;
      for (int w = 0; w < 4; w++) { p.data[2*w] = raw >> 8; p.data[2*w + 1] = raw & 0xFF; }
      if (v[WHEEL_BAD]) p.data[0] |= 0x80;
      rx(p);
      p = frame(0x1D3, 8); p.data[1] = v[MAIN_OFF] ? 0 : 0x80; rx(p);
      p = frame(0x226, 8); p.data[4] = v[BRAKE] ? 0x20 : 0; rx(p);
      rx(frame(0x260, 8));
      p = frame(0x262, 8); p.data[3] = 5 << 1; rx(p);
      if (!v[CRUISE_LOST]) { p = frame(0x1D2, 8); p.data[0] = 0x10 | (v[CRUISE] ? 0x20 : 0); rx(p); }
      for (int k = 0; !v[STEER_STOPS] && k < 1 + v[FLOOD]; k++) {
        p = frame(0x2E4, 5);
        if (v[REFUSED]) { p.data[0] = 1; p.data[1] = 2000 >> 8; p.data[2] = 2000 & 0xFF; }  // over the 1500 limit
        const bool ok = safety_tx_hook(&p);
        if (v[REFUSED] && ok) { printf("the over-limit frame was accepted at step %d\n", n); return 2; }
      }
      if (!v[ACCEL_STOPS] && n % 3 == 0) { p = frame(0x343, 8); safety_tx_hook(&p); }
      siren = safety_task(panda);
    }
    reset_prev = v[MODE_RESET];
    const int state = controls_allowed ? 2 : pcm_engage_pending ? 1 : 0;
    visits[state]++; siren_on += siren;
    const bool ds = state != v[INPUTS], dr = panda && siren != v[INPUTS + 1];
    state_diffs += ds; siren_diffs += dr;
    if (ds) { if (run++ == 0) runs++; if (run > longest) longest = run; } else run = 0;
    if ((ds && run == 1 || (dr && siren_diffs % 100 == 1)) && shown++ < 8)
      printf("  %.2f s: C state %d siren %d, Simulink state %d siren %d (%s)\n", n/100., state, siren, v[INPUTS], v[INPUTS + 1], last);
  }
  printf("%s panda=%d: %d steps, state differs at %d (in %d places, longest %d steps), siren differs at %d. C steps per state %d/%d/%d, siren on %d\n",
         argv[1], panda, n, state_diffs, runs, longest, siren_diffs, visits[0], visits[1], visits[2], siren_on);
  return (state_diffs + siren_diffs) != 0;
}
