#!/usr/bin/env python3
"""Gambar 4.1–4.4 skripsi dari hasil/angka_bab4.json, ditulis ke hasil/gambar/.
Gaya sama dengan naskah: bingkai penuh, label sumbu bersatuan, label panel (a)/(b) di bawah, koma desimal.
Bland–Altman: garis bias utuh, batas ±1,96 SD putus-putus, nilai garis di tepi kanan.

    python hasil/buat_gambar.py          # gambar
    python hasil/buat_gambar.py angka    # cetak angka Bab 4 yang dipakai naskah
"""
import json
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from gaya import gaya, INK, INK2, RADAR  # noqa: E402

BLUE, GRAY = "#2f6fb2", "#9a9a9a"
WARNA_BLOK = {"chimp": "#f4c7b8", "motorik": "#bfe3cf", "diam": "#f2f2f2"}
J = json.load(open(os.path.join(HERE, "angka_bab4.json"), encoding="utf-8"))
PIDS = J["peserta"]


def koma(x, fmt="%.1f"):
    return (fmt % x).replace(".", ",").replace("-", "−")


def panel(ax, huruf, y=-0.28):
    ax.text(0.5, y, "(%s)" % huruf, transform=ax.transAxes, ha="center", va="top", fontsize=9)


def arsir_blok(ax, blok, t0, label=True):
    for nm, a, b in blok:
        jenis = "chimp" if nm.startswith("chimp") else "motorik" if nm == "motorik" else None
        if nm in ("baseline", "pemulihan"):
            jenis = "diam"
        if jenis:
            ax.axvspan((a - t0) / 60, (b - t0) / 60, color=WARNA_BLOK[jenis], lw=0, zorder=0)
            if label:
                ax.text(((a + b) / 2 - t0) / 60, 1.02, nm, transform=ax.get_xaxis_transform(), ha="center",
                        va="bottom", fontsize=7, color=INK2)


def g_track(dst):
    plt = gaya()
    c = J["hr"]["contoh"]
    t, blok = np.array(c["t"]), c["blok"]
    t0 = blok[0][1]
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 4.4), sharex=True)
    ecg = np.array(c["ecg"], float)
    for ax, kunci, nama, warna, huruf in ((axes[0], "offline", "HR radar offline", BLUE, "a"),
                                         (axes[1], "rt", "HR radar real-time", RADAR, "b")):
        arsir_blok(ax, blok, t0, label=(huruf == "a"))
        ax.plot((t - t0) / 60, ecg, color=INK, lw=0.8, label="HR ECG")
        ax.plot((t - t0) / 60, np.array(c[kunci], float), color=warna, lw=0.9, label=nama)
        ax.set_ylabel("HR (bpm)")
        ax.legend(fontsize=7, loc="upper left", ncol=2)
        lo, hi = np.nanmin(ecg), np.nanmax(ecg)
        ax.set_ylim(lo - 12, hi + 18)
        ax.set_xlim(0, (t[-1] - t0) / 60)
    axes[0].tick_params(labelbottom=True)
    axes[0].set_xlabel("Waktu sejak awal adaptasi (menit)")
    axes[1].set_xlabel("Waktu sejak awal adaptasi (menit)")
    panel(axes[0], "a", -0.3)
    panel(axes[1], "b", -0.3)
    fig.subplots_adjust(hspace=0.62)
    fig.savefig(dst)


def g_bland(dst):
    import matplotlib.transforms as mtr
    plt = gaya()
    R = J["hr"]["window60_baris"]
    W = J["hr"]["window60"]
    mode = (("offline", "offline", "ecg", "a"), ("rt_wakil", "rt", "ecg_wakil", "b"))
    fig, axes = plt.subplots(1, 2, figsize=(7.2, 2.9), sharey=True)
    for ax, (k, est, ref, huruf) in zip(axes, mode):
        a = np.array([r[est] for r in R], float)
        b = np.array([r[ref] for r in R], float)
        ok = np.isfinite(a) & np.isfinite(b)
        m, d = (a[ok] + b[ok]) / 2, a[ok] - b[ok]
        ax.scatter(m, d, s=7, color=BLUE, alpha=0.6, lw=0)
        s = W[k]
        tr = mtr.blended_transform_factory(ax.transAxes, ax.transData)
        for v, ls, teks in ((s["loa_atas"], "--", "+1,96 SD = " + koma(s["loa_atas"], "%.2f")),
                            (s["bias"], "-", "Rata-rata = " + koma(s["bias"], "%.2f")),
                            (s["loa_bawah"], "--", "−1,96 SD = " + koma(s["loa_bawah"], "%.2f"))):
            ax.axhline(v, color=RADAR if ls == "-" else INK2, lw=0.9, ls=ls)
            ax.text(1.02, v, teks, transform=tr, ha="left", va="center", fontsize=7.5, color=INK, clip_on=False)
        ax.set_xlabel("Rata-rata radar dan ECG (bpm)")
        panel(ax, huruf, -0.3)
    axes[0].set_ylabel("Radar − ECG (bpm)")
    axes[0].set_ylim(-40, 40)
    fig.subplots_adjust(wspace=0.62)
    fig.savefig(dst)


