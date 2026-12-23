#!/usr/bin/env python3
"""Everything in one PDF: docs/report/two-boats-report.pdf

    python docs/report/build.py [--front]        --front: only cover, contents and the report itself, for a quick look

Part 1 is written for this file (report.md, filled with numbers from the result files). All other parts are the project's own documents and
drawing sheets as they are on disk, so run this last. Needs pandoc, node with playwright, pypdf, pikepdf, pillow, reportlab.
"""
import argparse, html, io, json, re, subprocess, sys, tempfile
from pathlib import Path
ROOT = Path(__file__).resolve().parents[2]; HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))
REPO = "https://github.com/Gitter499/boats/blob/claude/sleepy-lamport-3wn9xd/"
V = "engineering/validation/"
PARTS = [
    ("Requirements and choices", ["docs/01-requirements.md", "docs/02-strategy.md", "docs/03-design-log.md"]),
    ("Race boat Monongahela", ["pep/docs/build-manual.md", "pep/docs/design-issues.md", "docs/reviews/pep-power-up-review.md"]),
    ("Catamaran Allegheny", ["roboboat/docs/build-manual.md", "roboboat/docs/design-issues.md", "roboboat/drawings/printed/README.md"]),
    ("Electronics and software", ["shared/electrical/README.md", "firmware/README.md", "software/README.md", "software/ARCHITECTURE.md", "software/sim/results/montecarlo.md",
                                  "software/pep/results/README.md", "software/helm/perception/results/detector.md"]),
    ("Tests, running the boats, safety", ["docs/05-test-plan.md", "docs/07-operations.md", "docs/06-risk-register.md", "pep/competition/safety-checklist.md"]),
    ("Schedule and parts", ["docs/04-schedule.md", "bom/out/summary.md"]),
    ("Validation reports", ["docs/08-validation.md"] + [V + f"{t}/report.md" for t in ("propulsion", "structure", "seakeeping", "flooding", "electrical", "tolerance", "cfd")]
     + [V + "seakeeping/FADE.md"] + [V + f"cfd/{n}.md" for n in ("STRAKES", "TABS", "CRUISE_NOTES", "HUMP", "MID", "ROLL", "ROLL_GRID", "ROLL_CHECK", "GRID_CHECK", "TIMESTEP_CHECK", "WIGLEY", "ROBOBOAT_NOTES")]),
    ("Competition drafts", ["pep/competition/white-paper.md", "pep/competition/video.md", "roboboat/competition/tdr.md", "roboboat/competition/engineering-in-action.md",
                            "roboboat/competition/videos.md", "roboboat/competition/website.md", "roboboat/competition/event-items.md"]),
]
SHEETS = [("Monongahela drawings", sorted((ROOT / "pep/drawings").glob("*.pdf"))),
          ("Monongahela wiring", [ROOT / "pep/electrical/out" / f"{n}.pdf" for n in ("schematic", "isolator_schematic", "packaging")]),
          ("Allegheny drawings", [p for p in sorted((ROOT / "roboboat/drawings/out").glob("*.pdf")) if "full_size" not in p.name]),
          ("Allegheny wiring", [ROOT / "roboboat/electrical/out" / f"{n}.pdf" for n in ("schematic", "packaging")]),
          ("Kill board, both boats", [ROOT / "shared/electrical/out" / f"{n}.pdf" for n in ("kill_board_schematic", "kill_board_layout")])]
