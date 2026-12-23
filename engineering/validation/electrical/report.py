"""Figures and report.md for the electrical track. Called by run.py."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

import elec
import gatedrive
import power
import radio

HERE = Path(__file__).resolve().parent
BLUE, ORANGE, AQUA, YELLOW, MAGENTA = '#257de0', '#f47230', '#00b894', '#f2a600', '#ee7fac'
INK, MUTED, GRID, BAD = '#191919', '#666666', '#e6e6e6', '#dc3c3d'
NAME = {'pep': 'PEP', 'roboboat': 'RoboBoat', 'both': 'both'}
plt.rcParams.update({'font.size': 9, 'axes.edgecolor': '#bbbbbb', 'axes.labelcolor': MUTED, 'xtick.color': MUTED, 'ytick.color': MUTED, 'text.color': INK, 'axes.grid': True, 'grid.color': GRID,
                     'grid.linewidth': .8, 'axes.axisbelow': True, 'axes.spines.top': False, 'axes.spines.right': False, 'legend.frameon': False, 'lines.linewidth': 2, 'svg.fonttype': 'none'})


def save(fig, name):
    (HERE / 'figs').mkdir(exist_ok=True)
    fig.savefig(HERE / f'figs/{name}.png', dpi=130, bbox_inches='tight', facecolor='white')
    plt.close(fig)


def fig_stop(out):
    cols = {'detection': MAGENTA, 'radio and logic': BLUE, 'coil': ORANGE, 'contactor': AQUA, 'controller timeout': YELLOW}
    fig, axes = plt.subplots(1, 2, figsize=(11.5, 3.9), layout='constrained', width_ratios=[1.25, 1])
    for ax, b in zip(axes, ('pep', 'roboboat')):
        rows = [r for r in out['stops'] if r[0] == b][::-1]
        for k, (_, name, parts, total) in enumerate(rows):
            x = 0
            for p, v in parts:
                ax.barh(k, max(v, 0), left=x, height=.55, color=cols[p], edgecolor='white', linewidth=1.2 if v > .03 else 0)
                x += v
            ax.text(1.03 if .85 < total < 1 else total + .03, k, f'{total:.2f} s', va='center', color=INK, fontsize=8.5)
        ax.set_yticks(range(len(rows)), [r[1] for r in rows], color=INK)
        ax.axvline(1, color=BAD, lw=1.4, ls='--')
        ax.text(1.02, len(rows) - .45, '1 s limit', color=INK, fontsize=8)
        ax.set(xlim=(0, 2.8 if b == 'pep' else 1.35), xlabel='seconds from the event to propulsion power off')
        ax.set_title(NAME[b], loc='left', fontsize=10)
        ax.grid(axis='y', visible=False)
    fig.legend([plt.Rectangle((0, 0), 1, 1, color=c) for c in cols.values()], cols, ncols=5, loc='outside lower center')
    save(fig, 'stop_times')


def fig_gate(out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), layout='constrained')
    for (n, w), c in zip(out['gate_waves'].items(), (ORANGE, BLUE)):
        t, g, _, i = w
        axes[0].plot(1e3 * t, g, color=c, label=n)
        axes[1].plot(1e3 * t, 1e3 * i, color=c, label=n)
    axes[0].axhline(gatedrive.vth('main', 'min', 60), color=MUTED, lw=1.2, ls='--')
    axes[0].text(29.8, 1.15, 'lowest threshold, 60 C: 0.83 V', ha='right', fontsize=8, color=INK)
    axes[1].axhline(1e3 * gatedrive.PICK['main'], color=BAD, lw=1.2, ls='--')
    axes[1].text(.2, 1e3 * gatedrive.PICK['main'] + 12, 'contactor pulls in', fontsize=8, color=INK)
    axes[0].set(ylabel='gate voltage, V', xlabel='ms after plugging in', xlim=(0, 30), ylim=(0, 13))
    axes[1].set(ylabel='coil current, mA', xlabel='ms after plugging in', xlim=(0, 30), ylim=(0, 560))
    axes[0].set_title('Battery plugged in, nobody arming: gate voltage', loc='left', fontsize=10)
    axes[1].set_title('Current this drives through the contactor coil', loc='left', fontsize=10)
    axes[0].legend(loc='upper right')
    save(fig, 'gate_plug_in')


def fig_fuse(out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 4), layout='constrained')
    for ax, (b, ser, rate, awg, title) in zip(axes, (('pep', 'JJN', 80, 8, 'PEP main fuse, class T 80 A, and 8 AWG wire'), ('roboboat', 'gPV', 20, 12, 'RoboBoat branch fuse, gPV 20 A, and 12 AWG wire'))):
        i = np.geomspace(1.36 * rate, 5000, 90)
        ax.loglog(i, [elec.fuse_time(ser, rate, a, worst=True) for a in i], color=BLUE, label='fuse, slowest clearing')
        ax.loglog(i, [min(elec.wire_damage_time(awg, a, power.T_DAMAGE, power.T_HOT) if a < 40 * rate else 1e9, 1e5) if a < 40 * rate else elec.wire_i2t(awg, 90, 250) / a ** 2 for a in i], color=ORANGE, label='wire reaches 250 C')
        amps = [p['amps'] for p in out[f'{b}_faults'] if p['fuse'].startswith(ser)]
        ax.axvspan(min(amps), max(amps), color='#eeeeee', zorder=0)
        ax.text((min(amps) * max(amps)) ** .5, 3e4, 'dead\nshorts', ha='center', va='top', fontsize=8, color=INK)
        ax.set(xlabel='fault current, A', ylabel='seconds', ylim=(1e-5, 6e4), xlim=(25, 5000))
        ax.set_title(title, loc='left', fontsize=10)
    axes[0].legend(loc='lower left')
    save(fig, 'fuse_and_wire')


def fig_precharge(out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.4), layout='constrained')
    for b, c in (('pep', BLUE), ('roboboat', ORANGE)):
        p = out[f'{b}_pre'][0]
        t, s = p['wave']
        axes[0].plot(t, s['v(bus)'], color=c, label=NAME[b])
        axes[0].plot([0, power.BOATS[b]['wait']], [power.BOATS[b]['need']] * 2, color=c, lw=1.2, ls=':')
        axes[0].text(power.BOATS[b]['wait'] * .5, power.BOATS[b]['need'] - 3.2, f"firmware needs {power.BOATS[b]['need']:.0f} V", fontsize=8, color=INK, ha='center')
    t, s = out['pep_pre'][0]['close']
    axes[1].plot(1e6 * t, s['i(Vm)'], color=BLUE, label='with precharge')
    t, s = out['pep_pre'][1]['close']
    axes[1].plot(1e6 * t, s['i(Vm)'], color=ORANGE, label='without')
    axes[1].axhline(200, color=BAD, lw=1.2, ls='--')
    axes[1].text(990, 214, 'contactor rating', fontsize=8, ha='right', color=INK)
    axes[0].set(xlabel='s', ylabel='switched bus, V', xlim=(0, 1.55), ylim=(0, 54))
    axes[1].set(xlabel='microseconds after the contactor closes', ylabel='A', xlim=(0, 1000), ylim=(0, None))
    axes[0].set_title('Precharge, full pack', loc='left', fontsize=10)
    axes[1].set_title('PEP inrush, 2.2 mF controller', loc='left', fontsize=10)
    axes[0].legend(loc='upper right', bbox_to_anchor=(1, .8))
    axes[1].legend()
    save(fig, 'precharge')


def fig_heat(out):
    rows = [r for r in out['heat'] if r['finish'] != 'white film or paint']
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.2), layout='constrained', sharey=True)
    order = ['black case', 'grey case', 'white, 2 years old', 'shade plate 20 mm above']
    for ax, (box, title) in zip(axes, (('case', 'Computer case'), ('battery_box', 'Battery box'))):
        for k, (load, c) in enumerate((('typical', BLUE), ('peak', ORANGE))):
            v = [next(r['air'] for r in rows if (r['box'], r['finish'], r['load']) == (box, f, load)) for f in order]
            y = np.arange(4) + (k - .5) * .36
            ax.barh(y, v, height=.32, color=c, label={'typical': 'typical run', 'peak': 'every load at its peak'}[load])
            for a, z in zip(y, v):
                ax.text(z + .6, a, f'{z:.0f}', va='center', fontsize=8.5, color=INK)
        ax.axvline(60, color=BAD, lw=1.4, ls='--')
        ax.set(xlim=(20, 75), xlabel='inside air, C (outside 30 C, full sun, 1 m/s wind)')
        ax.set_yticks(range(4), order, color=INK)
        ax.grid(axis='y', visible=False)
        ax.set_title(title, loc='left', fontsize=10)
    axes[0].invert_yaxis()
    fig.legend(*axes[0].get_legend_handles_labels(), loc='outside lower center', ncols=2)
    save(fig, 'case_temperature')


def fig_radio(out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.6), layout='constrained', sharey=True)
    for ax, (b, x) in zip(axes, radio.BOATS.items()):
        d = np.geomspace(20, 2000, 110)
        for (link, label), c in zip((('kill link 915 MHz', 'kill link, 915 MHz'), ('RC 2.4 GHz, 50 Hz', 'RC, 2.4 GHz at 50 Hz'), ('WiFi 5.8 GHz, 6 Mbit/s', 'WiFi, 5.8 GHz at 6 Mbit/s')), (BLUE, ORANGE, AQUA)):
            ax.semilogx(d, [radio.margin(link, a, x['h']) for a in d], color=c, label=label)
        ax.axhline(10, color=BAD, lw=1.2, ls='--')
        ax.text(21, 11.5, '10 dB wanted', fontsize=8, color=INK)
        ax.axvline(x['range_m'], color=MUTED, lw=1.2)
        ax.text(x['range_m'] * 1.04, 78, f"{x['range_m']} m\ncourse", fontsize=8, color=INK, va='top')
        ax.set(xlabel='distance, m', ylim=(-20, 80), xlim=(20, 2000))
        ax.set_xticks([20, 50, 100, 200, 500, 1000, 2000], [20, 50, 100, 200, 500, 1000, 2000])
        ax.set_title(f"{NAME[b]}, boat antenna {x['h']} m above the water", loc='left', fontsize=10)
    axes[0].set_ylabel('margin in the worst null, dB')
    axes[0].legend(loc='lower left', bbox_to_anchor=(0, .0))
    save(fig, 'radio_margin')


def fig_brown(out):
    t, s = out['brown']['wave']
    fig, ax = plt.subplots(figsize=(7, 3.2), layout='constrained')
    for k, c, n in (('v(bus)', ORANGE, 'battery bus'), ('v(vp)', AQUA, 'kill board supply'), ('v(hold)', BLUE, 'computer supply input')):
        ax.plot(1e3 * t, s[k], color=c, label=n)
    ax.axhline(9, color=BAD, lw=1.2, ls='--')
    ax.text(29.8, 9.15, '5 V converter needs 9 V', fontsize=8, ha='right', color=INK)
    ax.set(xlabel='ms', ylabel='V', xlim=(0, 30), ylim=(8, 14.5))
    ax.set_title('RoboBoat: dead short at one thruster controller, weak pack', loc='left', fontsize=10)
    ax.legend(loc='lower right', bbox_to_anchor=(1, .2))
    save(fig, 'brown_out')


def fault_rows(out):
    fw, st = out['fw'], {(b, n): t for b, n, _, t in out['stops']}
    t = lambda b, n: f'{st[b, n]:.2f} s'
    pk = 1e3 * out['gate']['main']['coil_a']
    wire = {r['fault']: r for r in out['fmea']['wires']['pep']}
    chan = {'both': 'both channels still stop the boat', 'throttle': 'throttle gate stops the boat', 'contactor': 'contactor stops the boat', 'NONE': 'NOT STOPPED'}
    wet = out['fmea']['water']['pep'] + out['fmea']['water']['roboboat']
    wet_on = max([w['ohm'] for w in wet if w['closes']] or [0])
    wet_dead = max([w['ohm'] for w in wet if w['stop'] == 'NONE'] or [0])
    return [
        ('Contactor welded', 'STOP and the red button both block the throttle pulses', f"{t('pep', 'STOP with a welded contactor')} / {t('roboboat', 'STOP with a welded contactor')}", 'Receiver sees voltage 10 s after a stop, shows WELDED, refuses to arm'),
        ('Precharge relay welded', 'Resistor limits the bus to 19 W (PEP) or 10 W; throttle pulses blocked', 'as above', 'Same WELDED message'),
        ('Coil or button wire broken, connector off', 'Coil dead: contactor opens', '< 0.1 s', 'Will not close'),
        ('Coil return wire chafed to ground', f"Contactor stays closed, {chan[wire['coil return wire chafed to ground (bypasses both transistors)']['stop']]}; red button still opens it", t('pep', 'STOP with a welded contactor'), 'Closes by itself at power-up; TEST A and B fail'),
        ('Red button cable shorted', 'Handheld still opens the contactor; second button contact blocks the throttle', t('pep', 'STOP on the handheld'), 'Button test: contactor does not drop'),
        ('One transistor or gate drive shorted', 'The other one in series opens', t('pep', 'STOP on the handheld'), 'TEST A or TEST B fails'),
        ('Handheld dead, battery flat, crashed', 'No valid frame for 0.85 s: opens and stays open', t('pep', 'Handheld dead or out of range'), 'Under 3.6 V it will not arm'),
        ('Radio jammed, out of range, antenna off', 'Same', t('pep', 'Handheld dead or out of range'), 'Range walk; signal level on the display'),
        ('STOP button wire open or shorted', 'Reads as STOP', t('pep', 'STOP on the handheld'), 'Cannot arm'),
        ('Receiver program stuck, pin high or low', 'Square wave stops, gate voltage decays', t('pep', 'Receiver program hangs'), 'Reset held during the test'),
        ('12 V or 5 V supply of the kill board lost', 'Coil or square wave dies', '< 0.2 s', 'Will not arm'),
        ('Supply dips during a thruster short', f"Kill board stays above {out['brown']['vp_min']:.1f} V; no false trip, no false arm", '-', 'EB3'),
        ('Battery plugged in, nobody arming', f'Gate kick drives {pk:.1f} mA, pull-in needs 327 mA: contactor stays open. The first design reached {1e3 * out["gate_old"]["main"]["coil_a"]:.0f} mA', '-', 'Plug in with the propeller off; no click'),
        ('Water on the bare kill board', f"Film under {wet_on / 1e3:.0f} kohm to both gates can close the contactor. Under {wet_dead / 1e3:.0f} kohm **STOP on the handheld no longer works**; the red button still opens the contactor", 'red button only', 'Coat the board; no click at power-up'),
        ('Navigation data missing or wrong (PEP)', 'Supervisor withdraws permission', t('pep', 'Navigation data bad'), 'Unplug GNSS on the bench'),
        ('Autopilot resets, script crashes', 'Permission pulses end', t('pep', 'Autopilot resets'), 'Same'),
        ('Autopilot program hangs with its outputs frozen (PEP)', 'Pulses go on until its 2 s watchdog bites', t('pep', 'Autopilot program hangs') + ' (over 1 s)', 'A person with the handheld stops it in 0.2 s'),
        ('Controller power negative comes off', 'Return current finds the 10 ohm signal-ground resistor and burns it open', '-', 'Motor will not run'),
        ('Main fuse or pack fuse blows', 'No power', 'at once', 'No bus voltage')]


def write(checks, verification, out, boats):
    for f in (fig_stop, fig_gate, fig_fuse, fig_precharge, fig_heat, fig_radio, fig_brown):
        f(out)
    c = {x['id']: x for x in checks}
    fail = [x for x in checks if not x['pass']]
    comp = out['compass']
    data = out['fmea']
    n = {b: len(data[b]) + len(data['wires'][b]) for b in ('pep', 'roboboat')}
    hidden = sorted({f"{r['part']} {r['fault']}" for b in ('pep', 'roboboat') for r in data[b] + data['wires'][b] if r.get('verdict') == 'one channel left' and not r.get('tests')})
    rec = [
        'Set VESC battery regeneration, brake current and timeout brake current to 0 and read the settings back before every event: with braking left on, an opening contactor lets the motor push '
        f"the PEP bus to {c['pep-regen-volts']['value']:.0f} V and overloads the surge clamp.",
        'Paint or wrap both RoboBoat cases white. Black fails the 60 C limit.',
        'Coat the kill board (silicone conformal coating, both sides, three coats) before it goes afloat and run a bare ground wire around the gate tracks. A water film can switch an uncoated board on and disable STOP on the handheld. This is the one single cause found that defeats both channels.',
        'Firmware: shorten the link timeout from 0.85 to 0.75 s. The dead-handheld stop then has 15 % in hand instead of '
        f"{100 * c['pep-stop-handheld-dead-or-out-of-range']['margin']:.0f} %.",
        'PEP: let the supervisor alternate the permission pulse (for example 1950 and 2000 us on every pass) and let the receiver demand a change within 0.4 s. A hung autopilot is then caught in about 0.6 s instead of 2.3 s.',
        'RoboBoat: buy seven 10x38 mm gPV links in DIN holders instead of the blade fuse block. A dead short reaches 1.2 to 2.1 kA and blade fuses are only rated to break 1 kA.',
        'Fit the computer with a heat path to the case wall or limit it to about 8 W. Move the WiFi router out of the case or accept running it above its 40 C rating.',
        'Twist the two PEP leads to the deck switch: compass error '
        f"{comp['pep twisted']:.1f} instead of {comp['pep apart']:.0f} degrees at cruise. RoboBoat: twist the pack leads and run the compass-motor calibration ({comp['roboboat full']:.0f} degrees at full thrust otherwise).",
        'Use the 50 Hz ELRS packet rate on PEP and 5.8 GHz WiFi only.']
    limits = [
        'Pack resistance is not published. Shorts use 0.8 to 3.6 mohm per cell; measure on arrival.',
        'Controller capacitance (1 to 4 mF PEP, 220 to 1000 uF each RoboBoat), idle power, rotor inertia and the 200 A relay release time are estimates.',
        'Data sheets give no dc total-clearing I2t for class T, blade or gPV fuses. The slow limit is twice the average melting value (assumption); the smallest margin leaves a factor '
        f"{min(c['pep-fuse-first']['value'], c['roboboat-fuse-first']['value']):.1f}.",
        'The water check assumes one film from 12 V to all gates at once; the 10 kohm target for tap water on a bare board is an assumption.',
        'The fault survey opens and shorts one part at a time with typical transistors. It does not cover drift, intermittent joints or two faults at once.',
        'The contactor arc model is a lower-bound voltage model without magnetic blowout. The 200 A relay on RoboBoat has no published dc voltage rating.',
        'Radio figures use typical antenna gains and vendor sensitivities; the boards may be clones.',
        'The 5 V supply droop uses an assumed converter bandwidth.']
    table = '\n'.join(f"| {'pass' if x['pass'] else '**FAIL**'} | {NAME[x['boat']]} | {x['claim']} | {x['value']:g} {x['unit']} | {x['criterion']} | {100 * x['margin']:.0f} % | {x['closed_by_test']} |"
                      for x in sorted(checks, key=lambda x: (x['pass'], x['boat'])))
    ver = '\n'.join(f"| {v['case']} | {v['reference']} | {v['computed']:g} | {v['expected']:g} | {v['error_pct']} % | {'ok' if v['pass'] else '**FAIL**'} |" for v in verification)
    faults = '\n'.join('| ' + ' | '.join(r) + ' |' for r in fault_rows(out))
    shorts = '\n'.join(f"| {NAME[p['boat']]} | {p['where']} | {p['fuse']} A | {p['amps']:.0f} A | {p['capacity']:.0f} A | {p['clear_ms']:.1f} ms | {p['wire_c']:.0f} C |"
                       for b in ('pep', 'roboboat') for p in out[f'{b}_faults'] if p['pack'] == 'strong')
    text = f"""# Electrical validation

