"""Figures and report.md for the electrical track. Called by run.py."""
from pathlib import Path

import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np

import elec
import gatedrive
import isolator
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
        ax.set(xlim=(0, 1.35), xlabel='seconds from the event to propulsion power off')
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


def fig_two_sides():
    """Which parts sit on which supply, what is between them, where the judge puts the meter."""
    fig, ax = plt.subplots(figsize=(11, 4.9), layout='constrained')
    ax.set(xlim=(0, 110), ylim=(0, 49))
    ax.axis('off')

    def box(x, y, w, h, t, fc, ec, fs=9):
        ax.add_patch(plt.Rectangle((x, y), w, h, fc=fc, ec=ec, lw=1.4))
        ax.text(x + w / 2, y + h / 2, t, ha='center', va='center', fontsize=fs, color=INK)
    ax.add_patch(plt.Rectangle((0, 7), 40, 41, fc='#fdf0ea', ec='none'))
    ax.add_patch(plt.Rectangle((70, 7), 40, 41, fc='#eaf2fc', ec='none'))
    ax.text(1.5, 45.3, '50 V side: propulsion', fontsize=11, weight='bold')
    ax.text(108.5, 45.3, '12 V side: control', fontsize=11, weight='bold', ha='right')
    for k, t in enumerate(('main packs, 2 x 6S', 'main fuse, disconnect on deck', 'motor controller and motor', 'battery monitor INA228')):
        box(2, 35.5 - 8.5 * k, 24, 6.5, t, 'white', ORANGE)
    for k, t in enumerate(('12 V battery, LiFePO4 6 Ah', 'kill board, red button, radio', 'autopilot, GNSS, receiver', 'rudder servo, bilge pump')):
        box(84, 35.5 - 8.5 * k, 24, 6.5, t, 'white', BLUE)
    gap = (('contactor', 'coil | contacts', 'above 100 Mohm'), ('precharge relay', 'coil | contacts', 'above 100 Mohm'), ('isolator board', 'light | transistor', 'above 50 000 Mohm'), ('I2C isolator', 'capacitive', 'above 100 000 Mohm'))
    for k, (n, how, r) in enumerate(gap):
        y = 35.5 - 8.5 * k
        box(43, y, 24, 6.5, f'{n}\n{how}, {r}', '#fdeccc', YELLOW, 8)
        ax.plot([26, 43], [y + 3.25] * 2, color=ORANGE, lw=1.6)
        ax.plot([67, 84], [y + 3.25] * 2, color=BLUE, lw=1.6)
    ax.plot([14, 14, 46], [10, 3, 3], color=INK, lw=1.4)
    ax.plot([96, 96, 64], [10, 3, 3], color=INK, lw=1.4)
    box(46, .6, 18, 4.8, 'meter: over 1 Mohm', 'white', INK)
    ax.text(15, 4, 'main minus', fontsize=8, color=MUTED)
    ax.text(95, 4, '12 V minus', fontsize=8, color=MUTED, ha='right')
    save(fig, 'two_supplies')


