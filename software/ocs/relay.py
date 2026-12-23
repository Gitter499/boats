"""Shore relay: boat (UDP over Wi-Fi) <-> RoboCommand (wired Ethernet). Run on the OCS laptop:

    python -m ocs.relay [--config config/comms.yaml]

The boat has no route to RoboCommand; this program is the only system on that network. In the other direction the rules
forbid operator control data while the boat is autonomous. This file is built so that it has none to send:
  * the only thing ever queued for the boat is the byte string RoboCommand sent, in Relay._forward();
  * there is no operator input: no stdin, no command-line action, and the status page answers GET only;
  * the boat decodes those original bytes itself and keeps only the words in helm.comms.wire.TASKING_FIELDS.
Driving is by the RC transmitter on its own link, killing by the 915 MHz kill link. Neither passes through here.

Clock: sent_at is stamped here. RoboCommand serves NTP at 10.10.10.1; point the OS at it (chrony: `server 10.10.10.1
iburst prefer`). The relay also measures the offset itself and corrects sent_at, so an unsynchronised laptop still
reports correct times.
"""
from __future__ import annotations
import argparse
import base64
import json
import socket
import struct
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

from helm.comms import CONFIG, load_config
from helm.comms.link import MonotonicClock, RoboCommandClient, recv
from helm.comms.reliable import Endpoint


class Journal:
    """Event reports on disk until sent, so a relay crash or restart loses nothing and seq keeps rising."""
    SEQ_BLOCK = 100

    def __init__(self, path: str):
        self.next_seq, self.pending = 1, []
        self._n = self._reserved = 0
        self._f = None
        if not path:
            return
        p = Path(path)
        p.parent.mkdir(parents=True, exist_ok=True)
        open_items: dict[int, dict] = {}
        for line in p.read_text().splitlines() if p.exists() else ():
            try:
                d = json.loads(line)
            except ValueError:                                # torn last line after a crash
                continue
            self._n = max(self._n, d.get('id', 0))
            self.next_seq = max(self.next_seq, d.get('seq', 0))
            if 'report' in d:
                open_items[d['id']] = d['report']
            open_items.pop(d.get('done'), None)
        self.pending = [{**r, '_id': i} for i, r in open_items.items()]
        self._f = p.open('a', buffering=1)

    def _write(self, d: dict) -> None:
        if self._f:
            self._f.write(json.dumps(d) + '\n')

    def add(self, report: dict) -> dict:
        self._n += 1
        self._write({'id': self._n, 'report': report})
        return {**report, '_id': self._n}

    def done(self, report: dict) -> None:
        if '_id' in report:                                   # heartbeats are not journalled
            self._write({'done': report['_id']})

    def reserve(self, seq: int) -> None:
        """Note a block of sequence numbers as used before using them; a restart continues after the block."""
        if seq >= self._reserved:
            self._reserved = seq + self.SEQ_BLOCK
            self._write({'seq': self._reserved})


def ntp_offset(host: str, port: int = 123, timeout: float = 1.0) -> float:
    """Seconds to add to this computer's clock (RFC 4330 client)."""
    epoch = 2208988800
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as s:
        s.settimeout(timeout)
        t0 = time.time()
        s.sendto(b'\x23' + bytes(39) + struct.pack('!II', int(t0 + epoch), int(t0 % 1 * 2**32)), (host, port))
        data = s.recvfrom(256)[0]
        t3 = time.time()
    rx, rxf, tx, txf = struct.unpack('!4I', data[32:48])
    return ((rx - epoch + rxf / 2**32 - t0) + (tx - epoch + txf / 2**32 - t3)) / 2


class Relay:
    def __init__(self, cfg: dict, clock=None):
        self.cfg, self.clock = cfg, clock or MonotonicClock()
        self.offset, self.ntp_ok = 0.0, False
        self.journal = Journal(cfg['relay']['journal'])
        self.rc = RoboCommandClient(cfg, clock=self.clock, utc=lambda: time.time() + self.offset, first_seq=self.journal.next_seq)
        self.rc.on_done = self.journal.done
        for r in self.journal.pending:
            self.rc.put(r)
        self.ep = Endpoint('relay', cfg['boat_link']['key'], cfg['boat_link']['resend_s'])
        self.sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        self.sock.bind(('0.0.0.0', cfg['boat_link']['port']))
        self.sock.setblocking(False)
        self.boat_addr = None
        self.heartbeat: dict = {}
        self.reports: deque = deque(maxlen=12)
        self.taskings: deque = deque(maxlen=12)

    def _forward(self, channel: str, server_bytes: bytes) -> None:
        self.ep.queue({'ch': channel, 'raw': base64.b64encode(server_bytes).decode()})
        try:                                                  # decoded copy for the status page only
            self.taskings.append(self.rc.backend.decode(channel, server_bytes))
        except Exception as e:
            self.taskings.append({'kind': f'undecodable: {e}'})

    def step(self) -> None:
        t = self.clock.now()
        while (got := recv(self.sock)) is not None:
            data, addr = got
            heard = self.ep.t_heard
            items = self.ep.feed(data, t)
            if self.ep.t_heard != heard or items:             # authenticated: this is where the boat is
                self.boat_addr = addr
            for r in items:
                if r['kind'] == 'heartbeat':
                    self.heartbeat = r
                    self.rc.put(r)
                else:
                    self.reports.append(r)
                    self.rc.put(self.journal.add(r))
        self.journal.reserve(self.rc.seq)
        for channel, data in self.rc.step():
            self._forward(channel, data)
        while self.boat_addr and (pkt := self.ep.pump(t)) is not None:
            try:
                self.sock.sendto(pkt, self.boat_addr)
            except OSError:
                break

    def status(self) -> dict:
        t = self.clock.now()
        return {'backend': self.cfg['backend'], 'team': self.cfg['team_id'],
                'robocommand_up': self.rc.transport.up(), 'connects': self.rc.transport.connects,
                'sent': self.rc.sent, 'waiting': len(self.rc.outbox), 'unsupported': self.rc.unsupported,
                'boat_age_s': round(min(t - self.ep.t_heard, 9999), 1), 'to_boat_waiting': self.ep.pending(),
                'heartbeat': self.heartbeat, 'clock_offset_ms': round(self.offset * 1e3, 1), 'ntp_ok': self.ntp_ok,
                'reports': list(self.reports)[::-1], 'taskings': list(self.taskings)[::-1]}

    def watch_ntp(self, host: str) -> None:
        while True:
            try:
                self.offset, self.ntp_ok = ntp_offset(host), True
            except OSError:
                self.ntp_ok = False
            time.sleep(30 if self.ntp_ok else 5)

    def close(self) -> None:
        self.rc.transport.close()
        self.sock.close()


