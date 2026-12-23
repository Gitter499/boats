// Native tests of kill_logic.h. Built and run by software/tests/test_firmware_logic.py:  logic_test <case>
// Each case prints "name value" lines and exits non-zero on the first violated check.
#include <math.h>
#include <stdio.h>
#include <stdlib.h>

#include <algorithm>
#include <functional>
#include <map>
#include <random>
#include <string>
#include <vector>

#include "../include/kill_logic.h"
using namespace estop;

#define CHECK(c) do { if (!(c)) { printf("FAILED line %d: %s\n", __LINE__, #c); exit(1); } } while (0)
static std::mt19937 rng(1);
static double uni() { return rng() / 4294967296.0; }

static Config config(bool pep = false) {
  Config c;
  c.pair_id = 0x1234;
  for (int i = 0; i < 16; i++) c.key[i] = uint8_t(i * 7 + 1);
  if (pep) { c.precharge_ms = 1500; c.precharge_min_mv = 34000; c.weld_mv = 12000; c.ap_required = true; }
  return c;
}

// Transmitter, receiver and the air between them, in 1 ms steps.
struct Bench {
  Config cfg;
  Transmitter tx;
  Receiver rx;
  Inputs in;
  uint32_t t;
  bool tx_alive = true, closed = true, rx_hung = false, ap_hung = false;
  uint16_t batt = 4000, ap_phase = 0;
  Inputs seen;                                                               // what the receiver was given in the last step
  double loss = 0;
  std::function<bool()> drop = [this] { return loss > 0 && uni() < loss; };
  const uint32_t air = (airtime_us(7, 500, FRAME_LEN) + 999) / 1000 + 1;     // plus SPI and interrupt time
  uint32_t busy = 0;
  struct Shot { uint32_t at; bool up; uint8_t d[FRAME_LEN]; };
  std::vector<Shot> flying;
  std::vector<std::vector<uint8_t>> heard;                                    // everything an eavesdropper recorded

  explicit Bench(uint32_t t0 = 0, Config c = config()) : cfg(c), tx(c), rx(c, rng()), t(t0) {
    in.estop_mv = 12000; in.ap_us = 2000; in.bus_mv = 0;
  }
  void step() {
    if (busy) busy--;
    if (tx_alive && !busy && tx.due(t, closed, batt)) {
      Shot s{t + air, true, {}};
      tx.build(s.d);
      heard.emplace_back(s.d, s.d + FRAME_LEN);
      flying.push_back(s);
      busy = air;                                                             // half duplex
    }
    for (size_t i = 0; i < flying.size();) {
      if (flying[i].at != t) { i++; continue; }
      Shot s = flying[i];
      flying.erase(flying.begin() + i);
      if (drop()) continue;
      if (s.up) {
        if (!rx_hung && rx.on_frame(s.d, FRAME_LEN, t, rng(), -60)) {
          Shot r{t + air, false, {}};
          rx.build_status(r.d, t);
          flying.push_back(r);
        }
      } else if (tx_alive && !busy) {
        tx.on_frame(s.d, FRAME_LEN, t);
      }
    }
    if (!ap_hung) ap_phase = t / 100 % 2 * 50;                                // pep_supervisor.lua moves the pulse on every pass
    seen = in;
    if (in.ap_us >= 1300) seen.ap_us = uint16_t(in.ap_us + ap_phase);
    if (!rx_hung) rx.tick(t, seen, rng());
    if (cfg.weld_mv && rx.main_on(t)) in.bus_mv = 48000;
    else if (cfg.weld_mv && rx.precharge_on(t)) in.bus_mv = std::min<uint32_t>(48000, in.bus_mv + 100);
    else if (in.bus_mv > 10) in.bus_mv -= 10;
    t++;
  }
  void run(uint32_t ms) { while (ms--) step(); }
  bool power() const { return rx.main_on(t); }
  void press(uint32_t ms = 1100) { in.reset_pressed = true; run(ms); in.reset_pressed = false; run(50); }
  Bench& arm() { run(1500); press(); run(cfg.precharge_ms + 100); CHECK(power()); return *this; }
  uint32_t until_off(uint32_t limit = 5000) {
    uint32_t t0 = t;
    while (power()) { CHECK(t - t0 < limit); step(); }
    return t - t0;
  }
};