def fig_12v(out):
    fig, axes = plt.subplots(1, 2, figsize=(11, 3.5), layout='constrained')
    t, s = out['stall']['wave']
    k = t > .004
    for n, c, l in (('v(vf)', BLUE, 'autopilot input'), ('v(vk)', ORANGE, 'kill board supply')):
        axes[0].plot(1e3 * t[k], s[n][k], color=c, label=l)
    axes[0].axhline(8, color=BAD, lw=1.2, ls='--')
    axes[0].text(198, 8.1, 'kill board needs 8 V', fontsize=8, ha='right', color=INK)
    for x, l in ((20, 'servo reverses, then stalls'), (50, 'pump starts')):
        axes[0].axvline(x, color='#bbbbbb', lw=1)
        axes[0].text(x + 1.5, 12.35 if x == 20 else 12.0, l, fontsize=8, color=INK)
    axes[0].set(xlim=(0, 200), ylim=(7.5, 12.7), xlabel='ms', ylabel='V')
    axes[0].legend(loc='lower right', bbox_to_anchor=(1, .14))
    axes[0].set_title('12 V battery nearly empty: stalled servo and pump start', loc='left', fontsize=10)
    b = np.linspace(0, 50.4, 253)
    d = elec.load('pep')
    for vp, c, l in ((14.2, BLUE, '12 V battery full'), (10.5, ORANGE, '12 V battery nearly empty')):
        axes[1].plot(b, isolator.levels(isolator.part(d, 'RS1'), b, vp)[0], color=c, label=l)
    for y, l, x, ha in ((34, 'over 34 V: precharge done', .5, 'left'), (12, 'over 12 V after a stop: contactor welded', 50, 'right')):
        axes[1].axhline(y, color=MUTED, lw=1.2, ls='--')
        axes[1].text(x, y + .7, l, fontsize=8, color=INK, ha=ha)
    axes[1].set(xlim=(0, 50.4), ylim=(0, 55), xlabel='real voltage behind the contactor, V', ylabel='what the receiver reads, V')
    axes[1].legend(loc='upper left', bbox_to_anchor=(0, .98))
    axes[1].set_title('Bus voltage crosses the gap as two light signals', loc='left', fontsize=10)
    save(fig, 'twelve_volt_side')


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
        ('Handheld dead, battery flat, crashed', 'No valid frame for 0.75 s: opens and stays open', t('pep', 'Handheld dead or out of range'), 'Under 3.6 V it will not arm'),
        ('Radio jammed, out of range, antenna off', 'Same', t('pep', 'Handheld dead or out of range'), 'Range walk; signal level on the display'),
        ('STOP button wire open or shorted', 'Reads as STOP', t('pep', 'STOP on the handheld'), 'Cannot arm'),
        ('Receiver program stuck, pin high or low', 'Square wave stops, gate voltage decays', t('pep', 'Receiver program hangs'), 'Reset held during the test'),
        ('12 V or 5 V supply of the kill board lost', 'Coil or square wave dies', '< 0.2 s', 'Will not arm'),
        ('Supply dips during a thruster short', f"Kill board stays above {out['brown']['vp_min']:.1f} V; no false trip, no false arm", '-', 'EB3'),
        ('Battery plugged in, nobody arming', f'Gate kick drives {pk:.1f} mA, pull-in needs 327 mA: contactor stays open. The first design reached {1e3 * out["gate_old"]["main"]["coil_a"]:.0f} mA', '-', 'Plug in with the propeller off; no click'),
        ('Water on the bare kill board', f"Film under {wet_on / 1e3:.0f} kohm to both gates can close the contactor. Under {wet_dead / 1e3:.0f} kohm **STOP on the handheld no longer works**; the red button still opens the contactor", 'red button only', 'Coat the board; no click at power-up'),
        ('Navigation data missing or wrong (PEP)', 'Supervisor withdraws permission: contactor opens and stays open, also when the data come back, until a person holds reset', t('pep', 'Navigation data bad'), 'Unplug GNSS on the bench'),
        ('Autopilot resets, script crashes', 'Permission pulses end: opens and stays open until a person holds reset', t('pep', 'Autopilot resets'), 'Same'),
        ('Autopilot program hangs with its outputs frozen (PEP)', 'The pulse stops moving; the receiver demands a change every 0.4 s', t('pep', 'Autopilot program hangs'), 'Halt the autopilot in the debugger'),
        ('Controller power negative comes off', 'RoboBoat: return current finds the 10 ohm signal-ground resistor and burns it open. PEP: no other path exists, the motor stops', '-', 'Motor will not run'),
        ('PEP main disconnect opened, main packs or their fuse lost', 'No light in the optocoupler, permission pulses stop: contactor opens and stays open, also when the packs are back, until a person holds reset', t('pep', 'Main disconnect opened'), 'Step 7 of the launch check'),
        ('PEP 12 V battery, its fuse or its switch lost', 'Coil, receiver and throttle pulses all die together', '< 0.2 s', 'Nothing lights up'),
        ('PEP rudder servo supply lost', 'Servo goes limp, no steering, no roll damping. Permission pulses stop: contactor opens and stays open until a person holds reset', t('pep', 'Rudder servo supply fails'), 'Step 7 of the launch check'),
        ('PEP servo dead or its wire broken behind the supply', 'Not seen by the board. The supervisor shuts the throttle when roll passes 30 degrees more than the turn needs, opens the contactor past 45 degrees or when the boat leaves its lane', 'about 0.2 s after the roll limit', 'Rudder sweep and tilt test before launch'),
        ('PEP insulation between the two supplies broken in one place', 'No current flows, nothing changes; a second break would short 50 V to 12 V', '-', "Meter check between the two negatives, before every event"),
        ('Main fuse or pack fuse blows', 'No power', 'at once', 'No bus voltage')]