{len(checks) - len(fail)} of {len(checks)} checks pass, {len(fail)} fail. {sum(v['pass'] for v in verification)} of {len(verification)} benchmark cases pass.
Design files: `shared/electrical/`, `pep/electrical/`, `roboboat/electrical/`. Rerun: `nice -n 5 python engineering/validation/electrical/run.py`.

## What fails, and what to do

{chr(10).join('- **' + NAME[x['boat']] + ': ' + x['claim'] + '.** ' + f"{x['value']:g} {x['unit']}, limit {x['criterion']}." for x in fail)}

{chr(10).join(f'{k + 1}. {r}' for k, r in enumerate(rec))}

## Stopping

![Stop times](figs/stop_times.png)

Two independent channels cut thrust: the contactor, and a gate in the throttle signal lines. {n['pep']} single faults were injected into the board netlist for PEP and {n['roboboat']} for RoboBoat
({sum(r.get('verdict') == 'stops the boat' for r in data['pep'])} of the PEP part faults stop the boat by themselves). Faults that remove one channel without any pre-launch test showing it: {', '.join(hidden) or 'none'}.

| Single fault | What happens | Thrust off after | Found before launch by |
|---|---|---|---|
{faults}

![Plug-in](figs/gate_plug_in.png)

The first board design let the contactor pull in when the battery was plugged in. The coupling capacitors that pass the square wave also passed the edge of the supply. They are now 15 nF into 470 nF with 56 kohm.