static void siphash_vector() {                                 // reference vector, SipHash paper appendix A
  uint8_t key[16], msg[15];
  for (int i = 0; i < 16; i++) key[i] = i;
  for (int i = 0; i < 15; i++) msg[i] = i;
  CHECK(siphash(key, msg, 15) == 0xa129ca6149be45e5ULL);
}

static const uint32_t EPOCHS[] = {0, 1, 86400000u, 0x7FFFFF00u, 0xFFFFF000u, 0xFFFFF448u, 0xFFFFFA00u};   // incl. both wraps

static void cutoff_link_loss() {                               // transmitter dies at every millisecond of its cycle
  uint32_t lo = ~0u, hi = 0, n = 0;
  for (uint32_t e : EPOCHS)
    for (uint32_t phase = 0; phase < 1100; phase++) {
      Bench b(e - 2700 + (e ? 0 : 2700));
      b.arm().run(phase);
      b.tx_alive = false;
      b.flying.clear();
      const uint32_t ms = b.until_off();
      b.step();
      lo = std::min(lo, ms); hi = std::max(hi, ms); n++;
      CHECK(b.rx.reason() == Reason::LINK_LOST);
    }
  printf("cases %u\nmin_ms %u\nmax_ms %u\n", n, lo, hi);
  CHECK(hi <= 1000 && lo >= 600);
}

static void cutoff_stop() {
  for (double loss : {0.0, 0.3, 0.6}) {
    std::vector<uint32_t> v;
    for (uint32_t phase = 0; phase < 3000; phase++) {
      Bench b(EPOCHS[phase % 7]);
      b.arm().run(phase % 1100);
      b.loss = loss;
      if (!b.power()) continue;
      b.closed = false;
      v.push_back(b.until_off());
    }
    std::sort(v.begin(), v.end());
    printf("loss_%.0f_median_ms %u\nloss_%.0f_p99_ms %u\nloss_%.0f_max_ms %u\n", loss * 100, v[v.size() / 2], loss * 100, v[v.size() * 99 / 100], loss * 100, v.back());
    CHECK(v.back() <= 1000);
    if (loss == 0) CHECK(v.back() <= 100);
  }
}

static void latch_holds() {                                    // after every kind of trip nothing but the boat's button restores power
  using F = std::function<void(Bench&)>;
  const std::pair<const char*, F> trips[] = {
      {"stop", [](Bench& b) { b.closed = false; b.run(300); b.closed = true; }},
      {"link", [](Bench& b) { b.tx_alive = false; b.run(1000); b.tx_alive = true; }},
      {"button", [](Bench& b) { b.in.estop_mv = 0; b.run(100); b.in.estop_mv = 12000; }},
      {"battery", [](Bench& b) { b.batt = 3300; b.run(3000); }},
      {"tx_restart", [](Bench& b) { b.tx = Transmitter(b.cfg); }},
      {"rx_restart", [](Bench& b) { b.rx.~Receiver(); new (&b.rx) Receiver(b.cfg, rng()); }}};
  for (auto& [label, trip] : trips) {
    Bench b(0xFFFFF000u);
    b.arm();
    trip(b);
    b.run(1500);
    CHECK(!b.power());
    for (int i = 0; i < 600; i++) {                            // one simulated minute of healthy link and changing autopilot
      if (i % 50 == 0) b.in.ap_us = uint16_t(rng() % 2200);
      b.run(100);
      CHECK(!b.power());
    }
    if (std::string(label) != "battery") { b.in.ap_us = 2000; b.press(); b.run(100); CHECK(b.power()); }
    else { b.press(); CHECK(!b.power()); }                     // low cell: stays off until the transmitter is recharged
  }
  // Button jammed or held through a trip: no re-arm. Too short a press: no arm. Arming needs TX in RUN.
  Bench b; b.arm();
  b.in.reset_pressed = true; b.run(100); b.closed = false; b.run(200); b.closed = true; b.run(5000); CHECK(!b.power());
  b.in.reset_pressed = false; b.run(100); b.press(900); CHECK(!b.power());
  b.closed = false; b.run(300); b.press(3000); CHECK(!b.power()); b.closed = true; b.run(3000); CHECK(!b.power());
  b.press(); CHECK(b.power());
  Bench w; w.batt = 3550; w.run(1500); w.press(); CHECK(!w.power());            // weak cell: may finish a run, not start one
}

