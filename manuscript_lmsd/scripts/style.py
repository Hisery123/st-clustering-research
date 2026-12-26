import matplotlib as mpl; mpl.use("Agg")
import matplotlib.pyplot as plt
mpl.rcParams.update({"font.family": ["Microsoft YaHei"], "font.size": 8, "axes.unicode_minus": False, "axes.edgecolor": "#c2c2c2", "axes.linewidth": .8, "axes.spines.top": False, "axes.spines.right": False, "xtick.color": "#666666", "ytick.color": "#666666", "axes.labelcolor": "#666666", "text.color": "#191919", "axes.titlesize": 9, "axes.titlelocation": "left", "legend.frameon": False, "savefig.dpi": 300, "savefig.bbox": "tight", "pdf.fonttype": 42})
C = {"lmsd": "#257de0", "banksy": "#f47230", "rasp": "#00b894", "spatialleiden": "#f2a600", "jspca": "#ee7fac"}
NAME = {"lmsd": "LMSD", "banksy": "BANKSY", "rasp": "RASP", "spatialleiden": "SpatialLeiden", "jspca": "jsPCA"}
SEL = {"lmsd": "{}", "banksy": '{"lam": 0.95, "k_geom": 50}', "rasp": '{"knn": 400, "beta": 0}', "spatialleiden": '{"ratio": 4, "knn": 30}', "jspca": '{"dims": 30}'}
SEQ = ["#84b9f3", "#519ced", "#257de0", "#1b64be", "#0f4a96"]
GRID = dict(color="#e7e7e7", lw=.6)
FIG = __import__("pathlib").Path(__file__).resolve().parent.parent / "figures"; RES = FIG.parent.parent / "experiments/count_first/results"
def save(f, n): f.savefig(FIG / f"{n}.pdf"); f.savefig(FIG / f"{n}.png", dpi=170); plt.close(f)
