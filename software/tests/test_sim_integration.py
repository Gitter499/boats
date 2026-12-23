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
    """All five tasks at Core in one run: urgent tasks break in, the interrupted circle and passage are resumed and still count."""
    from sim.run import mission
    r = mission('core', seed=1, task_times=(55, 150))
    assert all(s.success for s in r.scores), [(s.task.value, s.failures) for s in r.scores]
    names = [s.split(':')[0] for _, s in r.states]
    i = names.index('deliver_water#1')
    assert names[i - 1].startswith('safe_passage') and names[names.index('sprint/core') - 1] in ('idle', 'safe_passage/core')
    assert sum(s.contacts for s in r.scores) == 0