static void replay_attack() {
  size_t frames = 0;
  for (int round = 0; round < 20; round++) {
    Bench b{uint32_t(rng())};
    b.arm().run(20000);
    // While armed: old frames replayed during a real link loss must not delay the cut.
    b.tx_alive = false; b.flying.clear();
    uint32_t t0 = b.t;
    std::vector<std::vector<uint8_t>> runs;                    // a replayed STOP would trip, so replay RUN frames only
    for (auto& f : b.heard) if (f[12] & RUN) runs.push_back(f);
    while (b.power()) {
      auto& f = round % 2 ? runs.back() : runs[rng() % runs.size()];
      b.rx.on_frame(f.data(), f.size(), b.t, rng());
      b.step();
      CHECK(b.t - t0 <= 860);
    }
    // While killed: replay the whole recording in order, at speed, holding and pressing the reset button.
    for (int pass = 0; pass < 3; pass++)
      for (auto& f : b.heard) {
        b.rx.on_frame(f.data(), f.size(), b.t, rng());
        b.in.reset_pressed = (b.t / 1500) % 2;
        b.run(20);
        CHECK(!b.rx.armed());
        frames++;
      }
    // Same after a receiver power cycle.
    Bench c(b.t);
    for (auto& f : b.heard) {
      c.rx.on_frame(f.data(), f.size(), c.t, rng());
      c.tx_alive = false;
      c.in.reset_pressed = (c.t / 1500) % 2;
      c.run(20);
      CHECK(!c.rx.armed());
      frames++;
    }
  }
  printf("replayed_frames %zu\n", frames);
}

static void foreign_transmitters() {
  Config other_id = config(), other_key = config();
  other_id.pair_id ^= 1;
  other_key.key[3] ^= 0x10;
  for (const Config& c : {other_id, other_key}) {
    Bench b;
    b.arm();
    Transmitter theirs(c);
    uint8_t f[FRAME_LEN];
    for (int i = 0; i < 20000; i++) {                          // a neighbour in STOP on our channel does not touch us
      if (theirs.due(b.t, false, 4000)) { theirs.build(f); b.rx.on_frame(f, FRAME_LEN, b.t, rng()); }
      b.step();
      CHECK(b.power());
    }
    b.tx_alive = false;                                        // and in RUN does not keep our boat alive
    uint32_t t0 = b.t;
    while (b.power()) {
      if (theirs.due(b.t, true, 4000)) { theirs.build(f); b.rx.on_frame(f, FRAME_LEN, b.t, rng()); }
      b.step();
      CHECK(b.t - t0 <= 860);
    }
  }
}

