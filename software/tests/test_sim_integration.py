"""The whole software chain in the simulator: perception map, behaviours, control, comms."""
import math

import numpy as np
import pytest

from sim.run import simulate


def test_heartbeats_reach_robocommand_with_a_position():
    """Full run through the real comms encoder: rate limiter, acknowledgements and other reports compete for the slot."""
    r = simulate('delivery', 'core', 3, wind=4, wire=True)
    assert r.score.success, r.score.failures                      # the tasking also came in through the decoder
    msgs = r.link.received
    beats = [m for m in msgs if m['body']['kind'] == 'heartbeat']
    t = np.array([m['t'] for m in beats])
    assert t[0] < 1.5 and len(t) >= math.floor(r.referee.track[-1][0]) - 1
    gaps = np.diff(t)
    assert gaps.min() >= 0.9 - 1e-6 and gaps.max() <= 1.2 + 1e-6, (gaps.min(), gaps.max())
    assert max(np.searchsorted([m['t'] for m in msgs], a + 1.0 - 1e-6) - i for i, a in enumerate(m['t'] for m in msgs)) <= 5     # rule: 5 per second
    # the position is the boat's, within GNSS error, at the time it was sent
    track = np.array(r.referee.track)
    for m in beats:
        b = m['body']
        x, y = r.link.frame.to_local(b['lat'], b['lon'])
        i = np.searchsorted(track[:, 0], b['t'] if 't' in b else m['t'])
        i = min(i, len(track) - 1)
        assert math.hypot(x - track[i, 1], y - track[i, 2]) < 8.0
    assert {m['body']['kind'] for m in msgs} >= {'heartbeat', 'ack', 'delivery'}
    assert 'delivery' in {b['body'].get('task') for b in beats}


def test_whole_mission_with_two_interruptions():
    """All five tasks at Core in one run. The first urgent task breaks into the passage when it is half done, the second into the
    sprint: both are put aside, taken up again and still count. Timed by what the boat is doing, not by the clock, so that a
    faster boat cannot make the test prove nothing."""
    from sim.run import mission
    into, since = ['safe_passage', 'sprint'], {}

    def tick(veh, world, ctx, ex):
        job = ex.label.split(':')[0]
        since.setdefault(job, veh.t)
        waiting = [k for s in world.scenes for k in s.taskings if k.t > veh.t]
        for k in waiting:
            k.t = math.inf
        if into and waiting and job.startswith(into[0]) and veh.t - since[job] > 12:
            waiting[0].t = veh.t
            into.pop(0)

    r = mission('core', seed=1, on_tick=tick)
    assert not into, 'a task was over before it could be interrupted'
    assert all(s.success for s in r.scores), [(s.task.value, s.failures) for s in r.scores]
    # one job after the other, without the single step of 'idle' in which the next one is chosen
    names = [s.split(':')[0] for (t, s), (t1, _) in zip(r.states, r.states[1:] + [(math.inf, '')]) if s != 'idle' or t1 - t > 0.25]
    names = [n for i, n in enumerate(names) if i == 0 or n != names[i - 1]]
    for urgent, broken in (('deliver_water#1', 'safe_passage/core'), ('rally#2', 'sprint/core')):
        i = names.index(urgent)
        assert (names[i - 1], names[i + 1]) == (broken, broken), names
    assert sum(s.contacts for s in r.scores) == 0


@pytest.mark.parametrize('seed', [1, 2, 3])
def test_low_battery_in_the_slip_brings_the_boat_home(seed):
    """The voltage drops while the boat is docked: it backs out, crosses the course to where it started and waits, touching nothing."""
    from sim.run import mission
    seen = {}

    def tick(veh, world, ctx, ex):
        seen.setdefault('start', (veh.x, veh.y))
        if ex.label.startswith('marina') and ex.label.endswith(':hold'):
            veh.nav_sensor.battery_v = 13.8
            seen.setdefault('low', veh.t)

    r = mission('core', seed=seed, on_tick=tick)
    t, x, y = np.array(r.referee.track)[-1, :3]
    print(f"seed {seed}: battery low at {seen['low']:.0f} s, {math.hypot(x - seen['start'][0], y - seen['start'][1]):.1f} m from the start at {t:.0f} s")
    assert r.states[-1][1] == 'home' and math.hypot(x - seen['start'][0], y - seen['start'][1]) < 5.0      # GNSS wanders by metres in between
    assert not [c for c in r.referee.contacts if c[0] > seen['low']]