def write(checks, verification, out, boats):
    def capz(k):
        r = out['duty'][f'roll limit {k}']
        n = sum(x['capsize'] for x in r)
        return f"{n or 'none'} of {len(r)} runs capsized, highest roll {max(x['peak'] for x in r if not x['capsize']):.0f} degrees" + (' in the others' if n else '')
    for f in (fig_stop, fig_gate, fig_fuse, fig_precharge, fig_heat, fig_radio, fig_brown, fig_12v):
        f(out)
    fig_two_sides()
    c = {x['id']: x for x in checks}
    fail = [x for x in checks if not x['pass'] and x.get('applies_to') != 'option']
    option = [x for x in checks if x.get('applies_to') == 'option']
    built = [x for x in checks if x.get('applies_to') != 'option']
    comp = out['compass']
    data = out['fmea']
    n = {b: len(data[b]) + len(data['wires'][b]) for b in ('pep', 'roboboat')}
    hidden = sorted({f"{r['part']} {r['fault']}" for b in ('pep', 'roboboat') for r in data[b] + data['wires'][b] if r.get('verdict') == 'one channel left' and not r.get('tests')})
    rec = [
        'Set VESC battery regeneration, brake current and timeout brake current to 0 and read the settings back before every event: with braking left on, an opening contactor lets the motor push '
        f"the PEP bus to {c['pep-regen-volts']['value']:.0f} V and overloads the surge clamp.",
        'PEP: before every event measure between the two negatives and the two positives (procedure below), and put that page in the white paper.',
        'PEP: never connect the laptop to the motor controller and to the autopilot at the same time. The two USB cables join the two supplies.',
        'PEP: set the servo supply to 8.4 V and measure it before the servo is connected; at the 6.0 V setting the boat will not arm.',
        'PEP: keep the roll guard of the supervisor switched on (`PKS_ROLL` 30, `PKS_ROLL_KILL` 45). It is the only fast protection against a dead rudder servo or a broken servo wire: above 7 m/s it shuts the throttle past 30 degrees more than the turn needs, and past 45 it opens the contactor. '
        f"With a cut at 30 degrees {capz(30)}.",
        'Paint or wrap both RoboBoat cases white. Black fails the 60 C limit.',
        'Coat the kill board (silicone conformal coating, both sides, three coats) before it goes afloat and run a bare ground wire around the gate tracks. A water film can switch an uncoated board on and disable STOP on the handheld. This is the one single cause found that defeats both channels.',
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
        'The 5 V supply droop uses an assumed converter bandwidth.',
        f"PEP insulation: the coil-to-contact value of the contactor (100 Mohm) is from its smaller sister, the RXC15; the RXC20 sheet was not found. So is the 16 V coil limit.",
        'PEP 12 V battery resistance (40 to 100 mohm) is assumed; the maker gives none. Its protection switches off after 2 s above 24 A and needs the charger to wake up.',
        'Rudder load for the servo power scales the stalled load of the structure track with angle and speed. The servo motor inertia is left out, so 5 W is budgeted against 1 W calculated.',
        'The servo-loss runs reduce the speed set point to 6 m/s half a second after the loss. An open contactor slows the boat faster.']
    table = '\n'.join(f"| {'pass' if x['pass'] else '**FAIL**'} | {NAME[x['boat']]} | {x['claim']} | {x['value']:g} {x['unit']} | {x['criterion']} | {100 * x['margin']:.0f} % | {x['closed_by_test']} |"
                      for x in sorted(built, key=lambda x: (x['pass'], x['boat'])))
    opt = '\n'.join(f"| {'pass' if x['pass'] else 'fails'} | {NAME[x['boat']]} | {x['claim']} | {x['value']:g} {x['unit']} | {x['criterion']} |" for x in option)
    ver = '\n'.join(f"| {v['case']} | {v['reference']} | {v['computed']:g} | {v['expected']:g} | {v['error_pct']} % | {'ok' if v['pass'] else '**FAIL**'} |" for v in verification)
    faults = '\n'.join('| ' + ' | '.join(r) + ' |' for r in fault_rows(out))
    shorts = '\n'.join(f"| {NAME[p['boat']]} | {p['where']} | {p['fuse']} A | {p['amps']:.0f} A | {p['capacity']:.0f} A | {p['clear_ms']:.1f} ms | {p['wire_c']:.0f} C |"
                       for b in ('pep', 'roboboat') for p in out[f'{b}_faults'] if p['pack'] == 'strong')
    text = f"""# Electrical validation

{len(built) - len(fail)} of {len(built)} checks of the design as built pass, {len(fail)} fail. {len(option)} more checks cover variants that are not built. {sum(v['pass'] for v in verification)} of {len(verification)} benchmark cases pass.
Design files: `shared/electrical/`, `pep/electrical/`, `roboboat/electrical/`. Rerun: `nice -n 5 python engineering/validation/electrical/run.py`.

## What fails, and what to do

{chr(10).join('- **' + NAME[x['boat']] + ': ' + x['claim'] + '.** ' + f"{x['value']:g} {x['unit']}, limit {x['criterion']}. " + x.get('disposition', 'No decision yet.') for x in fail)}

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

## PEP: two supplies that share no conductor

![Two supplies](figs/two_supplies.png)

The 12 V side has its own battery. Four parts touch both sides, each across insulation. `shared/electrical/elec.py` searches the wiring list for a path from the main packs to the 12 V battery and stops the build if it finds one; three planted mistakes were found.
Lowest insulation from the data sheets, all four in parallel: {out['leak'] / 1e6:.0f} Mohm.

**How a judge checks it with a multimeter**

1. Unplug the main packs and the 12 V battery. Main disconnect ON, 12 V switch ON, so that every wire is in the circuit.
2. Meter on ohms, highest range. One lead on the black boat-side contact of the main battery plug, the other on the black boat-side contact of the 12 V battery plug. Expected: overload, or more than 1 megohm. Under 1 megohm is a fail.
3. The same between the two red contacts, and between each red and the other black.
4. Optional, everything plugged in, disarmed: volts between main plus and 12 V minus with a 10 kohm resistor across the meter leads. Expected: 0 V. Joined supplies would show about 50 V.
5. Main battery voltage at the main fuse: 50.4 V or less with full packs.

Steady voltage nowhere passes {c['pep-limit-steady']['value']:g} V. While the contactor breaks {boats['pep']['system']['currents']['main'][1]:.0f} A the arc lifts its battery terminal to {out['spike'][0]:.0f} V for {1e6 * out['spike'][1]:.0f} microseconds. A capacitor there would cure it and would add a spark at every plug-in, so it was left out.

**Why a battery and not a converter.** An isolated 72 V converter (Mean Well SD-100C-12: 8.5 A, 199 x 98 x 38 mm) does not fit the case, cannot feed the stalled servo and the pump together, and dies with the main disconnect. The battery keeps the autopilot, the radio stop and the pump alive with the main disconnect off.

![12 V side](figs/twelve_volt_side.png)

| 12 V side | |
|---|---|
| Average load | {out['aux']['aux_w']:.1f} W; two hours and ten minutes of pumping take {out['aux']['aux_need_wh']:.0f} of {out['aux']['aux_have_wh']:.0f} Wh; it would last {out['aux']['aux_hours']:.1f} h |
| Rudder servo | supply 8.4 V, 10 A. Average {out['servo_w'][0]:.1f} to {out['servo_w'][1]:.1f} W while damping roll (5 W budgeted), {out['servo_w'][2]:.1f} A highest in the record; stalled 7 A, 59 W, {out['servo_v']:.1f} V left at the servo |
| Everything at once, battery nearly empty | {out['stall']['steady']:.1f} A steady, {out['stall']['peak']:.0f} A for milliseconds; autopilot sees {out['stall']['fc_min']:.1f} V, kill board {out['stall']['kill_min']:.1f} V. A stalled servo does not reset the autopilot |
| Dead short at the servo supply | {out['servo_short'][0]['peak']:.0f} to {out['servo_short'][1]['peak']:.0f} A, the 7.5 A fuse opens; the 12 V bus falls to {min(x['fc_min'] for x in out['servo_short']):.1f} V meanwhile. Autopilot and receiver restart, the contactor opens and stays open |

**If the servo supply fails**, the servo goes limp: no steering and no roll damping. The rudder pivot lies ahead of its centre of pressure, so the blade trails. The contactor opens after {c['pep-servo-loss']['value']:.2f} s without help from the autopilot. This matters: with thrust left on at 10 m/s in beam chop {sum(x['capsize'] for x in out['duty']['lost, react None'])} of {len(out['duty']['lost, react None'])} simulated runs capsized, the first passing 30 degrees after {min(x['t30'] for x in out['duty']['lost, react None']):.1f} s; with speed cut after 0.5 s none did and roll stayed under {max(x['peak'] for x in out['duty']['lost, react 0.5']):.0f} degrees.

The board cannot see a dead servo or a wire broken behind the supply. The supervisor's off-course check is too slow for that, so it also guards the roll angle: above 7 m/s the throttle shuts past 30 degrees more than the turn needs, held 0.15 s; past 45 degrees the contactor opens. Runs with a dead servo: with a cut at 20 degrees {capz(20)}, at 25 degrees {capz(25)}, at 30 degrees {capz(30)} (cut 0.3 s after the limit, six runs each; roll with a working servo stayed under {max(v['roll'] for v in out['duty'].values() if isinstance(v, dict)):.0f} degrees in the same waves). A lower limit keeps the boat flatter after this fault, but at 25 the guard also cut the throttle in 5 of 11 healthy races in hard weather, at 30 in 1 of 11 (`software/pep/results/README.md`). So 30 is used, and up to 18 degrees more roll after a dead servo is its price. These runs leave out the contactor, which opens at 45.

Isolator board, {len(out['iso_faults'])} single faults: {sum(bool(r['stops']) for r in out['iso_faults'])} stop the boat or keep it from arming, {sum(not r['stops'] and not r['lost'] for r in out['iso_faults'])} change nothing. {sum(not r['stops'] and bool(r['lost']) for r in out['iso_faults'])} take away one protection without a sign while running: {'; '.join(f"{r['part']} {r['fault']}: {', '.join(r['lost'])}" for r in out['iso_faults'] if not r['stops'] and r['lost'])}. Step 7 of the launch check finds the last two; the first needs a second fault to matter.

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

Not built, checked to show why:

| | Boat | Claim | Value | Criterion |
|---|---|---|---|---|
{opt}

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
- PEP 12 V side: [battery manual, Bioenno BLF-1206A](https://cdn.shopify.com/s/files/1/0219/0154/files/BLF-1206A_User_Manual_rev_04_23_2019.pdf), [servo supply, Hobbywing UBEC 10A](https://www.hobbywingdirect.com/collections/vendors/products/ubec-10a), [servo, DFRobot SER0062](https://www.dfrobot.com/product-2572.html)
- PEP insulation: [optocoupler EL817](https://www.lcsc.com/product-detail/C181889.html), [ISO1540](https://www.ti.com/product/ISO1540), [INA228](https://www.ti.com/product/INA228); rule text: [PEP questions and answers](https://www.navalengineers.org/Education/Promoting-Electric-Propulsion-PEP)
- Wire: NEC table 310.17; IEC 60364-5-54 annex A
"""
    (HERE / 'report.md').write_text(text)
    return rec, limits
