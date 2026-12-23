// Kill link decision logic. No hardware, no globals, no clock: every input is an argument, so it runs unchanged on the
// ESP32 and in the native tests (software/tests/test_firmware_*.py).
//
//   transmitter  sends {session, counter, RUN?} every 100 ms; STOP goes out at once and is repeated.
//   receiver     permits power only while all of this holds:
//                  - an authenticated RUN frame with a rising counter arrived less than link_timeout_ms ago
//                  - nothing has tripped the latch since a person last held the reset button on the boat
//                  - the autopilot permits it, on the boat that needs that. Before the first launch the receiver waits for this
//                    permission; once power has been on, losing it trips the latch like any other kill
//   session      a random number the receiver draws at every boot and every trip and announces in its status frame.
//                Frames are valid for the current session only, so recordings from before a trip can never re-arm.
//   Any authenticated frame without RUN trips, whatever its session or counter: replaying a STOP can only stop the boat.
//
// Times are uint32_t milliseconds; only differences are used, so the 49.7-day wrap of millis() is harmless.
#pragma once
#include <stddef.h>
#include <stdint.h>
#include <string.h>

namespace estop {

struct Config {
  uint16_t pair_id = 0;                 // one per boat
  uint8_t key[16] = {};
  // link
  uint16_t period_ms = 100;             // transmitter heartbeat
  uint16_t link_timeout_ms = 750;       // receiver: silence before the contactor opens (rule 2 s, our requirement 1 s)
  // transmitter battery (single Li-ion cell)
  uint16_t batt_warn_mv = 3600;         // refuse to arm below this
  uint16_t batt_low_mv = 3400;          // trip below this
  // receiver
  uint16_t reset_hold_ms = 1000;        // reset button hold time
  uint16_t estop_min_mv = 8000;         // coil supply measured after the red button; below = button pressed or wire broken
  uint16_t precharge_ms = 0;            // precharge relay time before the main contactor; 0 = no precharge
  uint32_t precharge_min_mv = 0;        // load-side voltage that must be reached by then; 0 = not checked
  uint32_t weld_mv = 0;                 // load side still above this weld_ms after opening = welded; 0 = not checked
  uint32_t weld_ms = 10000;
  bool ap_required = false;             // autopilot must also permit power (PEP rule 18). Losing the permission with power on trips the latch.
  uint16_t ap_alive_ms = 400;           // and must move its pulse by ap_step_us this often: a hung autopilot repeats its last pulse for ever
  uint16_t ap_step_us = 25;             // the supervisor script alternates by 50 us
};

// ---------------------------------------------------------------------------------------------- SipHash-2-4
inline uint64_t siphash(const uint8_t key[16], const uint8_t* d, size_t n) {
  auto rd = [](const uint8_t* p) { uint64_t v = 0; for (int i = 7; i >= 0; i--) v = v << 8 | p[i]; return v; };
  auto rotl = [](uint64_t x, int b) { return x << b | x >> (64 - b); };
  const uint64_t k0 = rd(key), k1 = rd(key + 8);
  uint64_t a = k0 ^ 0x736f6d6570736575ULL, b = k1 ^ 0x646f72616e646f6dULL;
  uint64_t c = k0 ^ 0x6c7967656e657261ULL, e = k1 ^ 0x7465646279746573ULL;
  auto round = [&] {
    a += b; b = rotl(b, 13) ^ a; a = rotl(a, 32); c += e; e = rotl(e, 16) ^ c;
    a += e; e = rotl(e, 21) ^ a; c += b; b = rotl(b, 17) ^ c; c = rotl(c, 32);
  };
  const size_t full = n & ~size_t(7);
  for (size_t i = 0; i < full; i += 8) { const uint64_t m = rd(d + i); e ^= m; round(); round(); a ^= m; }
  uint64_t last = uint64_t(n) << 56;
  for (size_t i = full; i < n; i++) last |= uint64_t(d[i]) << (8 * (i - full));
  e ^= last; round(); round(); a ^= last; c ^= 0xff;
  for (int i = 0; i < 4; i++) round();
  return a ^ b ^ c ^ e;
}

// ---------------------------------------------------------------------------------------------- frame, 19 bytes
enum Type : uint8_t { T_CMD = 1, T_STATUS = 2 };
enum CmdFlag : uint8_t { RUN = 1, BATT_WARN = 2, BATT_LOW = 4 };
enum StatusFlag : uint8_t { ARMED = 1, POWER_ON = 2, WELDED = 4, WAIT_AUTOPILOT = 8 };

struct Frame {
  uint8_t type = 0;
  uint32_t session = 0, counter = 0;
  uint8_t flags = 0, a = 0, b = 0;      // CMD: a = battery / 20 mV.  STATUS: a = Reason, b = -RSSI of the transmitter in dBm
};
constexpr size_t FRAME_LEN = 19;

inline void put32(uint8_t* p, uint32_t v) { for (int i = 0; i < 4; i++) p[i] = uint8_t(v >> (8 * i)); }
inline uint32_t get32(const uint8_t* p) { return p[0] | p[1] << 8 | p[2] << 16 | uint32_t(p[3]) << 24; }

inline void encode(const Config& c, const Frame& f, uint8_t* o) {
  o[0] = 'K'; o[1] = f.type; o[2] = uint8_t(c.pair_id); o[3] = uint8_t(c.pair_id >> 8);
  put32(o + 4, f.session); put32(o + 8, f.counter);
  o[12] = f.flags; o[13] = f.a; o[14] = f.b;
  put32(o + 15, uint32_t(siphash(c.key, o, 15)));
}

inline bool decode(const Config& c, Type want, const uint8_t* d, size_t n, Frame& f) {
  if (n != FRAME_LEN || d[0] != 'K' || d[1] != want || d[2] != uint8_t(c.pair_id) || d[3] != uint8_t(c.pair_id >> 8)) return false;
  if (get32(d + 15) != uint32_t(siphash(c.key, d, 15))) return false;
  f.type = want; f.session = get32(d + 4); f.counter = get32(d + 8);
  f.flags = d[12]; f.a = d[13]; f.b = d[14];
  return true;
}

// ---------------------------------------------------------------------------------------------- receiver (boat)
enum class Reason : uint8_t { BOOT, LINK_LOST, STOP, TX_BATTERY, RED_BUTTON, PRECHARGE, AUTOPILOT, NONE };
inline const char* name(Reason r) {
  static const char* const n[] = {"BOOT", "LINK LOST", "STOP", "TX BATTERY", "RED BUTTON", "PRECHARGE", "AUTOPILOT", "-"};
  return n[uint8_t(r)];
}
enum class Lamp : uint8_t { KILLED, MANUAL, AUTO };

struct Inputs {
  bool reset_pressed = false;
  uint32_t estop_mv = 0;                // contactor coil supply after the red button
  uint32_t bus_mv = 0;                  // load side of the main contactor
  uint16_t ap_us = 0;                   // autopilot servo pulse; 0 = no pulses. >= 1300 and moving permits power, >= 1800 also means AUTO
};

// True once `raw` has held for `ms`; false immediately after it has been false for `ms`.
class Debounce {
 public:
  explicit Debounce(bool v = false) : out_(v) {}
  bool update(bool raw, uint32_t now, uint32_t ms) {
    if (raw == out_) { busy_ = false; }
    else if (!busy_) { busy_ = true; since_ = now; }
    else if (now - since_ >= ms) { out_ = raw; busy_ = false; }
    return out_;
  }
 private:
  bool out_, busy_ = false;
  uint32_t since_ = 0;
};

class Receiver {
 public:
  Receiver(const Config& c, uint32_t random) : cfg_(c), session_(random | 1) {}