PAGE = b"""<!doctype html><meta charset=utf-8><meta name=viewport content="width=device-width"><title>OCS relay</title>
<style>body{font:18px/1.5 system-ui;margin:1.5rem;max-width:60rem}b{font-size:1.6rem}.bad{background:#c00;color:#fff}
.ok{background:#063;color:#fff}.box{display:inline-block;padding:.4rem 1rem;margin:0 .6rem .6rem 0;border-radius:4px}
pre{white-space:pre-wrap;font-size:14px;margin:.3rem 0}</style>
<div id=top></div><h2>From RoboCommand</h2><div id=task></div><h2>Reports from the boat</h2><div id=rep></div>
<script>
const box=(n,v,ok)=>`<div class="box ${ok?'ok':'bad'}">${n}<br><b>${v}</b></div>`;
const esc=s=>s.replace(/[&<]/g,c=>({'&':'&amp;','<':'&lt;'}[c]));
const rows=a=>a.map(r=>`<pre>${esc(JSON.stringify(r))}</pre>`).join('')||'none yet';
async function tick(){let s;try{s=await(await fetch('status.json')).json()}catch(e){top_.innerHTML=box('Relay','stopped',0);return}
const h=s.heartbeat;top_.innerHTML=box('RoboCommand',s.robocommand_up?'connected':'down',s.robocommand_up)
+box('Boat heard',s.boat_age_s>9000?'never':s.boat_age_s+' s ago',s.boat_age_s<3)
+box('Boat mode',(h.mode||'?')+' / '+(h.task||'?'),h.mode)
+box('Battery',h.battery_v?h.battery_v.toFixed(1)+' V'+(h.battery_v<14?' LOW':''):'?',h.battery_v>=14)
+box('Safety',esc(h.safety||'?'),h.safety=='ok')
+box('Waiting / sent',s.waiting+' / '+s.sent,s.waiting<10)
+box('Clock offset',s.ntp_ok?s.clock_offset_ms+' ms':'no NTP',s.ntp_ok);
task.innerHTML=rows(s.taskings);rep.innerHTML=rows(s.reports)}
const top_=document.getElementById('top'),task=document.getElementById('task'),rep=document.getElementById('rep');
tick();setInterval(tick,1000)</script>"""


def serve_status(relay: Relay, where: str) -> ThreadingHTTPServer:
    class Page(BaseHTTPRequestHandler):
        def do_GET(self):                                     # the only method: anything else is answered with 501
            js = self.path.endswith('status.json')
            body = json.dumps(relay.status()).encode() if js else PAGE
            self.send_response(200)
            self.send_header('Content-Type', 'application/json' if js else 'text/html')
            self.end_headers()
            self.wfile.write(body)

        def log_message(self, *a):
            pass

    host, port = where.rsplit(':', 1)
    srv = ThreadingHTTPServer((host, int(port)), Page)
    threading.Thread(target=srv.serve_forever, daemon=True).start()
    return srv


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument('--config', default=CONFIG)
    relay = Relay(cfg := load_config(ap.parse_args().config))
    if cfg['relay']['status_http']:
        serve_status(relay, cfg['relay']['status_http'])
        print(f"status page: http://{cfg['relay']['status_http']}")
    if cfg['relay']['ntp_host']:
        threading.Thread(target=relay.watch_ntp, args=(cfg['relay']['ntp_host'],), daemon=True).start()
    shown = 0.0
    try:
        while True:
            relay.step()
            if time.monotonic() - shown > 1:
                shown = time.monotonic()
                s = relay.status()
                print(f"\rRoboCommand {'UP  ' if s['robocommand_up'] else 'DOWN'}  boat {s['boat_age_s']:6} s ago  "
                      f"mode {s['heartbeat'].get('mode', '?'):7} sent {s['sent']:5} waiting {s['waiting']:3} ", end='', flush=True)
            time.sleep(0.01)
    except KeyboardInterrupt:
        print()
    finally:
        relay.close()


if __name__ == '__main__':
    main()
