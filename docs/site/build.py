"""Overview page. Numbers come from the result files, so run this after every study.

python docs/site/build.py      writes docs/site/index.html next to the two pictures hero.jpg and hero-small.jpg
"""
import csv
import html
import json
import statistics
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
REPO = "https://github.com/Gitter499/boats/blob/claude/sleepy-lamport-3wn9xd/"
MODELS = {"Monongahela": "https://claude.ai/artifact/4oPkyjgREiMrZuemSX2e5q", "Allegheny": "https://claude.ai/artifact/A2ZwM8rZVTRnZLHKGgufCm"}


def load(p):
    return json.loads((ROOT / p).read_text())


def e(s):
    return html.escape(str(s))


def row(*cells, head=False):
    t = "th" if head else "td"
    return "<tr>" + "".join(f"<{'th scope=row' if i == 0 and not head else t}>{c}</{'th' if i == 0 or head else 'td'}>" for i, c in enumerate(cells)) + "</tr>"


def boats():
    p, r = load("pep/cad/out/summary.json"), load("roboboat/cad/out/summary.json")
    race = load("software/pep/results/race.json")["runs"]
    mc = load("engineering/validation/propulsion/out/montecarlo.json")
    fin = {c["id"]: c["value"] for c in mc["checks"]}["mc-finish"]
    lim = load("software/pep/results/limit.json")
    s, f = ({"time_s": statistics.median([race[k]["time_s"]] + [x["time_s"] for x in lim if x["profile"] == k])} for k in ("safe", "fast"))
    runs = load("software/pep/results/montecarlo.json")
    med = {k: statistics.median(x["time_s"] for x in runs if x["profile"] == k) for k in ("safe", "fast")}
    m = lambda t: f"{int(t // 60)} min {t % 60:02.0f} s"
    size = r["size_m"]
    dims = lambda d: " x ".join(f"{v:.2f}" for v in list(d.values())[:3]) + " m"
    bb = {k: (v[1] - v[0]) / 1000 if isinstance(v, list) else v / 1000 for k, v in p["bbox_mm"].items()}
    return "".join([
        row("", "Allegheny", "Monongahela", head=True),
        row("Event", "RoboBoat 2027, 18 to 23 February, Sarasota", "Promoting Electric Propulsion, 13 to 16 April, Portsmouth VA"),
        row("Job", "Finds buoys, docks, delivers water and answers calls on its own", "Two miles with a 30 lb payload and nobody steering"),
        row("Type", "Foam-core catamaran, four thrusters in an X", "Plywood planing hull, one propeller"),
        row("Size", dims(size), dims(bb)),
        row("Weight", f"{r['mass_kg']:.1f} kg", f"{p['all_up_kg']:.1f} kg with payload"),
        row("Speed", "1.5 m/s cruise, moves in any direction", "9.5 m/s in the first races, 10 m/s design speed"),
        row("Race in simulation", "no race, five tasks", f"{m(med['fast'])} at the fast setting, {m(med['safe'])} at the safe one; {m(f['time_s'])} and {m(s['time_s'])} in 8 m/s of wind with waves and current"),
        row("Builds that finish", "see the mission table below", f"{fin:.0%} at 10 m/s, {mc['slower']['9.5']:.0%} at 9.5 m/s, {mc['slower']['9.0']:.0%} at 9 m/s (500 random builds)"),
        row("Stays afloat", f"{r['reserve_buoyancy_ratio']:.1f} times its weight in reserve", f"flooded with payload, {p['flooded_reserve_kg']:.0f} kg to spare"),
        row("In 3D", *[f'<a href="{MODELS[n]}">turn it, take it apart</a>' for n in ("Allegheny", "Monongahela")]),
    ])


TRACKS = {"cfd": "Water flow", "propulsion": "Propeller, shaft, motor", "structure": "Strength", "seakeeping": "Waves, roll and turning",
          "flooding": "Flooding", "electrical": "Electrical", "tolerance": "Building errors"}


def checks():
    rows = list(csv.DictReader((ROOT / "engineering/validation/matrix.csv").open()))
    out, n_pass, n_all = "", 0, 0
    for k, name in TRACKS.items():
        t = [r for r in rows if r["track"] == k]
        if not t:
            continue
        ok = sum(r["result"] == "pass" for r in t)
        n_pass, n_all = n_pass + ok, n_all + len(t)
        out += f'<tr><th scope=row>{name}</th><td class=bar><span style="width:{100 * ok / len(t):.1f}%"></span></td><td class=n>{ok} of {len(t)}</td><td><a href="{REPO}engineering/validation/{k}/report.md">report</a></td></tr>'
    return out, n_pass, n_all


def budget():
    b = load("bom/out/summary.json")
    names = {"roboboat": "Allegheny", "pep": "Monongahela", "shared": "Shared gear", "spares": "Spares", "safety": "Safety and shop", "test": "Test course"}
    items = [(names.get(k, k), v) for k, v in b["sections"].items()]
    items += [("Shipping, tax, contingency", b["shipping"] + b["tax"] + b["contingency"]), ("RoboBoat entry fee", b["fee_total"])]
    top = max(v for _, v in items)
    t = "".join(f'<tr><th scope=row>{e(n)}</th><td class=bar><span style="width:{100 * v / top:.1f}%"></span></td><td class=n>${v:,.0f}</td></tr>' for n, v in items)
    return t, b


def main():
    text = json.loads((ROOT / "docs/site/text.json").read_text())
    ck, ok, n = checks()
    bt, b = budget()
    li = "".join(f"<li><h3>{x['h']}</h3><p>{x['p']}</p></li>" for x in text["decide"])
    finds = "".join(f"<li>{x}</li>" for x in text["found"])
    links = "".join(row(x[0], f'<a href="{REPO}{x[1]}">{x[1]}</a>') for x in text["files"])
    models = "".join(f'<figure><div class=model id="m{i}" title="{k} in 3D"><a href="{u}">Open {k} in 3D</a></div><figcaption>{k}</figcaption></figure>' for i, (k, u) in enumerate(MODELS.items()))
    mission = "".join(row(*r, head=i == 0) for i, r in enumerate(text["mission"]))
    page = (ROOT / "docs/site/template.html").read_text()
    for k, v in {"LEDE": text["lede"], "DECIDE": li, "BOATS": boats(), "MODELS": models, "CHECKS": ck, "OK": ok, "ALL": n, "FAIL": n - ok, "FOUND": finds,
                 "MISSION": mission, "COMPARE": "".join(row(*r, head=i == 0) for i, r in enumerate(text["compare"])), "COMPARENOTE": text["compare_note"], "MISSIONNOTE": text["mission_note"], "BUDGET": bt, "TOTAL": f"{b['total'] + b['fee_total']:,.0f}", "LEFT": f"{b['left_after_fees']:,.0f}",
                 "SHOP": f"{b['makerspace']:,.0f}", "FILES": links, "REPO": REPO, "URLS": json.dumps(list(MODELS.values()))}.items():
        page = page.replace("{{" + k + "}}", str(v))
    assert "{{" not in page, page[page.index("{{"):][:40]
    (ROOT / "docs/site/index.html").write_text(page)
    print("docs/site/index.html", len(page), "bytes;", ok, "of", n, "checks;", b["total"])


if __name__ == "__main__":
    main()