  // A radio frame arrived. Returns true if a status frame should be sent now.
  bool on_frame(const uint8_t* d, size_t n, uint32_t now, uint32_t random, int8_t rssi_dbm = 0) {
    Frame f;
    if (!decode(cfg_, T_CMD, d, n, f)) return false;
    rssi_ = rssi_dbm;
    if (!(f.flags & RUN)) trip(f.flags & BATT_LOW ? Reason::TX_BATTERY : Reason::STOP, now, random);
    if (f.session != session_) return reply(now, 150);        // tell the transmitter the current session
    if (seen_ && f.counter <= counter_) { rejected_++; return false; }    // replay or duplicate
    const bool fresh = link_ok_ && now - t_link_ < cfg_.link_timeout_ms;
    streak_ = fresh && streak_ < 255 ? streak_ + 1 : 1;
    seen_ = link_ok_ = true;
    counter_ = f.counter;
    t_link_ = now;
    flags_ = f.flags;
    batt_ = f.a;
    return reply(now, 1000);
  }

  // Call as often as possible, at least every few milliseconds.
  void tick(uint32_t now, const Inputs& in, uint32_t random) {
    if (link_ok_ && now - t_link_ >= cfg_.link_timeout_ms) {
      trip(Reason::LINK_LOST, now, random);
      new_session(random);                                    // also when already killed: a restarted transmitter counts from 1
    }
    button_ok_ = red_button_.update(in.estop_mv >= cfg_.estop_min_mv, now, 30);
    if (!button_ok_) trip(Reason::RED_BUTTON, now, random);
    if (in.ap_us < 1300) ap_ref_ = 0, ap_moving_ = false;
    else if (!ap_ref_) ap_ref_ = in.ap_us;
    else if (in.ap_us >= ap_ref_ + cfg_.ap_step_us || in.ap_us + cfg_.ap_step_us <= ap_ref_) ap_ref_ = in.ap_us, ap_moving_ = true, t_ap_ = now;
    if (ap_moving_ && now - t_ap_ >= cfg_.ap_alive_ms) ap_moving_ = false;
    permit_ = permit_db_.update(in.ap_us >= 1300 && ap_moving_, now, 60) || !cfg_.ap_required;
    auto_ = auto_db_.update(in.ap_us >= 1800, now, 60);

    // Reset: must be seen released after a trip, then held. A jammed or shorted button therefore never arms.
    const bool pressed = reset_.update(in.reset_pressed, now, 20);
    if (!pressed) { released_ = true; holding_ = false; }
    else if (!holding_) { holding_ = true; t_hold_ = now; }
    else if (!armed_ && released_ && now - t_hold_ >= cfg_.reset_hold_ms) {
      released_ = false;                                      // one attempt per press
      if (!blocker()) { armed_ = true; reason_ = Reason::NONE; sequencing_ = replied_ = false; }
    }

    // Contactor sequence: precharge, check, close. Permission lost after it has started: latched, a person must press reset.
    if (sequencing_ && !permit_) trip(Reason::AUTOPILOT, now, random);
    if (!armed_ || !permit_) {
      // killed, or armed and waiting for the first permission
    } else if (!sequencing_) {
      sequencing_ = true; closed_ = opened_ = false; t_seq_ = now;
    } else if (!closed_ && now - t_seq_ >= cfg_.precharge_ms) {
      if (cfg_.precharge_ms && in.bus_mv < cfg_.precharge_min_mv) trip(Reason::PRECHARGE, now, random);   // short or open load
      else { closed_ = true; t_closed_ = now; }
    }
    if (closed_ && !settled_ && now - t_closed_ >= 200) settled_ = true;
    if (!closed_) settled_ = false;

    // Contactor welded or driver transistor shorted: voltage is still there long after opening.
    if (cfg_.weld_mv && opened_ && now - t_open_ >= cfg_.weld_ms) { opened_ = false; welded_ = in.bus_mv > cfg_.weld_mv; }
    if (welded_ && !sequencing_ && in.bus_mv <= cfg_.weld_mv) welded_ = false;
  }

