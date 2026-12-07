#!/usr/bin/env python3
"""Tabel 4.1–4.6 skripsi sebagai CSV (desimal titik) dan model akhir sebagai JSON, dari hasil/angka_bab4.json.

    python hasil/buat_tabel.py
"""
import csv
import json
import os

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
J = json.load(open(os.path.join(HERE, "angka_bab4.json"), encoding="utf-8"))
P = J["peserta"]
OUT = os.path.join(HERE, "tabel")
KOLOM_HR = (("offline", "offline"), ("rt_wakil", "realtime_acuan_pusat_window"), ("rt_sekarang", "realtime_acuan_waktu_t"))


def tulis(nama, header, rows):
    with open(os.path.join(OUT, nama), "w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(header)
        for r in rows:
            w.writerow([("%.4f" % v) if isinstance(v, float) else v for v in r])
    print("ditulis hasil/tabel/" + nama)


def main():
    os.makedirs(OUT, exist_ok=True)
    # Tabel 4.1 Ringkasan kualitas data setiap peserta
    rows = []
    for p in P:
        d = J["data"][p]
        tidak_ok = [b for b, h, _, _ in d["blok_tidak_ok"] if h == "ULANG"]
        rows.append((p, d["varian"], d["laju"], d["hilang_total_s"], d["hilang_maks_blok_s"], d["cocok_pct"],
                     "OK" if d["hasil"] == "OK" else "ditandai (blok %s)" % ", ".join(tidak_ok)))
    tulis("tabel_4_1_kualitas_data.csv", ["peserta", "varian", "laju_radar_pasang_per_s", "radar_hilang_s",
                                          "radar_hilang_maks_satu_blok_s", "rpeak_cocok_rr_h10_pct", "status"], rows)
    # Tabel 4.2 MAE HR radar pada tingkat sampel setiap peserta (bpm)
    S = J["hr"]["sampel"]
    mae = {k: np.array([S[k]["per_orang"][p]["mae"] for p in P]) for k, _ in KOLOM_HR}
    rows = [(p,) + tuple(float(mae[k][i]) for k, _ in KOLOM_HR) for i, p in enumerate(P)]
    for nama, idx in (("rata-rata", slice(None)), ("rata-rata P01-P04", slice(0, 4)), ("rata-rata P05-P10", slice(4, 10))):
        rows.append((nama,) + tuple(float(mae[k][idx].mean()) for k, _ in KOLOM_HR))
        rows.append(("SD " + nama[10:] if len(nama) > 9 else "SD",) + tuple(float(mae[k][idx].std(ddof=1)) for k, _ in KOLOM_HR))
    tulis("tabel_4_2_mae_sampel_bpm.csv", ["peserta"] + [n for _, n in KOLOM_HR], rows)
    # Tabel 4.3 Akurasi HR radar pada tingkat window 60 detik
    W = J["hr"]["window60"]
    tulis("tabel_4_3_akurasi_window60.csv", ["perbandingan", "n_window", "mae_bpm", "bias_bpm", "loa_bawah_bpm",
                                             "loa_atas_bpm", "window_selisih_maks_5bpm_pct"],
          [(n, W[k]["n"], W[k]["mae"], W[k]["bias"], W[k]["loa_bawah"], W[k]["loa_atas"], W[k]["dalam5"]) for k, n in KOLOM_HR])
    # Tabel 4.4 Hasil LOSO kandidat algoritma dan Tabel 4.5 pembanding
    rows4, rows5 = [], []
    for w, H in J["klasifikasi"].items():
        for nama, r in H["kandidat"].items():
            rows4.append((w, nama, r["ba"], r["ba_sd"], r["di_atas_0_5"], r["p_vs_0_5_satu_sisi"],
                          r.get("selisih_vs_A", ""), r.get("p_vs_A_dua_sisi", "")))
        pemb = [("Kontrol urutan blok (waktu window)", H["kontrol_urutan_blok"])]
        pemb += [(k + " dengan HR ECG", v) for k, v in H["ecg"].items() if k != "n_window"]
        rows5 += [(w, nama, r["ba"], r["ba_sd"], r["di_atas_0_5"], r["p_vs_0_5_satu_sisi"]) for nama, r in pemb]
    tulis("tabel_4_4_loso_kandidat.csv", ["window_s", "algoritma", "ba", "ba_sd", "peserta_ba_di_atas_0_5",
                                          "p_terhadap_0_5_satu_sisi", "selisih_terhadap_aturan_a", "p_terhadap_aturan_a_dua_sisi"], rows4)
    tulis("tabel_4_5_pembanding.csv", ["window_s", "pembanding", "ba", "ba_sd", "peserta_ba_di_atas_0_5",
                                       "p_terhadap_0_5_satu_sisi"], rows5)
    # Tabel 4.6 Matriks konfusi algoritma terpilih
    r = J["klasifikasi"]["60"]["kandidat"]["Regresi logistik (ΔIBI)"]
    k = r["konfusi"]
    tulis("tabel_4_6_konfusi_terpilih.csv", ["kelas_sebenarnya", "diprediksi_tugas", "diprediksi_istirahat", "recall"],
          [("tugas", k["tp"], k["fn"], r["recall_tugas"]), ("istirahat", k["fp"], k["tn"], r["recall_pemulihan"])])
    # Model akhir
    m = J["klasifikasi"]["60"]["model_akhir"]
    out = dict(algoritma="Regresi logistik, fitur ΔIBI, window 60 s, dilatih pada 300 window P01–P10",
               aturan="tugas jika ΔIBI < ambang_ms, selain itu istirahat",
               ambang_ms=m["ambang_ms"], keterlambatan_keputusan_s=J["hr"]["delay_s"] + 30.0,
               standarisasi=dict(rata_rata_ms=m["mu_ms"], simpangan_ms=m["s_ms"]),
               regresi_logistik=dict(koefisien=m["w"], intersep=m["b"]),
               catatan="ΔIBI = IBI rata-rata window − IBI rata-rata window baseline orang yang sama; IBI = 60000/HR real-time")
    json.dump(out, open(os.path.join(HERE, "model_akhir.json"), "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("ditulis hasil/model_akhir.json: tugas jika ΔIBI < %.1f ms" % m["ambang_ms"])


if __name__ == "__main__":
    main()
