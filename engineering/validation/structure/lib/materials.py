"""Sourced material data with conservative knock-downs. rho in tonne/mm3, stresses and moduli in MPa.

SRC holds one line per source; the report prints it. Nothing here is a test of our own material: coupon tests close it.
"""
SRC = {
    'okoume': ('CIRAD Tropix data sheet for okoume (mean, 12 % moisture): density 440 kg/m3, bending strength 62, crushing 36, E 9690 MPa. '
               'Multiplied by 0.8 as ISO/DIS 12215-5.2 E.2.2 asks for untested wood.', 'https://tropix.cirad.fr/FichiersComplementaires/EN/Africa/OKOUME%202024.pdf'),
    'joubert': ('Joubert 4 mm okoume is listed with 11/10 mm face veneers, so the core veneer is 1.8 mm.', 'https://internationaltimber.com/wp-json/productToPDF/v1/output?id=7645'),
    'iso': ('ISO/DIS 12215-5.2 (2004 public draft hosted by NMMA): bottom pressure eq. 1-7, plywood table E.2, design stress 0.5 of ultimate, GRP table C.1. '
            'The published 2008/2019 editions must be bought and re-checked.', 'https://www.nmma.org/assets/cabinets/Cabinet55/DIS_12215-5.2_with_fig-2004-03-25.doc'),
    'wood_shear': ('PROTA okoume: shear parallel to grain 4-8 MPa. Rolling shear taken as about 20 % of it (USDA Wood Handbook ch. 5: 18-28 %).',
                   'https://uses.plantnet-project.org/en/Aucoumea_klaineana_(PROTA)'),
    'petg': ('Prusament PETG data sheet: yield 47 MPa in plane, 30 +/- 5 MPa across layers, E 1.5/1.4 GPa.', 'https://cdn.shopify.com/s/files/1/1745/6181/files/PETG_TechSheet_ENG.pdf'),
    'petg_fat': ('Martins et al., Polymers 2024, 16, 1868: FFF PETG, R=0.2: 16.3 MPa range fails at ~13 000 cycles, 12.2 at ~31 000, 8.2 at ~130 000. No run-out seen.',
                 'https://www.mdpi.com/2073-4360/16/13/1868'),
    'asa_fat': ('FFF fatigue limits at 1e6 cycles, R=0.05: ASA 8 MPa range (25 % of 31.7 MPa), Nylon 12 7.4 MPa, PC 3.6 MPa.', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC12845617/'),
    'pa6cf': ('Fiberon PA6-CF20 data sheet V1.1: dry 109/54 MPa (in plane/across layers), E 8.6/3.8 GPa; WET 54.7/25.5 MPa, E 2.5/1.06 GPa.',
              'https://fiberon.polymaker.com/wp-content/uploads/TDS_FIBERON-PA6-CF20_V1.1_EN.pdf'),
    'xps': ('Yoshihara & Maruta, Polymers 2019: XPS at 26 kg/m3, weakest direction: shear strength 0.157 MPa, G 4.5 MPa.', 'https://pmc.ncbi.nlm.nih.gov/articles/PMC7023555/'),
    'xps_c': ('Owens Corning bulletin 10015702 (ASTM C578): Type X (Foamular 150) 104 kPa, Type IV (250) 173 kPa compressive, 276/345 kPa flexural.',
              'https://www.owenscorning.com/dms/10015702'),
    'xps_t': ('DuPont Panel Core 30 XPS: C273 shear 35 psi, D1623 tension 65 psi, shear modulus 400 psi minimum.', 'https://www.dupont.com/products/styrofoam-brand-panel-core-30.html'),
    'al6061': ('6061-T6: yield 276 typical, 240 MPa minimum; fatigue 96.5 MPa at 5e8 cycles (MatWeb/AA). 6105-T5 extrusion taken the same.',
               'https://www.aerospacemetals.com/wp-content/uploads/2023/06/Aluminum-6061-T6-6061-T651.pdf'),
    'ss316': ('316 annealed: 0.2 % yield 205 MPa minimum.', 'https://www.upmet.com/sites/default/files/products/datasheet/316316l-datasheet.pdf'),
    'ss174': ('17-4PH: 760 MPa yield used here (Protolabs sheet, 110 ksi); H1025 bar is higher. Endurance 517 MPa in air (Xometry), knocked down to 200 MPa wet.',
              'https://www.protolabs.com/media/emjmi1sa/2025-043-stainless-steel-17-4-ph_data-sheet.pdf'),
    'ext20': ('RS PRO 20x20 slot-5 profile: I = 0.74 cm4.', 'https://docs.rs-online.com/d7d9/A700000016255268.pdf'),
    'epoxy': ('WEST SYSTEM 105/206: tension 50 MPa. Bonded wood and foam joints are governed by the wood or foam, never by the epoxy.',
              'https://cdn.shopify.com/s/files/1/1078/5560/files/WEST_SYSTEM_105_Resin_with_206_Slow_Hardener_TDS.pdf'),
}

VENEER = dict(kind='wood', E1=7750., E2=400., G12=460., nu12=.3, G13=460., G23=150., rho=.54e-9, ft=50., fc=29., fb=50., ft2=2., fc2=4., fs=5.0)
ROLLING = 1.0       # MPa, plywood rolling shear, okoume
ROLLING_BIRCH = 1.77  # MPa, birch plywood (strut knees, bow block)


def glass(gsm, psi=.48):
    """Woven E-glass/epoxy hand lay-up from ISO/DIS table C.1. Returns (material, thickness mm, areal mass kg/m2)."""
    w = gsm / 1000
    t = w * (1 / 2560 + (1 - psi) / psi / 1180) * 1000
    ft, fc = 1278 * psi ** 2 - 510 * psi + 123, 150 * psi + 72
    E = (37 * psi - 4.75) * 1e3
    m = dict(kind='glass', E1=E, E2=E, G12=(1.7 * psi + 2.24) * 1e3, nu12=.15, G13=2000., G23=2000., rho=w / psi / t * 1e-9, ft=ft, fc=fc,
             fb=min(ft, fc), ft2=ft, fc2=fc, fs=80 * psi + 38)
    return m, t, w / psi


def ply_layers(t):
    """Okoume plywood stack for nominal thickness t (3 plies to 5 mm, 5 plies to 7 mm, otherwise about 1.6 mm veneers)."""
    if t <= 3.2:
        f = .75 if t >= 3 else t / 4
        return [(VENEER, f, 0), (VENEER, t - 2 * f, 90), (VENEER, f, 0)]
    if t <= 5:
        return [(VENEER, 1.1, 0), (VENEER, t - 2.2, 90), (VENEER, 1.1, 0)]
    n = 5 if t <= 7 else 2 * int(round((t / 1.6 - 1) / 2)) + 1
    return [(VENEER, t / n, 90 * (i % 2)) for i in range(n)]


# flotation foam bonded inside the topsides, 30 kg/m3; its mass is booked as flotation, not structure
SIDE_FOAM = dict(kind='foam', E1=9., E2=9., G12=3.4, nu12=.3, G13=3.4, G23=3.4, rho=0., ft=.2, fc=.15, fb=.2, ft2=.2, fc2=.15, fs=.157)


def laminate(ply, inner=0, outer=0, name='', grain=0, foam=0):
    """Plywood with glass cloth [g/m2] inside (top, +z) and outside (bottom, -z)."""
    from .laminate import Laminate
    L = []
    if outer:
        m, t, _ = glass(outer)
        L.append((m, t, 0))
    L += [(m, t, a + grain) for m, t, a in ply_layers(ply)]
    if inner:
        m, t, _ = glass(inner)
        L.append((m, t, 0))
    if foam:
        L.append((SIDE_FOAM, foam, 0))
    return Laminate(L, name or f'{ply} mm ply, {outer} g/m2 out, {inner} g/m2 in')


AL = dict(E=69000., nu=.33, rho=2.70e-9, fy=240., fat=96.5 * .6)               # fatigue: surface and corrosion knock-down 0.6
SS316 = dict(E=193000., nu=.29, rho=8.0e-9, fy=205., fat=110.)
SS174 = dict(E=196000., nu=.27, rho=7.8e-9, fy=760., fat=200.)
XPS = dict(E=8.0, nu=.3, G=4.5, rho=26e-12, tau=.157, fc=.104, ft=.20)         # ft: about half of the DuPont minimum, for a lighter board
PRINT = {   # fy/fz: in-plane and across-layer strength; k: laboratory-to-part knock-down for printed parts (voids, notches, UV, water)
    'PETG': dict(E=1500., nu=.38, rho=1.27e-9, fy=47., fz=30., k=.65, fat=4.0, note='1e6-1e7 cycles, extrapolated from Martins et al.'),
    'ASA': dict(E=1420., nu=.38, rho=1.07e-9, fy=31.7, fz=20., k=.65, fat=8.0 / 2, note='staircase limit at 1e6'),
    'PA6-CF wet': dict(E=2500., nu=.38, rho=1.17e-9, fy=54.7, fz=25.5, k=.65, fat=.13 * 54.7, note='13 % of wet strength, no direct data'),
    'PA6-CF dry': dict(E=8600., nu=.35, rho=1.17e-9, fy=109., fz=54., k=.65, fat=.13 * 109, note='only true until it takes up water'),
}
