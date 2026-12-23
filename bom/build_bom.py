"""Build the bill of materials from bom/select.yaml (what we buy) and bom/sources/*.yaml (live vendor data).

python bom/build_bom.py [--check]   -> bom/out/bom.xlsx, bom.csv, summary.md, summary.json
Fails if a part is unknown, has no price, or breaks the $10,000 combined budget (parts, shipping, tax, contingency and entry fees).
`makerspace: true` on a line: tool or stock a university workshop normally has. Listed separately and not counted; ask before buying.
`later: true`: only useful after the core tasks work. Also listed separately and not counted.
"""
import csv
import json
import sys
from pathlib import Path
import yaml
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter

HERE = Path(__file__).parent
SECTIONS = {'roboboat': 'RoboBoat', 'pep': 'PEP boat', 'shared': 'Shared gear', 'spares': 'Spares', 'safety': 'Safety and shop', 'test': 'Test course'}


def load():
    parts = {}
    for f in sorted((HERE / 'sources').glob('*.yaml')):
        for q in yaml.safe_load(f.read_text()):
            assert q['id'] not in parts, f"duplicate id {q['id']}"
            parts[q['id']] = {**q, 'file': f.name}
    return parts, yaml.safe_load((HERE / 'select.yaml').read_text())


def rows(parts, sel):
    out = []
    for sec in SECTIONS:
        for r in sel.get(sec, []):
            q = parts[r['id']]
            price = q['price_usd']
            assert price is not None, f"no price for {r['id']}"
            out.append(dict(section=sec, id=r['id'], name=r.get('name', q['name']), use=r['use'], qty=r['qty'], unit=float(price), cost=round(r['qty'] * price, 2),
                            craft=bool(r.get('craft', sec == 'pep')), share=r.get('craft_share', 1.0), autonomy_only=r.get('autonomy_only', False), vendor=q['vendor'], url=q['url'], checked=str(q.get('price_date')),
                            source=q.get('price_source', ''), stock=str(q.get('in_stock', '')), lead=str(q.get('lead_time', '') or ''), order=r.get('order', 2), makerspace=bool(r.get('makerspace', False)), later=bool(r.get('later', False))))
    return out


def summarise(R, sel):
    b = sel['budget']
    tot = {s: round(sum(r['cost'] for r in R if r['section'] == s), 2) for s in SECTIONS}
    parts = sum(tot.values())
    ship = round(parts * b['shipping_pct'] / 100, 2)
    tax = round(parts * b['tax_pct'] / 100, 2)
    sub = parts + ship + tax
    cont = round(sub * b['contingency_pct'] / 100, 2)
    full = round(sum(r['cost'] * r['share'] for r in R if r['craft']), 2)
    craft = round(sum(r['cost'] * r['share'] for r in R if r['craft'] and not r['autonomy_only']), 2)
    return dict(sections=tot, parts=round(parts, 2), shipping=ship, tax=tax, contingency=cont, total=round(sub + cont, 2), limit=b['limit'],
                left=round(b['limit'] - sub - cont, 2), pep_autonomy=full, pep_craft=craft, pep_craft_cap=b['pep_craft_cap'], fees=b.get('fees', []), live=sum(r['source'] == 'live' for r in R), lines=len(R))