  // The two power outputs. The link age is checked again here so that a missed tick() cannot keep power on.
  bool main_on(uint32_t now) const { return power(now) && closed_; }
  bool precharge_on(uint32_t now) const { return power(now) && cfg_.precharge_ms && !settled_; }

  size_t build_status(uint8_t* out, uint32_t now) {
    Frame f;
    f.type = T_STATUS; f.session = session_; f.counter = ++tx_count_;
    f.flags = (armed_ ? ARMED : 0) | (main_on(now) ? POWER_ON : 0) | (welded_ ? WELDED : 0) | (armed_ && !permit_ ? WAIT_AUTOPILOT : 0);
    f.a = uint8_t(reason_); f.b = uint8_t(-rssi_);
    encode(cfg_, f, out);
    return FRAME_LEN;
  }

  // Why the reset button would be refused right now; nullptr = it would work.
  const char* blocker() const {
    return !button_ok_ ? "RED BUTTON" : welded_ ? "WELDED" : !link_ok_ || streak_ < 5 ? "NO LINK" : !(flags_ & RUN) ? "TX STOP"
         : flags_ & (BATT_WARN | BATT_LOW) ? "TX BATTERY" : nullptr;
  }
  bool armed() const { return armed_; }
  bool welded() const { return welded_; }
  bool holding() const { return holding_; }
  Reason reason() const { return reason_; }
  Lamp lamp(uint32_t now) const { return !main_on(now) ? Lamp::KILLED : auto_ ? Lamp::AUTO : Lamp::MANUAL; }
  uint16_t tx_batt_mv() const { return batt_ * 20; }
  uint32_t session() const { return session_; }
  uint32_t rejected() const { return rejected_; }

 private:
  bool power(uint32_t now) const {
    return armed_ && permit_ && sequencing_ && link_ok_ && now - t_link_ < cfg_.link_timeout_ms;
  }
  void trip(Reason why, uint32_t now, uint32_t random) {
    released_ = false;                                        // a button held through a trip does not count
    if (!armed_) return;
    armed_ = false;
    reason_ = why;
    if (sequencing_) { sequencing_ = false; opened_ = true; t_open_ = now; }
    closed_ = false;
    replied_ = false;                                         // tell the transmitter at its next frame
    new_session(random);
  }
  void new_session(uint32_t random) {                         // every frame recorded so far is now worthless
    session_ = (random | 1) == session_ ? session_ + 2 : random | 1;
    seen_ = link_ok_ = false;                                 // a flag, because a stale stamp looks fresh again after 2^32 ms
    streak_ = 0;
  }
  bool reply(uint32_t now, uint32_t gap) {
    if (replied_ && now - t_reply_ < gap) return false;
    replied_ = true; t_reply_ = now;
    return true;
  }