static void corrupted_frames() {
  Config c = config();
  Frame f, g;
  f.type = T_CMD; f.session = 77; f.counter = 5; f.flags = RUN; f.a = 200;
  uint8_t d[FRAME_LEN], x[64];
  encode(c, f, d);
  CHECK(decode(c, T_CMD, d, FRAME_LEN, g) && g.counter == 5 && !decode(c, T_STATUS, d, FRAME_LEN, g));
  for (int i = 0; i < int(FRAME_LEN) * 8; i++)                 // every one- and two-bit error
    for (int j = i; j < int(FRAME_LEN) * 8; j++) {
      memcpy(x, d, FRAME_LEN);
      x[i / 8] ^= 1 << i % 8;
      if (j != i) x[j / 8] ^= 1 << j % 8;
      CHECK(!decode(c, T_CMD, x, FRAME_LEN, g));
    }
  for (size_t n = 0; n < 64; n++) if (n != FRAME_LEN) CHECK(!decode(c, T_CMD, x, n, g));
  uint32_t hits = 0;
  const uint32_t tries = 20000000;
  for (uint32_t i = 0; i < tries; i++) {                       // right header, random rest
    for (int k = 4; k < 19; k += 4) { uint32_t r = rng(); memcpy(x + k, &r, 4); }
    memcpy(x, d, 4);
    hits += decode(c, T_CMD, x, FRAME_LEN, g);
  }
  printf("bit_errors 11628\nrandom_frames %u\naccepted %u\n", tries, hits);
  CHECK(hits == 0);
}

static void counter_wrap() {
  Bench b;
  b.run(1500);
  b.tx.set_counter(0xFFFFFFFFu - 40);
  b.press();
  CHECK(b.power());
  const uint32_t ms = b.until_off(10000);                      // counter falls to 0: treated as a replay, so it trips
  b.run(1000);
  CHECK(b.rx.reason() == Reason::LINK_LOST);
  b.press();
  CHECK(b.power());                                            // and works again after a normal reset
  b.run(10000);
  CHECK(b.power());
  printf("tripped_after_ms %u\nyears_to_wrap %.1f\n", ms, 4294967296.0 * 0.1 / 86400 / 365);
}

static void stale_stamp_49_days() {                            // a link stamp must not become fresh again when millis() comes round
  Bench b;
  b.run(1000);
  b.tx_alive = false;
  b.flying.clear();
  b.in.reset_pressed = false;
  uint32_t n = 0;
  for (uint64_t k = 0; k < (1ULL << 32) + 2000; k += 7, n++) {
    b.t += 7;
    b.in.reset_pressed = k % 4200 < 2100;                      // somebody presses reset all the way through
    b.rx.tick(b.t, b.in, 12345);
    CHECK(!b.rx.armed());
  }
  printf("ticks %u\n", n);
}