def xlsx(R, s, sel, path):
    wb = Workbook()
    ws = wb.active
    ws.title = 'Parts'
    head = ['Section', 'Part', 'Used for', 'Qty', 'Unit $', 'Cost $', 'Order wave', 'Vendor', 'Link', 'In stock', 'Lead time', 'Price checked', 'Price source', 'Counts toward PEP $1,500']
    ws.append(head)
    for r in R:
        ws.append([SECTIONS[r['section']], r['name'], r['use'], r['qty'], r['unit'], None, r['order'], r['vendor'], r['url'], r['stock'], r['lead'], r['checked'], r['source'], r['share'] if r['craft'] and not r['autonomy_only'] else 0])
        n = ws.max_row
        ws.cell(n, 6).value = f'=D{n}*E{n}'
        ws.cell(n, 9).hyperlink = r['url']
    n = ws.max_row
    for i, w in enumerate([14, 46, 40, 7, 10, 11, 8, 24, 40, 10, 30, 13, 12, 14], 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for c in ws[1]:
        c.font, c.fill, c.alignment = Font(bold=True, color='FFFFFF'), PatternFill('solid', fgColor='0B2A4A'), Alignment(wrap_text=True, vertical='center')
    for col in 'EF':
        for c in ws[col][1:]:
            c.number_format = '#,##0.00'
    ws.freeze_panes, ws.auto_filter.ref = 'C2', f'A1:N{n}'
    w2 = wb.create_sheet('Budget', 0)
    b = sel['budget']
    w2.append(['Budget', 'USD'])
    for k in SECTIONS:
        w2.append([SECTIONS[k], f"=SUMIF(Parts!A2:A{n},\"{SECTIONS[k]}\",Parts!F2:F{n})"])
    k = w2.max_row
    w2.append(['Parts total', f'=SUM(B2:B{k})'])
    w2.append([f"Shipping ({b['shipping_pct']}% allowance)", f"=B{k + 1}*{b['shipping_pct'] / 100}"])
    w2.append([f"Sales tax ({b['tax_pct']}%)", f"=B{k + 1}*{b['tax_pct'] / 100}"])
    w2.append([f"Contingency ({b['contingency_pct']}%)", f"=SUM(B{k + 1}:B{k + 3})*{b['contingency_pct'] / 100}"])
    w2.append(['Total', f'=SUM(B{k + 1}:B{k + 4})'])
    w2.append(['Limit', b['limit']])
    w2.append(['Left before entry fees', f'=B{k + 6}-B{k + 5}'])
    w2.append([])
    w2.append(['PEP craft value as a Budget Warrior (cap $1,500)', f'=SUMPRODUCT(Parts!D2:D{n},Parts!E2:E{n},Parts!N2:N{n})'])
    w2.append([])
    w2.append(['Entry fees, to be paid from what is left', ''])
    for f in b.get('fees', []):
        w2.append([f['name'], f['usd']])
    w2.column_dimensions['A'].width, w2.column_dimensions['B'].width = 52, 14
    for r in w2.iter_rows(min_col=2, max_col=2):
        r[0].number_format = '#,##0.00'
    for r in (1, k + 5, k + 7):
        for c in w2[r]:
            c.font = Font(bold=True)
    wb.save(path)


def main():
    parts, sel = load()
    every = rows(parts, sel)
    shop, later = [r for r in every if r['makerspace']], [r for r in every if r['later']]
    R = [r for r in every if not r['makerspace'] and not r['later']]
    s = summarise(R, sel)
    s['makerspace'] = round(sum(r['cost'] for r in shop), 2)
    s['later'] = round(sum(r['cost'] for r in later), 2)
    s['fee_total'] = sum(f['usd'] for f in s['fees'])
    s['left_after_fees'] = round(s['left'] - s['fee_total'], 2)
    out = HERE / 'out'
    out.mkdir(exist_ok=True)
    with open(out / 'bom.csv', 'w', newline='') as f:
        w = csv.DictWriter(f, fieldnames=list(R[0]))
        w.writeheader()
        w.writerows(R)
    xlsx(R, s, sel, out / 'bom.xlsx')
    (out / 'summary.json').write_text(json.dumps(s, indent=1))
    L = ['# Bill of materials', '', f"{s['live']} of {s['lines']} lines use a price read from the vendor page on the date shown in `bom.xlsx`.", '', '| Item | USD |', '|---|---:|']
    L += [f'| {SECTIONS[k]} | {v:,.0f} |' for k, v in s['sections'].items()]
    L += [f"| Shipping, tax, contingency | {s['shipping'] + s['tax'] + s['contingency']:,.0f} |", f"| **Total** | **{s['total']:,.0f}** |", f"| Entry fees | {s['fee_total']:,.0f} |", f"| Left of ${s['limit']:,} | {s['left_after_fees']:,.0f} |", '',
          f"PEP craft value: ${s['pep_autonomy']:,.0f}. The Autonomy division has no cap. Without autopilot, GNSS and battery monitor it is ${s['pep_craft']:,.0f}, so this boat does not fit the Budget Warrior division ($1,500)." if s['pep_craft'] > s['pep_craft_cap'] else
          f"PEP craft value: ${s['pep_autonomy']:,.0f}. Without autopilot, GNSS and battery monitor ${s['pep_craft']:,.0f}, inside the Budget Warrior cap of $1,500.", '']
    for k in SECTIONS:
        q = [r for r in R if r['section'] == k]
        if q:
            L += [f'## {SECTIONS[k]}', '', '| Part | Use | Qty | Unit | Cost |', '|---|---|---:|---:|---:|'] + [f"| [{r['name']}]({r['url']}) | {r['use']} | {r['qty']} | {r['unit']:.2f} | {r['cost']:.2f} |" for r in q] + ['']
    if shop:
        L += ['## Ask the makerspace first (not in the total)', '', '| Item | Use | Cost if bought |', '|---|---|---:|'] + [f"| [{r['name']}]({r['url']}) | {r['use']} | {r['cost']:.2f} |" for r in shop] + ['']
    if later:
        L += ['## Only when the core tasks work and money is left (not in the total)', '', '| Item | Use | Cost |', '|---|---|---:|'] + [f"| [{r['name']}]({r['url']}) | {r['use']} | {r['cost']:.2f} |" for r in later] + ['']
    (out / 'summary.md').write_text('\n'.join(L))
    print(json.dumps({k: v for k, v in s.items() if k != 'fees'}))
    bad = ['over the combined budget'] if s['left_after_fees'] < 0 else []
    if bad:
        sys.exit('; '.join(bad))


if __name__ == '__main__':
    main()
