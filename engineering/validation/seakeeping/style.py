"""Figure style shared by the seakeeping and flooding tracks."""
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

BLUE, ORANGE, AQUA, YELLOW, GREY = '#257de0', '#f47230', '#00b894', '#f2a600', '#8a8a8a'
RAMP = ['#9cc4f5', '#5b9fee', '#257de0', '#0e3d7e']                    # ordered steps of one hue, light to dark
INK, INK2 = '#191919', '#666666'
plt.rcParams.update({'figure.facecolor': 'white', 'axes.facecolor': 'white', 'savefig.facecolor': 'white', 'font.family': 'DejaVu Sans', 'font.size': 9,
                     'text.color': INK, 'axes.labelcolor': INK2, 'xtick.color': INK2, 'ytick.color': INK2, 'axes.edgecolor': '#c8c8c8', 'axes.linewidth': .8,
                     'axes.spines.top': False, 'axes.spines.right': False, 'axes.grid': True, 'grid.color': '#ececec', 'grid.linewidth': .8, 'axes.axisbelow': True,
                     'lines.linewidth': 2, 'lines.markersize': 7, 'legend.frameon': False, 'axes.titlesize': 10, 'axes.titleweight': 'bold', 'axes.titlelocation': 'left',
                     'xtick.major.size': 0, 'ytick.major.size': 0, 'figure.dpi': 150})


def fig(w=6.4, h=3.6, n=1, m=1, **k):
    f, a = plt.subplots(m, n, figsize=(w, h), layout='constrained', **k)
    return f, a


def limit(ax, y, text, x=.99, va='bottom', axis='y'):
    """Criterion line with its label."""
    if axis == 'y':
        ax.axhline(y, color=INK2, lw=1, ls=(0, (4, 3)))
        ax.annotate(text, (x, y), xycoords=('axes fraction', 'data'), ha='right', va=va, color=INK2, fontsize=8, xytext=(0, 2 if va == 'bottom' else -2), textcoords='offset points')
    else:
        ax.axvline(y, color=INK2, lw=1, ls=(0, (4, 3)))
        ax.annotate(text, (y, x), xycoords=('data', 'axes fraction'), ha='left', va='top', color=INK2, fontsize=8, xytext=(3, 0), textcoords='offset points')


def end(ax, x, y, text, dy=0, dx=5, ha='left'):
    ax.annotate(text, (x, y), xytext=(dx, dy), textcoords='offset points', va='center', ha=ha, color=INK, fontsize=8)


def save(f, folder, name):
    f.savefig(folder / 'figs' / name, dpi=150)
    plt.close(f)
