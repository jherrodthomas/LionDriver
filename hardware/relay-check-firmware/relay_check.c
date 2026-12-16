#include "relay_check.h"

static uint8_t count_up(uint8_t value) {
  return (value < UINT8_MAX) ? (uint8_t)(value + 1U) : value;
}

static bool plausible(uint32_t talk_us, uint32_t open_high_us, uint32_t open_low_us) {
  return (talk_us <= RC_MAX_TIME_US) && (open_high_us <= RC_MAX_TIME_US) && (open_low_us <= RC_MAX_TIME_US);
}

// The products cannot overflow: plausible() limits every time to RC_MAX_TIME_US first.
static bool contact_open(uint32_t talk_us, uint32_t open_us) {
  return (open_us * 1000U) > (talk_us * RC_APART_PERMILLE);
}

static bool contact_closed(uint32_t talk_us, uint32_t open_us) {
  return (open_us * 1000U) < (talk_us * RC_JOINED_PERMILLE);
}

static void stop_passing(rc_state_t *s) {
  s->apart = 0U;
  if (s->passing) {
    s->passing = false;
    s->stops = count_up(s->stops);
  }
}

static void update_pass_through(rc_state_t *s, bool both_open) {
  if (both_open && !s->twin) {
    s->apart = count_up(s->apart);
  } else {
    stop_passing(s);
  }
  if ((s->fault == RC_FAULT_NOT_JOINED) && (s->apart >= RC_CONFIRM_SLOTS) && (s->stops < RC_PASS_STOPS)) {
    s->passing = true;
  }
}

static void judge(rc_state_t *s, bool position_ok) {
  if (position_ok) {
    s->bad = 0U;
    s->good = count_up(s->good);
  } else {
    s->good = 0U;
    s->bad = count_up(s->bad);
    if (s->bad >= RC_CONFIRM_SLOTS) {
      s->fault = s->intercept ? RC_FAULT_NOT_SEPARATED : RC_FAULT_NOT_JOINED;
    }
  }
}

void rc_command(rc_state_t *s, bool intercept) {
  if ((s->fault == RC_FAULT_NONE) && (intercept != s->intercept)) {
    s->intercept = intercept;
    s->settle = RC_SETTLE_SLOTS;
    s->bad = 0U;
    s->good = 0U;
    s->silent = 0U;
    s->apart = 0U;
  }
}

void rc_init(rc_state_t *s) {
  *s = (rc_state_t){0};
}

static bool same_frame(const rc_frame_t *a, const rc_frame_t *b) {
  bool same = a->used && b->used && (a->addr == b->addr) && (a->extended == b->extended) && (a->len == b->len);
  for (uint8_t i = 0U; same && (i < a->len); i++) {
    same = a->data[i] == b->data[i];
  }
  return same;
}

bool rc_on_receive(rc_state_t *s, rc_side_t side, uint32_t addr, bool extended, const uint8_t *data, uint8_t len,
                   uint32_t now_us) {
  const uint8_t own = (side == RC_SIDE_CAR) ? 0U : 1U;
  const uint8_t other = 1U - own;
  rc_frame_t frame = {.time_us = now_us, .addr = addr, .len = (len > 8U) ? 8U : len, .extended = extended, .used = true};
  for (uint8_t i = 0U; i < frame.len; i++) {
    frame.data[i] = data[i];
  }

  bool twin = false;
  for (uint8_t i = 0U; i < RC_RING; i++) {
    const rc_frame_t *seen = &s->ring[other][i];
    if (same_frame(seen, &frame) && ((now_us - seen->time_us) <= RC_TWIN_WINDOW_US)) {
      twin = true;
    }
  }
  s->ring[own][s->ring_next[own]] = frame;
  s->ring_next[own] = (uint8_t)((s->ring_next[own] + 1U) % RC_RING);

  if (twin) {
    s->twin = true;
    s->good = 0U;        // stops forwarding and actuation now, not at the end of the slot
    stop_passing(s);
  }
  return twin;
}

void rc_slot(rc_state_t *s, uint32_t talk_us, uint32_t open_high_us, uint32_t open_low_us, uint32_t now_us) {
  const bool valid = plausible(talk_us, open_high_us, open_low_us);
  const bool both_open = valid && contact_open(talk_us, open_high_us) && contact_open(talk_us, open_low_us);
  const bool both_closed = valid && contact_closed(talk_us, open_high_us) && contact_closed(talk_us, open_low_us);
  const bool enough_traffic = talk_us >= RC_MIN_TALK_US;

  s->last_slot_us = now_us;
  s->ran = true;
  if (s->settle > 0U) {
    s->settle--;
  } else if (!enough_traffic) {
    s->silent = count_up(s->silent);
    if (s->silent >= RC_UNPROVEN_SLOTS) {
      s->good = 0U;      // old proof has expired
    }
  } else {
    s->silent = 0U;
    if (s->fault == RC_FAULT_NONE) {
      judge(s, s->intercept ? (both_open && !s->twin) : both_closed);
    }
    if (!s->intercept) {
      update_pass_through(s, both_open);
    }
  }
  s->twin = false;
}

rc_result_t rc_get(const rc_state_t *s, uint32_t now_us) {
  const bool fresh = s->ran && ((now_us - s->last_slot_us) <= RC_STALE_US);
  const bool unproven = s->silent >= RC_UNPROVEN_SLOTS;
  const bool healthy = fresh && !unproven && (s->fault == RC_FAULT_NONE);
  const bool confirmed = healthy && (s->good >= RC_CONFIRM_SLOTS);

  rc_result_t r = {.fault = s->fault, .unproven = unproven};
  // Off: prove the stock path before switching over. On: stay until something is wrong.
  r.relay_allowed = s->intercept ? healthy : confirmed;
  r.actuation_allowed = s->intercept && confirmed;
  r.forward_allowed = (s->intercept && healthy && (s->good > 0U)) || (fresh && s->passing);
  return r;
}