def g_blok(dst):
    plt = gaya()
    P = J["blok"]["per_orang"]
    blok = ("motorik", "chimp1", "chimp2", "pemulihan")
    sumber = (("ecg", "ECG", INK), ("offline", "Radar offline", BLUE), ("rt", "Radar real-time", RADAR))
    fig, ax = plt.subplots(figsize=(6.3, 2.9))
    lebar = 0.25
    rng = np.random.default_rng(1)
    for j, (k, nama, warna) in enumerate(sumber):
        d = np.array([[P[p][b][k] - P[p]["baseline"][k] for b in blok] for p in PIDS])
        x = np.arange(len(blok)) + (j - 1) * lebar
        ax.bar(x, d.mean(0), width=lebar * 0.92, color=warna, alpha=0.85 if k != "ecg" else 0.75, label=nama,
               yerr=d.std(0, ddof=1), error_kw=dict(lw=0.8, capsize=2.5, ecolor=INK2))
        for i in range(len(blok)):
            ax.scatter(x[i] + rng.uniform(-0.06, 0.06, len(PIDS)), d[:, i], s=7, color="white", edgecolor=INK,
                       lw=0.5, zorder=3)
    ax.axhline(0, color=INK, lw=0.7)
    ax.set_xticks(range(len(blok)))
    ax.set_xticklabels(blok)
    ax.set_ylabel("HR blok − HR baseline (bpm)")
    ax.set_xlabel("Blok")
    ax.legend(fontsize=7, loc="upper right", ncol=3)
    lo, hi = ax.get_ylim()
    ax.set_ylim(lo, hi + 0.25 * (hi - lo))
    fig.savefig(dst)


def g_ba_peserta(dst):
    plt = gaya()
    K = J["klasifikasi"]
    seri = (("Aturan A (ΔIBI < 0)", "Aturan A", GRAY, "s"), ("Regresi logistik (ΔIBI)", "Regresi logistik (ΔIBI)", RADAR, "o"))
    fig, axes = plt.subplots(2, 1, figsize=(6.3, 4.6), sharex=True)
    x = np.arange(len(PIDS))
    for ax, win, huruf in zip(axes, ("60", "120"), "ab"):
        H = K[win]
        for kunci, nama, warna, mk in seri:
            v = [H["kandidat"][kunci]["per_orang"][p] for p in PIDS]
            ax.plot(x, v, color=warna, marker=mk, ms=4.5, lw=1.0, label=nama)
        v = [H["kontrol_urutan_blok"]["per_orang"][p] for p in PIDS]
        ax.plot(x, v, color=INK2, marker="^", ms=4, lw=0.8, ls=":", label="Kontrol urutan blok")
        ax.axhline(0.5, color=INK, lw=0.8, ls="--")
        ax.set_ylim(0.2, 1.08)
        ax.set_ylabel("BA")
        ax.set_xticks(x)
        ax.set_xticklabels(PIDS)
        ax.tick_params(labelbottom=True)
        ax.set_xlabel("Peserta uji")
        if huruf == "a":
            ax.legend(fontsize=7, loc="lower center", bbox_to_anchor=(0.5, 1.02), ncol=3)
        panel(ax, huruf, -0.3)
    fig.subplots_adjust(hspace=0.62)
    fig.savefig(dst)