  Config cfg_;
  uint32_t session_, counter_ = 0, rejected_ = 0, tx_count_ = 0;
  uint32_t t_ap_ = 0, t_link_ = 0, t_hold_ = 0, t_seq_ = 0, t_closed_ = 0, t_open_ = 0, t_reply_ = 0;
  Reason reason_ = Reason::BOOT;
  uint16_t ap_ref_ = 0;
  bool ap_moving_ = false;
  uint8_t flags_ = 0, batt_ = 0, streak_ = 0;
  int8_t rssi_ = 0;
  bool armed_ = false, button_ok_ = false, seen_ = false, link_ok_ = false, permit_ = false, auto_ = false, replied_ = false;
  bool released_ = false, holding_ = false, sequencing_ = false, closed_ = false, settled_ = false, opened_ = false, welded_ = false;
  Debounce red_button_{false}, permit_db_{false}, auto_db_{false}, reset_{true};
};

// ---------------------------------------------------------------------------------------------- transmitter (handheld)
class Transmitter {
 public:
  explicit Transmitter(const Config& c) : cfg_(c) {}

  // Returns true when a frame should be sent now. switch_closed = STOP button released and its wiring verified.
  bool due(uint32_t now, bool switch_closed, uint16_t batt_mv) {
    const bool closed = stop_.update(switch_closed, now, switch_closed ? 100 : 15);    // 15 ms: contact bounce, own RF
    if (closed != run_) { run_ = closed; now_ = true; burst_ = closed ? 0 : 10; }
    batt_mv_ = batt_mv;
    if (batt_mv >= cfg_.batt_low_mv) { dipping_ = false; }    // must stay low for 2 s: transmit current makes it dip
    else if (!dipping_) { dipping_ = true; t_dip_ = now; }
    else if (now - t_dip_ >= 2000) { low_ = true; }           // latched until the transmitter is recharged and restarted
    const uint32_t period = burst_ ? 40 : cfg_.period_ms;     // the first ten STOP frames go out faster
    if (!now_ && started_ && now - t_tx_ < period) return false;
    now_ = false; started_ = true; t_tx_ = now;
    if (burst_) burst_--;
    return true;
  }

  size_t build(uint8_t* out) {
    Frame f;
    f.type = T_CMD; f.session = session_; f.counter = ++counter_;
    f.flags = (run_ && !low_ ? RUN : 0) | (batt_mv_ < cfg_.batt_warn_mv ? BATT_WARN : 0) | (low_ ? BATT_LOW : 0);
    f.a = uint8_t(batt_mv_ / 20 > 255 ? 255 : batt_mv_ / 20);
    encode(cfg_, f, out);
    return FRAME_LEN;
  }

  bool on_frame(const uint8_t* d, size_t n, uint32_t now) {
    Frame f;
    if (!decode(cfg_, T_STATUS, d, n, f)) return false;
    session_ = f.session; status_ = f; t_status_ = now; heard_ = true;
    return true;
  }

  // Forget the boat after 3 s so that an old status is never shown as current.
  void tick(uint32_t now) { if (heard_ && now - t_status_ >= 3000) heard_ = false; }

  bool running() const { return run_ && !low_; }
  bool low() const { return low_; }
  bool heard() const { return heard_; }
  const Frame& status() const { return status_; }
  void set_counter(uint32_t c) { counter_ = c; }              // tests only

 private:
  Config cfg_;
  Frame status_;
  uint32_t session_ = 0, counter_ = 0, t_tx_ = 0, t_dip_ = 0, t_status_ = 0;
  uint16_t batt_mv_ = 0;
  uint8_t burst_ = 0;
  Debounce stop_{false};
  bool run_ = false, dipping_ = false, low_ = false, now_ = false, started_ = false, heard_ = false;
};

// LoRa time on air in microseconds (explicit header, CRC on, coding rate 4/5, 8-symbol preamble, SF7..SF10 at 500 kHz).
constexpr uint32_t airtime_us(int sf, int bw_khz, int bytes) {
  const int num = 8 * bytes - 4 * sf + 44, den = 4 * sf;
  const int sym = 8 + (num > 0 ? (num + den - 1) / den : 0) * 5;
  return uint32_t((sym * 4 + 49) * ((1000u << sf) / bw_khz) / 4);
}

}  // namespace estop