static void invariant_fuzz() {                                 // random everything against an independent statement of the rules
  uint64_t steps = 0, on = 0, arms = 0;
  for (int round = 0; round < 120; round++) {
    const bool pep = round % 2;
    Bench b{uint32_t(rng()), config(pep)};
    uint32_t good_at = 0, estop_ok = 0, press_start = 0, released_at = 0, ap_ok = 0, ap_moved = 0;
    uint16_t ap_before = 0;
    bool have_good = false, was_armed = false, pressed = false;
    double bad_p = pow(10, -2 - 3 * uni());
    for (int i = 0; i < 100000; i++) {
      if (uni() < bad_p) b.closed = !b.closed;
      if (!b.closed && uni() < 0.01) b.closed = true;
      if (uni() < bad_p / 4) { b.tx = Transmitter(b.cfg); }
      if (uni() < bad_p) b.in.estop_mv = 0; else if (uni() < 0.005) b.in.estop_mv = 12000;
      if (uni() < bad_p) b.in.ap_us = uint16_t(rng() % 1200); else if (uni() < 0.005) b.in.ap_us = 1500 + rng() % 600;
      if (uni() < bad_p) b.ap_hung = true; else if (uni() < 0.002) b.ap_hung = false;
      if (uni() < bad_p) b.loss = uni() < 0.5 ? 0 : uni();
      if (uni() < bad_p / 20) b.batt = uint16_t(3000 + rng() % 1200);
      if (uni() < 0.0008) b.in.reset_pressed = !b.in.reset_pressed;
      // Oracle input: did an authentic RUN frame reach the receiver in this step?
      const Bench::Shot* landing = nullptr;
      for (auto& s : b.flying) if (s.up && s.at == b.t) landing = &s;
      bool run_frame = landing && (landing->d[12] & RUN);
      const uint32_t now = b.t;
      if (b.in.reset_pressed && !pressed && now - released_at > 20) press_start = now;     // shorter gaps are contact bounce
      if (!b.in.reset_pressed && pressed) released_at = now;
      pressed = b.in.reset_pressed;
      if (b.in.estop_mv >= 8000) estop_ok = now;
      if (b.in.ap_us >= 1300) ap_ok = now;
      b.step();
      if (b.seen.ap_us != ap_before) { ap_before = b.seen.ap_us; ap_moved = now; }
      if (run_frame) { good_at = now; have_good = true; }
      if (b.rx.armed() && !was_armed) {
        arms++;
        CHECK((pressed || now - released_at <= 20) && now - press_start >= 1000);           // only ever from a full press
      }
      was_armed = b.rx.armed();
      if (b.rx.main_on(now) || b.rx.precharge_on(now)) {
        on++;
        CHECK(have_good && now - good_at < 750);
        CHECK(now - estop_ok <= 32);
        CHECK(!pep || now - ap_ok <= 62);
        CHECK(!pep || now - ap_moved <= 462);                                               // a frozen pulse is not permission
        CHECK(b.rx.armed());
      }
      steps++;
    }
  }
  printf("steps %llu\npower_on_steps %llu\narm_events %llu\n", (unsigned long long)steps, (unsigned long long)on, (unsigned long long)arms);
  CHECK(on > steps / 50 && arms > 100);
}

static void nuisance_trips() {                                 // why 10 Hz: trips per hour under packet loss, 5 Hz against 10 Hz
  for (int period : {200, 100})
    for (double p : {0.05, 0.15, 0.30}) {
      const double hours = 20000;
      uint64_t trips = 0;
      const int need = 750 / period + (750 % period ? 1 : 0);  // consecutive losses that let 750 ms pass
      int lost = 0;
      for (uint64_t i = 0; i < uint64_t(hours * 3.6e6 / period / 20); i++) {
        if (uni() < p) { if (++lost == need) { trips++; lost = 0; } } else lost = 0;
      }
      printf("period_%d_loss_%.0f_trips_per_hour %.5f\n", period, p * 100, trips / (hours / 20));
    }
}

static void hung_receiver() {                                  // tick() stops: main_on() alone still expires
  Bench b;
  b.arm();
  b.rx_hung = true;
  const uint32_t ms = b.until_off();
  printf("ms %u\n", ms);
  CHECK(ms <= 750);
}

