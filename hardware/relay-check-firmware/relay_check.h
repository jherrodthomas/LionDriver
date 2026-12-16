// Relay position check for the safety module. Draft: never run on hardware.
// Design and reasons: ../adas-module-cad/RELAY-CHECK.md
//
// The module only decides. The caller drives the relay, sends and forwards, and must obey rc_get().
#ifndef RELAY_CHECK_H
#define RELAY_CHECK_H

#include <stdbool.h>
#include <stdint.h>

#define RC_SETTLE_SLOTS 2U        // slots not judged after the relay command changes (20 ms)
#define RC_CONFIRM_SLOTS 3U       // slots in a row that confirm a fault, or confirm a position
#define RC_UNPROVEN_SLOTS 10U     // slots without enough traffic before the position counts as unproven (100 ms)
#define RC_JOINED_PERMILLE 100U   // open time / talking time below this: contact closed
#define RC_APART_PERMILLE 300U    // above this: contact open
#define RC_MIN_TALK_US 100U       // less talking per slot proves nothing
#define RC_MAX_TIME_US 12000U     // a 10 ms slot cannot hold more: the reading is wrong
#define RC_STALE_US 30000U        // no slot for this long: nothing is allowed
#define RC_PASS_STOPS 3U          // pass-through stopped this often stays off until the next power cycle
#define RC_TWIN_WINDOW_US 1000U   // same message on both sides within this time: the bus is joined
#define RC_RING 16U               // messages remembered per side, more than fit in the window at 500 kbit/s

typedef enum { RC_FAULT_NONE = 0, RC_FAULT_NOT_SEPARATED = 1, RC_FAULT_NOT_JOINED = 2 } rc_fault_t;
typedef enum { RC_SIDE_CAR = 0, RC_SIDE_CAMERA = 1 } rc_side_t;

typedef struct {
  uint32_t time_us;
  uint32_t addr;
  uint8_t data[8];
  uint8_t len;
  bool extended;
  bool used;
} rc_frame_t;

typedef struct {
  rc_frame_t ring[2][RC_RING];
  uint32_t last_slot_us;
  uint8_t ring_next[2];
  uint8_t settle;
  uint8_t bad;
  uint8_t good;
  uint8_t silent;
  uint8_t apart;
  uint8_t stops;
  rc_fault_t fault;
  bool intercept;       // relay command
  bool twin;            // a twin message was seen since the last slot
  bool passing;         // pass-through after "not joined"
  bool ran;             // at least one slot was judged since start
} rc_state_t;

typedef struct {
  rc_fault_t fault;       // latched until rc_init()
  bool unproven;          // too little traffic to tell the position
  bool relay_allowed;     // the relay may be switched to, or stay in, intercept. False: release it
  bool actuation_allowed; // own steering and braking messages may be sent
  bool forward_allowed;   // messages may be forwarded between camera and car
} rc_result_t;

// Once per power cycle. Calling it later clears a latched fault, which TSR-506 does not allow.
void rc_init(rc_state_t *s);

// For every message received on either side, before deciding to forward it. Never for the module's own messages.
// Returns true for a twin message: do not forward it.
bool rc_on_receive(rc_state_t *s, rc_side_t side, uint32_t addr, bool extended, const uint8_t *data, uint8_t len,
                   uint32_t now_us);

// Just BEFORE changing the relay output. Forwarding and actuation stop at once, until the new position is proven.
void rc_command(rc_state_t *s, bool intercept);

// Every 10 ms. Times: added up since the last call.
void rc_slot(rc_state_t *s, uint32_t talk_us, uint32_t open_high_us, uint32_t open_low_us, uint32_t now_us);

// Before every use: the answer changes between slots when a twin message arrives or the slots stop.
rc_result_t rc_get(const rc_state_t *s, uint32_t now_us);

#endif