CSS = """
@page{size:letter;margin:19mm 17mm 20mm}@page cover{margin:0}@page wide{size:letter landscape;margin:17mm 15mm 18mm}
*{box-sizing:border-box}
body{font:9.6pt/1.5 Inter,"Segoe UI",sans-serif;color:#14283a;margin:0;-webkit-print-color-adjust:exact}
h1,h2,h3,h4,h5{line-height:1.2;break-after:avoid;letter-spacing:-.01em;margin:1.5em 0 .45em}
h1{font-size:25pt;margin:0 0 6mm}h2{font-size:17pt}h3{font-size:12.5pt}h4{font-size:10.6pt}h5{font-size:9.8pt}
p,ul,ol{margin:0 0 .75em}li{margin-bottom:.22em}p,li{orphans:3;widows:3}
a{color:#1d4f86;text-decoration:none}
code{font:8.4pt "DejaVu Sans Mono",monospace;overflow-wrap:anywhere}pre{background:#eef3f5;padding:3mm;white-space:pre-wrap;overflow-wrap:anywhere;font-size:8pt;break-inside:avoid-page}
table{border-collapse:collapse;width:100%;font-size:8.3pt;line-height:1.38;margin:0 0 1.2em}
th,td{text-align:left;vertical-align:top;padding:1.3mm 2mm 1.3mm 0;border-bottom:.25mm solid #cbd6dc;overflow-wrap:break-word}
th{font-weight:600}thead{display:table-header-group}tr{break-inside:avoid}
td[align=right],th[align=right],td[style*=right],th[style*=right]{text-align:right}
img{max-width:100%;max-height:98mm;height:auto;display:block;margin:2mm 0}
figure{margin:0 0 5mm;break-inside:avoid}figcaption{font-size:8.3pt;color:#4a6072}
blockquote{margin:0 0 1em;padding:2.5mm 4mm;background:#efe8c8;break-inside:avoid}blockquote p:last-child{margin:0}
.part{break-before:page;height:225mm;display:flex;flex-direction:column;justify-content:flex-end;padding-bottom:16mm}.part h1{font-size:34pt;margin:0 0 6mm}
.part ul{list-style:none;padding:0;font-size:11pt}
.doc{break-before:page}.doc>h2:first-of-type{margin-top:0;font-size:21pt}

#report table{break-inside:avoid}
.wide{page:wide}.wide img{max-height:88mm}
.src{font-size:8pt;color:#4a6072;margin:0 0 5mm}
.cover{page:cover;height:279mm;position:relative;overflow:hidden}.cover img{width:216mm;max-width:none;max-height:none;height:140mm;object-fit:cover;margin:0;object-position:72% 50%}
.cover div{padding:14mm 17mm}.cover h1{font-size:38pt;line-height:1.04}.cover p{font-size:12.5pt;max-width:140mm}
.toc{break-before:page}.toc ol{list-style:none;padding:0;margin:0}.toc li{display:flex;margin:0;padding:1mm 0;border-bottom:.2mm solid #dfe8ec}.toc a{flex:1;color:inherit}.toc .p{font-weight:600;padding-top:3.4mm;border-bottom:.35mm solid #14283a}
.toc .s a{padding-left:5mm}.toc span{font-variant-numeric:tabular-nums}
"""


WIDE = {"roboboat/drawings/printed/README.md", "docs/05-test-plan.md", "docs/06-risk-register.md", "software/sim/results/montecarlo.md"}      # tables with eight or more columns
JPG = Path(tempfile.mkdtemp())


def picture(p):
    """A smaller copy for print: at most 1500 pixels wide, JPEG where that saves space."""
    from PIL import Image
    if p.suffix.lower() != ".png" or p.stat().st_size < 60_000: return p
    out = JPG / (slug(p.relative_to(ROOT)) + ".jpg")
    if not out.exists():
        im = Image.open(p)
        if im.mode in ("RGBA", "LA", "P"): im = im.convert("RGBA"); bg = Image.new("RGB", im.size, "white"); bg.paste(im, mask=im.split()[3]); im = bg
        im = im.convert("RGB"); im.thumbnail((1500, 2400)); im.save(out, quality=86, optimize=True)
    return out if out.stat().st_size < p.stat().st_size else p


def slug(p): return re.sub(r"[^a-z0-9]+", "-", str(p).lower()).strip("-")


def included(): return {f for _, fs in PARTS for f in fs if (ROOT / f).exists()}