def angka():
    """Cetak angka yang dipakai di teks dan tabel BAB 4 (koma desimal)."""
    D, H, B, K = J["data"], J["hr"], J["blok"], J["klasifikasi"]
    print("== data")
    for p in PIDS:
        d = D[p]
        print(p, d["varian"], koma(d["durasi_protokol_menit"]), koma(d["laju"], "%.2f"), koma(d["laju_min_blok"], "%.2f"),
              koma(d["hilang_total_s"]), koma(d["hilang_maks_blok_s"]), koma(d["cocok_pct"]), koma(d["cocok_min_blok"]),
              koma(d["jenuh_maks_pct"], "%.2f"), d["checksum"], d["hasil"], d["blok_tidak_ok"])
    print("== hr sampel (rata-rata per peserta)")
    for k, v in H["sampel"].items():
        s = v["semua"]
        print(k, "MAE", koma(s["mae"], "%.2f"), "SD", koma(s["mae_sd"], "%.2f"), "rentang", koma(s["mae_min"], "%.2f"),
              koma(s["mae_maks"], "%.2f"), "<=5", koma(s["dalam5"]), ">10", koma(s["lebih10"]), "bias", koma(s["bias"], "%.2f"),
              "| istirahat", koma(v["istirahat"]["mae"], "%.2f"), "tugas", koma(v["tugas"]["mae"], "%.2f"))
    print("per peserta MAE:")
    for p in PIDS:
        print(" ", p, *[koma(H["sampel"][k]["per_orang"][p]["mae"], "%.2f") for k in ("offline", "rt_wakil", "rt_sekarang")],
              *[koma(H["window60"][k]["mae_per_orang"][p], "%.2f") for k in ("offline", "rt_wakil", "rt_sekarang")])
    print("delay", H["delay_s"], H["delay_per_orang"], "ECG", koma(H["ecg_min"]), koma(H["ecg_maks"]), "contoh", H["contoh_pid"])
    for k, s in H["window60"].items():
        print("window60", k, "n", s["n"], "MAE", koma(s["mae"], "%.2f"), "bias", koma(s["bias"], "%.2f"), "SD", koma(s["sd"], "%.2f"),
              "LoA", koma(s["loa_bawah"], "%.2f"), koma(s["loa_atas"], "%.2f"), "<=5", koma(s["dalam5"]), "r", koma(s["r"], "%.2f"))
    print("== blok")
    for b, v in B["ringkas"].items():
        print(b, *["%s %s±%s Δ %s±%s naik %d" % (s, koma(x["rata"]), koma(x["sd"]), koma(x["delta_rata"]), koma(x["delta_sd"]),
                                                    x["n_naik"]) for s, x in v.items()])
    print("== klasifikasi")
    for win, Hk in K.items():
        print("window", win, "n", Hk["n_window"], Hk["n_tugas"], Hk["n_pemulihan"])
        for nama, r in list(Hk["kandidat"].items()) + [("Kontrol urutan blok", Hk["kontrol_urutan_blok"])] + \
                [("ECG " + k, v) for k, v in Hk["ecg"].items() if k != "n_window"]:
            print("  %-32s BA %s ± %s [%s–%s] %d/10 p1 %s | vs A %s p2 %s | rec T %s P %s | %s" % (
                nama, koma(r["ba"], "%.2f"), koma(r["ba_sd"], "%.2f"), koma(r["ba_min"], "%.2f"), koma(r["ba_maks"], "%.2f"),
                r["di_atas_0_5"], koma(r["p_vs_0_5_satu_sisi"], "%.3f"),
                koma(r.get("selisih_vs_A", float("nan")), "%+.3f"), koma(r.get("p_vs_A_dua_sisi", float("nan")), "%.2f"),
                koma(r["recall_tugas"], "%.2f"), koma(r["recall_pemulihan"], "%.2f"),
                {b: koma(v, "%.2f") for b, v in r["prop_tugas_per_blok"].items()}))
        r = Hk["kandidat"]["Regresi logistik (ΔIBI)"]
        print("  konfusi LR:", r["konfusi"], "per orang", {p: koma(v, "%.2f") for p, v in r["per_orang"].items()})
        print("  model akhir:", {k: round(v, 3) for k, v in Hk["model_akhir"].items()})


def main():
    if len(sys.argv) > 1 and sys.argv[1] == "angka":
        angka()
        return
    for nama, fn in (("bab4_track", g_track), ("bab4_bland", g_bland), ("bab4_blok", g_blok), ("bab4_ba_peserta", g_ba_peserta)):
        fn(os.path.join(HERE, "gambar", nama + ".png"))
    print("selesai")


if __name__ == "__main__":
    main()
