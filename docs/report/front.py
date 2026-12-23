"""Cover, and the numbers that fill report.md. Shares its tables with the overview page (docs/site/build.py)."""
import csv, statistics, html, importlib.util, json, re
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]
sp = importlib.util.spec_from_file_location("site_build", ROOT / "docs/site/build.py"); site = importlib.util.module_from_spec(sp); sp.loader.exec_module(site)
DATE = "23 December 2026"


def cover():
    return (f'<section class="cover"><img src="{(ROOT / "docs/site/hero.jpg").as_uri()}" alt=""><div><h1>Allegheny and Monongahela</h1><p>Design report for two electric boats that steer themselves: '
            f'RoboBoat 2027 and Promoting Electric Propulsion 2027.</p><p>{DATE}. A design study for a demo: everything here is calculated or simulated, nothing has been built.</p></div></section>')


def md(rows): return "\n".join(["| " + " | ".join(rows[0]) + " |", "|" + "---|" * len(rows[0])] + ["| " + " | ".join(r) + " |" for r in rows[1:]])


def fill(t):
    load = site.load; x = json.loads((ROOT / "docs/site/text.json").read_text()); p, r = load("pep/cad/out/summary.json"), load("roboboat/cad/out/summary.json")
    rows = list(csv.DictReader((ROOT / V / "matrix.csv").open())); tr = [["Study", "Checks passed", "What it covers"]]; ok = n = 0
    for k, (name, what) in TRACKS.items():
        q = [i for i in rows if i["track"] == k]
        if not q: continue
        g = sum(i["result"] == "pass" for i in q); ok, n = ok + g, n + len(q); tr.append([name, f"{g} of {len(q)}", what])
    bt, b = site.budget(); items = re.findall(r"<th scope=row>(.*?)</th>.*?class=n>(.*?)</td>", bt)
    mc = load("software/pep/results/montecarlo.json"); med = lambda k: statistics.median(x["time_s"] for x in mc if x["profile"] == k)
    race = load("software/pep/results/race.json")["runs"]; m = lambda s: f"{int(s // 60)}:{s % 60:02.0f}"
    lim = load("software/pep/results/limit.json"); hard = lambda k: (lambda q: f"{m(statistics.median(q))}, slowest {m(max(q))}")([race[k]["time_s"]] + [x["time_s"] for x in lim if x["profile"] == k])
    boats = re.sub(r"<a [^>]*>(.*?)</a>", r"\1", site.boats()); brow = [[html.unescape(re.sub("<.*?>", "", c)) for c in re.findall(r"<t[hd][^>]*>(.*?)</t[hd]>", q)] for q in re.findall(r"<tr>(.*?)</tr>", boats)]
    v = dict(DECIDE="\n\n".join(f"**{i}. {d['h'].rstrip('?')}.** {d['p']}" for i, d in enumerate(x["decide"], 1)), BOATS=md([q for q in brow if q[0] != "In 3D"]), TRACKS=md(tr), OK=ok, ALL=n, FAIL=n - ok, MISSION=md(x["mission"]), MISSIONNOTE=x["mission_note"],
             COMPARE=md(x["compare"]), FOUND="\n".join("- " + f for f in x["found"]), BUDGET=md([["Item", "Cost"]] + [[html.unescape(a), c] for a, c in items] + [["**Total**", f"**${b['total'] + b['fee_total']:,.0f}**"]]),
             LEFT=f"{b['left_after_fees']:,.0f}", SHOP=f"{b['makerspace']:,.0f}", PMASS=f"{p['all_up_kg']:.1f}", PLCG=f"{p['lcg_m'] * 1000:.0f}", RMASS=f"{r['mass_kg']:.1f}", SAFE=hard("safe"), FAST=hard("fast"), MSAFE=m(med("safe")), MFAST=m(med("fast")), DATE=DATE)
    for k, s in v.items(): t = t.replace("{{" + k + "}}", str(s))
    assert "{{" not in t, t[t.index("{{"):][:60]
    if "PENDING" in t: print("report.md still has PENDING:", re.findall(r"PENDING[^\n]{0,60}", t))
    return t


V = "engineering/validation"
TRACKS = {"cfd": ("Water flow", "drag, running angle, roll and slide of both hulls, grid and time-step checks"), "propulsion": ("Propeller, shaft, motor, battery", "thrust, vibration, heat, energy, random builds"), "structure": ("Strength", "slamming, towing, lifting, collision, fatigue, 9 g shocks"),
          "seakeeping": ("Waves, roll and turning", "bouncing, side waves, turns, lost roll damping"), "flooding": ("Flooding and stability", "righting curves, swamped boat, wind"),
          "electrical": ("Electrical", "stop times, short circuits, voltage peaks, radio range"), "tolerance": ("Building errors", "1,200 random builds with errors in weight, balance and shape"),
          "cfd": ("Water flow", "drag, running angle, roll stiffness")}