def doc(path, text=None, shift=1, prefix=None):
    """One markdown file as HTML. Links to other included files become page links, the rest point to the repository."""
    src = ROOT / path; pre = prefix or slug(path); inc = included()
    r = subprocess.run(["pandoc", "-f", "gfm", "-t", "html", "--wrap=none", f"--shift-heading-level-by={shift}", f"--id-prefix={pre}--"], input=text or src.read_text(), capture_output=True, text=True, check=True).stdout
    base = src.parent

    def link(m):
        attr, u = m.group(1), html.unescape(m.group(2))
        if re.match(r"(https?:|mailto:|data:|file:|#)", u): return m.group(0)
        f, _, frag = u.partition("#"); q = (base / f).resolve()
        if attr == "src":
            if not q.exists(): print("MISSING PICTURE:", path, "->", m.group(0)[:120])
            return f'src="{picture(q).as_uri()}"' if q.exists() else 'src=""'
        try: rel = str(q.relative_to(ROOT))
        except ValueError: return f'href="{u}"'
        if q.is_dir() and rel + "/README.md" in inc: rel += "/README.md"
        if rel in inc: return f'href="#{slug(rel)}--{frag}"' if frag else f'href="#{slug(rel)}"'
        return f'href="{REPO}{rel}"'
    return re.sub(r'\b(src|href)="([^"]*)"', link, r)


def title_of(path):
    m = re.search(r"^# (.+)$", (ROOT / path).read_text(), re.M)
    return re.sub(r"[*`]", "", m.group(1)) if m else Path(path).stem


def to_pdf(page, out):
    with tempfile.NamedTemporaryFile("w", suffix=".html", delete=False, dir=out.parent) as f: f.write(page)
    js = ("const {chromium}=require('playwright');(async()=>{const b=await chromium.launch();const p=await b.newPage();await p.goto('file://'+process.argv[1],{waitUntil:'load',timeout:0});"
          "await p.pdf({path:process.argv[2],preferCSSPageSize:true,printBackground:true,outline:true,tagged:true,timeout:0});await b.close()})()")
    subprocess.run(["node", "-e", js, f.name, str(out)], check=True); Path(f.name).unlink()