## Shorts and fuses

![Fuses](figs/fuse_and_wire.png)

| Boat | Dead short | Fuse | Current, strongest pack | Fuse can break | Cleared in | Wire after |
|---|---|---|---|---|---|---|
{shorts}

## Precharge, brown-out, heat, radio

![Precharge](figs/precharge.png)

![Brown-out](figs/brown_out.png)

![Case temperature](figs/case_temperature.png)

![Radio](figs/radio_margin.png)

## All checks

| | Boat | Claim | Value | Criterion | Margin | Closed by |
|---|---|---|---|---|---|---|
{table}

## Benchmarks

| Case | Reference | Computed | Expected | Error | |
|---|---|---|---|---|---|
{ver}

Time-step convergence, RC case: {', '.join(f'{1e3 * dt:g} ms {v:.4f} V' for dt, v in out['bench']['rc'])}. Fault survey: 50 us steps against 12.5 us change the release time by under 0.1 ms.

## Limits

{chr(10).join('- ' + x for x in limits)}

## Sources

- Fuses: [class T, Bussmann JJN 1025]({elec.FUSES['JJN']['url']}), [MRBF]({elec.FUSES['MRBF']['url']}), [blade, Littelfuse 257]({elec.FUSES['ATO']['url']}), [gPV, Littelfuse 828]({elec.FUSES['gPV']['url']}) (5, 15 and 20 A values from the [June 2025 sheet](https://www.mouser.com/catalog/specsheets/Littelfuse_6-18-2025_Fuse_828.pdf) as quoted by a search engine; the file itself could not be opened)
- Contactor model: [Albright SW80P data sheet](https://cdn.shopify.com/s/files/1/0612/8493/files/SW80P-Data-Sheet.pdf). Contactor: [Rincon RXC20](https://www.digikey.com/en/products/detail/rincon-power/RXC20P1AX/25675477)
- Computer cooling: [Raspberry Pi](https://www.raspberrypi.com/news/heating-and-cooling-raspberry-pi-5/). Router: [GL-SFT1200, 0 to 40 C](https://docs.gl-inet.com/router/jp/3/specification/gl-sft1200/)
- Radio: [ELRS sensitivity](https://www.expresslrs.org/info/signal-health/), [EAP225-Outdoor](https://www.omadanetworks.com/us/business-networking/omada-wifi-outdoor/eap225-outdoor/), [47 CFR 15.247](https://www.ecfr.gov/current/title-47/section-15.247)
- Wire: NEC table 310.17; IEC 60364-5-54 annex A
"""
    (HERE / 'report.md').write_text(text)
    return rec, limits