static void pep_sequence() {
  Bench b(0xFFFFF800u, config(true));
  b.in.ap_us = 1000;
  b.run(1500); b.press();
  CHECK(b.rx.armed() && !b.power() && !b.rx.precharge_on(b.t));                  // latched, waiting for the autopilot
  b.run(20000); CHECK(!b.power());
  b.in.ap_us = 2000;
  uint32_t t0 = b.t;
  while (!b.rx.precharge_on(b.t)) b.step();
  const uint32_t t1 = b.t;
  while (!b.power()) { CHECK(b.rx.precharge_on(b.t)); b.step(); }
  printf("permit_to_precharge_ms %u\nprecharge_ms %u\n", t1 - t0, b.t - t1);
  CHECK(b.t - t1 >= 1500 && b.rx.precharge_on(b.t));
  b.run(300); CHECK(b.power() && !b.rx.precharge_on(b.t) && b.rx.lamp(b.t) == Lamp::AUTO);
  b.in.ap_us = 1500; b.run(100); CHECK(b.power() && b.rx.lamp(b.t) == Lamp::MANUAL);
  uint32_t worst = 0;
  for (uint16_t us : {0, 1000, 1299}) {                        // autopilot silent, denying, or just below the band
    b.in.ap_us = us;
    worst = std::max(worst, b.until_off());
    CHECK(!b.rx.armed() && b.rx.reason() == Reason::AUTOPILOT);
    b.in.ap_us = 2000; b.run(20000); CHECK(!b.power());        // permission back: nothing happens
    b.press(); b.run(1700); CHECK(b.power());                  // only a person at the boat closes it again
  }
  printf("permit_lost_to_open_ms %u\n", worst);
  for (int i = 0; i < 20; i++) {                               // autopilot hangs and repeats its last pulse, at any phase
    b.run(rng() % 200); b.ap_hung = true;
    const uint32_t ms = b.until_off();
    CHECK(ms <= 462 && ms >= 300);
    b.run(3000); CHECK(!b.power());
    b.ap_hung = false; b.run(5000); CHECK(!b.power());
    b.press(); b.run(1700); CHECK(b.power());
  }
  // Precharge that does not reach voltage (shorted load, blown fuse, open resistor) never closes the contactor.
  Bench s(0, config(true));
  s.run(1500);
  s.cfg.weld_mv = 0;                                           // bench stops modelling the bus; it stays at 0 V
  s.press(); s.run(3000);
  CHECK(!s.rx.armed() && s.rx.reason() == Reason::PRECHARGE);
  // Welded contactor: found 10 s after the kill, reset refused until the voltage is gone.
  Bench w(0, config(true));
  w.arm();
  w.cfg.weld_mv = 0;
  w.closed = false; w.run(200); w.closed = true;
  for (int i = 0; i < 11000; i++) { w.in.bus_mv = 48000; w.step(); }
  CHECK(w.rx.welded());
  for (int i = 0; i < 1200; i++) { w.in.bus_mv = 48000; w.in.reset_pressed = true; w.step(); }
  CHECK(!w.rx.armed() && std::string(w.rx.blocker()) == "WELDED");
  w.in.reset_pressed = false; w.in.bus_mv = 0; w.run(100);
  CHECK(!w.rx.welded());
}

static void battery_rules() {
  Bench b; b.arm();
  b.batt = 3300; b.run(1900); b.batt = 3700; b.run(1000); CHECK(b.power());      // short sag under transmit current
  b.batt = 3300;
  const uint32_t ms = b.until_off();
  CHECK(b.rx.reason() == Reason::TX_BATTERY && ms >= 2000 && ms < 2200);
  printf("low_battery_ms %u\n", ms);
}

static void airtime() {
  printf("sf7_us %u\nsf8_us %u\nduty_percent %.1f\n", airtime_us(7, 500, FRAME_LEN), airtime_us(8, 500, FRAME_LEN),
         airtime_us(7, 500, FRAME_LEN) / 1000.0);
}

int main(int argc, char** argv) {
  const std::map<std::string, void (*)()> cases = {
      {"siphash_vector", siphash_vector}, {"cutoff_link_loss", cutoff_link_loss}, {"cutoff_stop", cutoff_stop}, {"latch_holds", latch_holds},
      {"replay_attack", replay_attack}, {"foreign_transmitters", foreign_transmitters}, {"corrupted_frames", corrupted_frames},
      {"counter_wrap", counter_wrap}, {"stale_stamp_49_days", stale_stamp_49_days}, {"invariant_fuzz", invariant_fuzz},
      {"nuisance_trips", nuisance_trips}, {"hung_receiver", hung_receiver}, {"pep_sequence", pep_sequence}, {"battery_rules", battery_rules},
      {"airtime", airtime}};
  if (argc < 2) { for (auto& c : cases) puts(c.first.c_str()); return 0; }
  cases.at(argv[1])();
}