def main():
    from pypdf import PdfReader, PdfWriter
    from reportlab.pdfgen import canvas
    import front
    ap = argparse.ArgumentParser(); ap.add_argument("--front", action="store_true"); ap.add_argument("-o", default=str(HERE / "two-boats-report.pdf")); a = ap.parse_args()
    parts = [] if a.front else [(t, [f for f in fs if (ROOT / f).exists()]) for t, fs in PARTS]
    missing = [f for _, fs in PARTS for f in fs if not (ROOT / f).exists()]
    if missing: print("not there yet:", *missing)
    body = f'<section class="doc" id="report">{doc("docs/report/report.md", front.fill((HERE / "report.md").read_text()), 0)}</section>'
    toc = [("p", "report", "1. Report")]
    for n, (t, fs) in enumerate(parts, 2):
        toc.append(("p", f"part-{n}", f"{n}. {t}")); names = [(slug(f), title_of(f), f) for f in fs]
        body += f'<section class="part" id="part-{n}"><h1>{n}. {t}</h1><ul>' + "".join(f'<li><a href="#{s}">{html.escape(x)}</a></li>' for s, x, _ in names) + "</ul></section>"
        for s, x, f in names:
            toc.append(("s", s, x)); body += f'<section class="doc{" wide" if f in WIDE else ""}" id="{s}">{doc(f)}</section>'
    sheets = [] if a.front else [(t, [p for p in ps if p.exists()]) for t, ps in SHEETS]
    out = Path(a.o); tmp = out.with_suffix(".body.pdf"); pages, total = {}, 0
    for _ in range(3):                       # contents need page numbers, page numbers need the contents
        rows = "".join(f'<li class="{c}"><a href="#{i}">{html.escape(x)}</a><span>{pages.get(i, "")}</span></li>' for c, i, x in toc)
        k = total + 1; n = len(parts) + 2
        if sheets:
            rows += f'<li class="p"><a>{n}. Drawing sheets</a><span>{k if total else ""}</span></li>'; k += 1
            for t, ps in sheets: rows += f'<li class="s"><a>{t}, {len(ps)} sheets</a><span>{k if total else ""}</span></li>'; k += len(ps)
        to_pdf(f'<!DOCTYPE html><html lang="en"><meta charset="utf-8"><title>Two boats: full report</title><style>{CSS}</style><body>{front.cover()}<section class="toc"><h1>Contents</h1><ol>{rows}</ol></section>{body}</body></html>', tmp)
        rd = PdfReader(tmp); dest = rd.named_destinations
        new = {i: rd.get_destination_page_number(dest["/" + i] if "/" + i in dest else dest[i]) + 1 for _, i, _ in toc}
        same = new == pages and total == len(rd.pages); pages, total = new, len(rd.pages)
        if same: break
    w = PdfWriter(); w.append(tmp); inv = sorted((p, next(x for _, j, x in toc if j == i)) for i, p in pages.items())
    if sheets:
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(612, 792)); c.setFont("Helvetica-Bold", 30); c.drawString(48, 150, f"{len(parts) + 2}. Drawing sheets"); c.setFont("Helvetica", 11)
        c.drawString(48, 124, "Vector drawings, printed here at their own size. Full-size cutting templates are separate files in the repository."); c.save(); b.seek(0)
        w.append(b); top = w.add_outline_item(title=f"{len(parts) + 2}. Drawing sheets", page_number=len(w.pages) - 1)
        for t, ps in sheets:
            sec = w.add_outline_item(title=t, page_number=len(w.pages), parent=top); inv.append((len(w.pages) + 1, t))
            for p in ps: k = len(w.pages); w.append(str(p), import_outline=False); w.add_outline_item(title=p.stem.replace("_", " "), page_number=k, parent=sec)
    for i, pg in enumerate(w.pages):         # footer: chapter on the left, page on the right
        if i == 0: continue
        W, Hh = float(pg.mediabox.width), float(pg.mediabox.height); s = max(1.0, W / 1100)
        name = next((x for p, x in reversed(inv) if p <= i + 1), "Contents")
        b = io.BytesIO(); c = canvas.Canvas(b, pagesize=(W, Hh)); c.setFillColorRGB(.29, .38, .45); c.setFont("Helvetica", 8 * s)
        text = i < total or i == total and sheets
        if text: c.drawString(48, 30, name[:90].encode("latin-1", "replace").decode("latin-1"))
        c.drawRightString(W - (48 if text else 10 * s), 30 if text else 6 * s, str(i + 1)); c.save(); b.seek(0)
        pg.merge_page(PdfReader(b).pages[0])
    w.add_metadata({"/Title": "Two boats: Allegheny and Monongahela, full report", "/Subject": "RoboBoat 2027 and Promoting Electric Propulsion 2027"})
    w.compress_identical_objects(); w.write(tmp)
    import pikepdf
    flat = lambda x: re.sub(r"\s+", "", x)
    heads = {flat(x): x for x in (" ".join(html.unescape(re.sub(r"<[^>]+>", "", h)).split()) for h in re.findall(r"<h[1-6][^>]*>(.*?)</h[1-6]>", front.cover() + body, re.S)) if x}
    def clean(items):                        # the browser drops spaces at line breaks and doubles some titles
        for it in items:
            t = flat(it.title); hit = heads.get(t) or max((v for k, v in heads.items() if t.startswith(k[:10]) and t.endswith(k[-10:]) and len(k) * 2.5 >= len(t)), key=len, default=None)
            if hit: it.title = hit
            clean(it.children)
    with pikepdf.open(tmp) as d:
        with d.open_outline() as o: clean(o.root)
        d.save(out, object_stream_mode=pikepdf.ObjectStreamMode.generate, compress_streams=True)      # a quarter of the size
    tmp.unlink()
    print(out, len(w.pages), "pages,", round(out.stat().st_size / 1e6, 1), "MB")


if __name__ == "__main__":
    main()
