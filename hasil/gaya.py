"""Gaya gambar naskah skripsi (dipakai buat_gambar.py)."""
INK, INK2, GRID = "#1f1f1f", "#6b6b6b", "#e6e6e6"
RADAR = "#d9541e"


def gaya():
    import locale

    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    # Koma desimal untuk angka sumbu (konvensi Indonesia). Hanya LC_NUMERIC; dilewati bila locale tidak tersedia.
    for nama in ("id_ID.UTF-8", "de_DE.UTF-8"):
        try:
            locale.setlocale(locale.LC_NUMERIC, nama)
            plt.rcParams["axes.formatter.use_locale"] = True
            break
        except locale.Error:
            pass
    plt.rcParams.update({
        "font.family": "sans-serif", "font.sans-serif": ["Helvetica", "Arial", "DejaVu Sans"],
        "font.size": 9, "axes.edgecolor": "#9a9a9a", "axes.linewidth": 0.6, "axes.labelcolor": INK,
        "xtick.color": INK2, "ytick.color": INK2, "axes.grid": True, "grid.color": GRID, "grid.linewidth": 0.5,
        "axes.spines.top": True, "axes.spines.right": True, "legend.frameon": True, "legend.edgecolor": "#bdbdbd",
        "legend.fancybox": False, "savefig.dpi": 300, "savefig.bbox": "tight",
        "savefig.facecolor": "white", "figure.facecolor": "white"})
    return plt
