#!/usr/bin/env python3
"""Prototipe tugas urutan angka (paradigma "chimpanzee test") untuk protokol stres baru.

    # dari root repo
    .venv/bin/python perekaman/chimp_game.py                  # prototipe, main bebas
    .venv/bin/python perekaman/chimp_game.py --pid P05 --blok I --mode uji --layar-penuh

Aturan (lihat docs/PROTOKOL_C8M.md):
- Kotak berangka 1..N muncul acak di papan berukuran tetap: grid 8 x 5, sel 100 px, kotak 88 px (--grid, --sel,
  --kotak), di tengah jendela. Kotak tidak boleh bersebelahan di sisi; bersebelahan diagonal boleh (--jarak).
  Peserta mengklik sesuai urutan.
- Tampilan: latar #F0EDE5, objek #004643; font --font dan --font-judul.
- Tahap latihan (sampai tahap pertama berhasil): angka tetap terlihat setelah 1 diklik.
  Sesudahnya, semua angka tertutup begitu angka 1 diklik.
- Tiap klik benar berbunyi nada tangga C mayor: 1 = do, 2 = re, ..., 8 = do satu oktaf di atasnya.
- Salah klik = tahap gagal. Tidak ada nyawa: tahap diulang dengan N yang sama dan tata letak baru.
  Tahap berhasil = N + 1. Skor = N terbesar yang berhasil diselesaikan.
- Umpan balik visual: konfeti saat tahap berhasil; layar bergoyang 0,45 detik saat salah klik.
- Untuk sesi (run_session.py C8 dan mock_session.py, lewat lib/chimp_blocks.py): --mulai-mono/--akhir-mono
  (mulai dan berhenti di jam jadwal protokol), --tutup-otomatis DETIK, --target N. --langsung: mulai saat dibuka.
- Varian blok C8-L (catatan studi (tidak disertakan)):
  --n-tetap N        jumlah angka tetap N (berhasil tidak menambah angka; blok "mudah")
  --selalu-terlihat  angka tidak pernah ditutup, jadi tidak perlu mengingat (blok "motorik": gerak sama,
                     beban ingatan rendah). Biasanya dipakai bersama --n-tetap.
- Varian "chimp acak" terjadwal (usulan pembimbing; catatan studi (tidak disertakan), mock C8A):
  --acak-detik T1,T2,..  detik sejak blok mulai. Di tiap detik itu SATU pengacakan dipicu: angka yang belum diklik
                     saling bertukar kotak (tidak ada yang tetap di kotaknya), kotak yang terlihat tidak berubah,
                     jadi ingatan peserta pasti salah. Saat pemicu tiba, pemain bisa sedang:
                       kasus 1: belum klik angka 1 (atau di layar hasil)  -> diacak saat angka 1 diklik;
                       kasus 2: sudah klik angka 1, sisa >= 2 tertutup  -> diacak saat itu juga (sisanya saja);
                       kasus 3: sisa 1 angka                            -> tahap dibiarkan selesai, diacak saat angka 1
                                                                            diklik di tahap berikutnya.
                     Pemicu yang tiba saat pengacakan sebelumnya masih tertunda dibatalkan. Tahap latihan tidak
                     pernah diacak (angka masih terlihat).
  --acak-kontrol     detik yang sama hanya dicatat, tanpa mengacak (marker kontrol di blok normal).
  Log tambahan <pid>_<blok>_<waktu>_acak.csv: satu baris per pemicu (waktu pemicu, kasus, status diacak /
  dibatalkan / tidak_terjadi / kontrol, waktu pengacakan = marker, tata letak sebelum dan sesudah).
- Mode prototipe punya tombol "Acak ulang" (tata letak baru, N sama, tidak dihitung gagal) dan "Stop".
  Mode uji tidak punya tombol itu dan berhenti sendiri setelah --durasi detik (bawaan 300).
  Esc selalu menghentikan sesi.

Log per sesi di --out (bawaan perekaman/log/):
  <pid>_<blok>_<waktu>_percobaan.csv   satu baris per tahap: N, hasil, waktu, tata letak
  <pid>_<blok>_<waktu>_klik.csv        satu baris per klik pada kotak
  <pid>_<blok>_<waktu>_ringkasan.json  skor tertinggi, jumlah percobaan, rekap per N
Waktu dicatat dua kali: time.time() (epoch) dan time.monotonic(), jam yang sama dengan events.csv di run_session.py.
"""
import argparse
import csv
import json
import math
import os
import random
import sys
import threading
import time
from datetime import datetime

import numpy as np
from PySide6.QtCore import QPointF, QRectF, Qt, QTimer
from PySide6.QtGui import QColor, QFont, QPainter, QPen
from PySide6.QtWidgets import QApplication, QWidget

VERSI = "0.3"   # 0.3: --acak-detik / --acak-kontrol (chimp acak terjadwal); 0.2: --n-tetap dan --selalu-terlihat (C8-L)
HERE = os.path.dirname(os.path.abspath(__file__))

# palet: latar krem + objek hijau tua kebiruan (permintaan 2026-11-11)
LATAR = QColor("#F0EDE5")
OBJEK = QColor("#004643")
OBJEK_TUA = QColor("#00312F")    # kotak yang salah diklik, bingkai kotak yang seharusnya (70% objek)
OBJEK_PUCAT = QColor("#C5CFC8")  # garis pemisah bar atas (18% objek di atas latar)

# Papan berukuran tetap di tengah jendela, tidak ikut melebar di layar besar. Referensi
# (tangkapan layar Human Benchmark): sel 90 px, kotak 80 px, grid 8 x 5.
KOLOM, BARIS = 8, 5   # --grid
SEL_PX = 100          # sisi sel dalam piksel logis; papan 800 x 500 (--sel). Mengecil bila jendela terlalu kecil.
RASIO_KOTAK = 0.88    # sisi kotak / sisi sel, jadi kotak 88 px (--kotak)
JARAK = "sudut"       # aturan jarak antarkotak (--jarak), lihat buat_tata_letak
N_AWAL = 4
N_MAKS = 40
UNGKAP_MS = 1100  # lama angka diperlihatkan setelah salah klik

FONT_JUDUL = "Futura"        # bisa diganti dengan --font-judul
FONT_TEKS = "Futura"         # angka, tombol, teks; bisa diganti dengan --font

# umpan balik visual
KONFETI_WARNA = [QColor(c) for c in ("#004643", "#1F6F68", "#4F9C92", "#8CC4B8", "#E3A93B", "#E07A5F")]
KONFETI_N = 140        # jumlah potongan konfeti saat tahap berhasil
GOYANG_S = 0.45        # lama layar bergoyang setelah salah klik (detik)
GOYANG_PX = 18         # simpangan awal goyangan (piksel, untuk tinggi jendela 720)
GOYANG_HZ = 13         # frekuensi goyangan


# ----------------------------------------------------------------------------- tata letak
TINGKAT_JARAK = ("renggang", "sudut", "bebas")


def buat_tata_letak(n, rng, kolom=KOLOM, baris=BARIS, jarak=JARAK, k=1):
    """Pilih n sel grid untuk kotak 1..n.

    Kembali: ([(angka, kol, baris), ...], tingkat), dengan tingkat aturan yang akhirnya terpenuhi:
      0 "renggang": tidak ada dua kotak yang bersentuhan, termasuk di sudut (jarak Chebyshev >= 2)
      1 "sudut":    boleh bersebelahan secara diagonal, tidak boleh bersebelahan di sisi.
                    Ini bawaan, karena di referensi kotak juga bisa bersebelahan diagonal.
      2 "bebas":    asal sel berbeda
    Pencarian dimulai dari aturan `jarak`. Bila n terlalu besar untuk aturan itu, aturan
    dilonggarkan ke tingkat berikutnya. Kapasitas pada grid 8 x 5: "renggang" selalu tercapai sampai
    n = 11, "sudut" sampai n = 18.
    Tiap kotak diambil acak dari sel yang sah. Dengan k > 1, yang dipilih adalah sel terjauh di
    antara k sel acak ("best candidate"). Cara itu membuat kotak lebih menyebar, tetapi membuat
    tepi grid hampir 2x lebih sering terisi daripada bagian tengah, jadi bawaannya k = 1.
    Nomor kotak diacak setelah posisi dipilih, supaya angka berurutan tidak cenderung berjauhan.
    """
    if not 1 <= n <= kolom * baris:
        raise ValueError("n di luar kapasitas grid")
    sel = [(c, r) for c in range(kolom) for r in range(baris)]
    aturan = (
        lambda a, b: max(abs(a[0] - b[0]), abs(a[1] - b[1])) >= 2,
        lambda a, b: abs(a[0] - b[0]) + abs(a[1] - b[1]) >= 2,
        lambda a, b: a != b,
    )
    mulai = TINGKAT_JARAK.index(jarak)
    for tingkat, sah in enumerate(aturan):
        if tingkat < mulai:
            continue
        for _ in range(80):
            pilih = []
            for _i in range(n):
                calon = [s for s in sel if all(sah(s, p) for p in pilih)]
                if not calon:
                    break
                sampel = rng.sample(calon, min(k, len(calon)))
                pilih.append(max(sampel, key=lambda s: min(
                    (math.hypot(s[0] - p[0], s[1] - p[1]) for p in pilih), default=0.0)))
            if len(pilih) == n:
                rng.shuffle(pilih)
                return [(i + 1, c, r) for i, (c, r) in enumerate(pilih)], tingkat
    raise RuntimeError("tata letak gagal dibuat")


# ----------------------------------------------------------------------------- suara
SR = 44100
_SEMI = (0, 2, 4, 5, 7, 9, 11)  # do re mi fa sol la si


def frekuensi_nada(angka):
    """1 = do (C4, 261,63 Hz), 2 = re, ..., 7 = si, 8 = do oktaf berikutnya, dan seterusnya (maks. 3 oktaf naik)."""
    oktaf = min((angka - 1) // 7, 3)
    return 261.6256 * 2 ** ((_SEMI[(angka - 1) % 7] + 12 * oktaf) / 12)


def gelombang_nada(f, dur=0.45, amp=0.32):
    t = np.arange(int(dur * SR)) / SR
    y = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t) + 0.12 * np.sin(6 * np.pi * f * t)
    env = np.minimum(t / 0.004, 1.0) * np.exp(-t / 0.13)
    return (amp / 1.42 * y * env).astype(np.float32)


def gelombang_salah(dur=0.35, amp=0.28):
    t = np.arange(int(dur * SR)) / SR
    y = sum(np.sign(np.sin(2 * np.pi * f * t)) * 0.5 + np.sin(2 * np.pi * f * t) * 0.5 for f in (110.0, 116.5))
    env = np.minimum(t / 0.005, 1.0) * np.exp(-t / 0.12)
    return (amp / 2 * y * env).astype(np.float32)


class Synth:
    """Pemutar nada latensi rendah: satu stream sounddevice terbuka terus, suara dicampur di callback."""

    def __init__(self, aktif=True):
        self.suara, self.lock, self.stream = [], threading.Lock(), None
        self.nada = {a: gelombang_nada(frekuensi_nada(a)) for a in range(1, N_MAKS + 1)}
        self.salah = gelombang_salah()
        if not aktif:
            return
        try:
            import sounddevice as sd
            self.stream = sd.OutputStream(samplerate=SR, channels=1, dtype="float32", blocksize=256,
                                          latency="low", callback=self._callback)
            self.stream.start()
        except Exception as e:  # tanpa perangkat suara game tetap jalan
            print("Suara tidak aktif:", e, file=sys.stderr)
            self.stream = None

    def _callback(self, out, frames, _time, _status):
        buf = np.zeros(frames, np.float32)
        with self.lock:
            sisa = []
            for w, pos in self.suara:
                m = min(frames, len(w) - pos)
                buf[:m] += w[pos:pos + m]
                if pos + m < len(w):
                    sisa.append((w, pos + m))
            self.suara = sisa
        np.clip(buf, -1.0, 1.0, out=buf)
        out[:, 0] = buf

    def mainkan(self, w):
        if self.stream is not None:
            with self.lock:
                self.suara.append((w, 0))

    def tutup(self):
        if self.stream is not None:
            self.stream.stop()
            self.stream.close()


# ----------------------------------------------------------------------------- log
KOLOM_PERCOBAAN = ["pid", "blok", "percobaan", "n_angka", "latihan", "hasil", "klik_benar",
                   "t_tampil_epoch", "t_tampil_mono", "rt_klik1_s", "t_selesai_epoch", "t_selesai_mono",
                   "durasi_s", "tingkat_jarak", "tata_letak", "diacak", "t_acak_mono", "tata_letak_asli"]
KOLOM_KLIK = ["pid", "blok", "percobaan", "n_angka", "klik_ke", "angka_diharapkan", "angka_diklik", "benar",
              "t_epoch", "t_mono", "t_sejak_tampil_s", "kol", "baris"]
KOLOM_ACAK = ["pid", "blok", "pemicu_ke", "t_pemicu_s", "t_pemicu_mono", "mode", "kasus", "status", "t_acak_mono",
              "percobaan", "n_angka", "angka_diacak", "tata_sebelum", "tata_sesudah"]


class Log:
    def __init__(self, folder, pid, blok):
        os.makedirs(folder, exist_ok=True)
        self.dasar = os.path.join(folder, "%s_%s_%s" % (pid, blok, datetime.now().strftime("%Y%m%d-%H%M%S")))
        self.f_p = open(self.dasar + "_percobaan.csv", "w", newline="", buffering=1)
        self.f_k = open(self.dasar + "_klik.csv", "w", newline="", buffering=1)
        self.w_p = csv.DictWriter(self.f_p, KOLOM_PERCOBAAN)
        self.w_k = csv.DictWriter(self.f_k, KOLOM_KLIK)
        self.w_p.writeheader()
        self.w_k.writeheader()

    def percobaan(self, row):
        self.w_p.writerow(row)

    def klik(self, row):
        self.w_k.writerow(row)

    def acak(self, row):
        if not hasattr(self, "w_a"):
            self.f_a = open(self.dasar + "_acak.csv", "w", newline="", buffering=1)
            self.w_a = csv.DictWriter(self.f_a, KOLOM_ACAK)
            self.w_a.writeheader()
        self.w_a.writerow(row)

    def ringkasan(self, data):
        with open(self.dasar + "_ringkasan.json", "w") as f:
            json.dump(data, f, indent=1, ensure_ascii=False)

    def tutup(self):
        self.f_p.close()
        self.f_k.close()
        if hasattr(self, "f_a"):
            self.f_a.close()


def _jam():
    return time.time(), time.monotonic()


# ----------------------------------------------------------------------------- game
class ChimpGame(QWidget):
    def __init__(self, args, synth):
        super().__init__()
        self.a, self.synth = args, synth
        self.prototipe = args.mode == "prototipe"
        self.kolom, self.baris = args.kolom, args.baris
        self.font_judul = [args.font_judul, FONT_JUDUL, "Georgia"]
        self.font_teks = [args.font, FONT_TEKS, "Helvetica Neue", "Arial"]
        self.setWindowTitle("Tes Urutan Angka")
        self.setMinimumSize(760, 520)
        self.setCursor(Qt.PointingHandCursor)
        self.setFocusPolicy(Qt.StrongFocus)
        self.detak = QTimer(self)
        self.detak.timeout.connect(self._cek_waktu)
        self.detak.start(200)
        self.anim = QTimer(self)            # ~60 fps, hanya jalan selama ada konfeti atau goyangan
        self.anim.setInterval(16)
        self.anim.timeout.connect(self._langkah_anim)
        self.rng_anim = random.Random()     # terpisah dari self.rng agar --seed tetap memberi tata letak yang sama
        self.akhir_blok = QTimer(self)      # akhir blok tepat waktu; detak 200 ms hanya untuk tampilan sisa waktu
        self.akhir_blok.setSingleShot(True)
        self.akhir_blok.setTimerType(Qt.PreciseTimer)  # timer bawaan Qt boleh berbunyi sampai 5% lebih awal
        self.akhir_blok.timeout.connect(self._waktu_habis)
        self.konfeti, self.t_goyang, self.t_anim = [], None, time.monotonic()
        self._sesi_baru()

    # -- sesi dan tahap
    def _sesi_baru(self):
        self.seed = self.a.seed if self.a.seed is not None else int(time.time() * 1000) % 2**31
        self.rng = random.Random(self.seed)
        self.rng_acak = random.Random(self.seed + 7919)  # terpisah, supaya pengacakan tidak mengubah tata letak
        self.n_diacak, self.n_dibatalkan, self.tertunda, self.timer_acak = 0, 0, None, []
        self.log = Log(self.a.out, self.a.pid, self.a.blok)
        self.t_buka = _jam()
        self.t_mulai = self.t_akhir = None
        self.state, self.alasan = "awal", None
        self.n, self.skor = self._n_awal(), 0
        self.no_percobaan, self.n_berhasil = 0, 0
        self.rekap = {}  # {n: {hasil: jumlah}}
        self.tata, self.dibersihkan, self.salah_di = [], set(), None
        self.konfeti, self.t_goyang = [], None
        self.update()

    def _n_awal(self):
        return self.a.n_tetap if self.a.n_tetap else N_AWAL

    def _tahap_baru(self):
        self.konfeti, self.t_goyang = [], None  # papan baru tidak tertutup konfeti
        self.tata, self.tingkat = buat_tata_letak(self.n, self.rng, self.kolom, self.baris, self.a.jarak)
        self.dibersihkan, self.berikut, self.tertutup, self.salah_di = set(), 1, False, None
        self.no_percobaan += 1
        self.latihan = (not self.a.tanpa_latihan) and (not self.a.selalu_terlihat) and self.n_berhasil == 0
        self.t_acak, self.tata_asli = None, None
        self.t_tampil, self.t_klik1, self.no_klik = _jam(), None, 0
        self.state = "main"
        self.update()

    def _tutup_tahap(self, hasil):
        e, m = _jam()
        self.log.percobaan({
            "pid": self.a.pid, "blok": self.a.blok, "percobaan": self.no_percobaan, "n_angka": self.n,
            "latihan": int(self.latihan), "hasil": hasil, "klik_benar": self.berikut - 1,
            "t_tampil_epoch": "%.6f" % self.t_tampil[0], "t_tampil_mono": "%.6f" % self.t_tampil[1],
            "rt_klik1_s": "" if self.t_klik1 is None else "%.4f" % (self.t_klik1 - self.t_tampil[1]),
            "t_selesai_epoch": "%.6f" % e, "t_selesai_mono": "%.6f" % m,
            "durasi_s": "%.4f" % (m - self.t_tampil[1]), "tingkat_jarak": self.tingkat,
            "tata_letak": json.dumps([[a, c, r] for a, c, r in self.tata]),
            "diacak": int(self.t_acak is not None),
            "t_acak_mono": "" if self.t_acak is None else "%.6f" % self.t_acak[1],
            "tata_letak_asli": "" if self.tata_asli is None else json.dumps([[a, c, r] for a, c, r in self.tata_asli]),
        })
        r = self.rekap.setdefault(self.n, {})
        r[hasil] = r.get(hasil, 0) + 1
        self.hasil_terakhir = hasil
        if hasil == "berhasil":
            self.n_berhasil += 1
            self.skor = max(self.skor, self.n)
            if not self.a.n_tetap:
                self.n = min(self.n + 1, N_MAKS, self.kolom * self.baris)

    def _selesai(self, alasan):
        if self.state == "selesai":
            return
        if self.state == "main":
            self._tutup_tahap(alasan)
        self.state, self.alasan = "selesai", alasan
        self.t_akhir = _jam()
        self.akhir_blok.stop()
        for tm in self.timer_acak:
            tm.stop()
        if self.tertunda is not None:
            self._catat_acak(self.tertunda, "tidak_terjadi")
            self.tertunda = None
        hitung = {}
        for r in self.rekap.values():
            for h, j in r.items():
                hitung[h] = hitung.get(h, 0) + j
        self.log.ringkasan({
            "versi": VERSI, "pid": self.a.pid, "blok": self.a.blok, "mode": self.a.mode,
            "durasi_blok_s": self.a.durasi, "seed": self.seed, "grid": [self.kolom, self.baris], "n_awal": self._n_awal(),
            "n_tetap": self.a.n_tetap, "selalu_terlihat": self.a.selalu_terlihat, "n_berhasil": self.n_berhasil,
            "acak_detik": self.a.acak_detik, "acak_kontrol": self.a.acak_kontrol,
            "n_diacak": self.n_diacak, "n_dibatalkan": self.n_dibatalkan,
            "sel_px": self.a.sel, "rasio_kotak": self.a.kotak, "jarak": self.a.jarak, "font": self.a.font, "font_judul": self.a.font_judul,
            "latihan": not self.a.tanpa_latihan and not self.a.selalu_terlihat,
            "t_buka_epoch": self.t_buka[0], "t_buka_mono": self.t_buka[1],
            "t_mulai_epoch": self.t_mulai[0] if self.t_mulai else None,
            "t_mulai_mono": self.t_mulai[1] if self.t_mulai else None,
            "t_selesai_epoch": self.t_akhir[0], "t_selesai_mono": self.t_akhir[1],
            "alasan_selesai": alasan, "skor_tertinggi": self.skor, "target": self.a.target,
            "n_terakhir_dicoba": self.n, "jumlah_per_hasil": hitung,
            "per_n": {str(k): v for k, v in sorted(self.rekap.items())},
        })
        self.log.tutup()
        if alasan == "waktu_habis" and self.a.tutup_otomatis is not None:
            QTimer.singleShot(int(self.a.tutup_otomatis * 1000), self.close)  # dipakai mock_session.py
        self.update()

    # -- waktu
    def _sisa(self):
        if self.a.durasi <= 0 or self.t_mulai is None:
            return None
        return max(0.0, self.a.durasi - (time.monotonic() - self.t_mulai[1]))

    def _waktu_habis(self):
        if self.state in ("main", "ungkap", "hasil"):
            self._selesai("waktu_habis")

    def _cek_waktu(self):
        if self.state == "awal" and self.a.mulai_mono is not None:
            self.update()  # hitung mundur
        if self.state in ("main", "ungkap", "hasil"):
            s = self._sisa()
            if s is not None and s <= 0:
                self._selesai("waktu_habis")
            self.update()

    # -- geometri
    def _area(self):
        atas, bawah = 70, (76 if self.prototipe else 28)
        return QRectF(28, atas, self.width() - 56, self.height() - atas - bawah)

    def _kotak(self, c, r):
        a = self._area()
        cs = min(self.a.sel, a.width() / self.kolom, a.height() / self.baris)  # tetap, kecuali jendela terlalu kecil
        gx = a.x() + (a.width() - cs * self.kolom) / 2
        gy = a.y() + (a.height() - cs * self.baris) / 2
        s = cs * self.a.kotak
        return QRectF(gx + c * cs + (cs - s) / 2, gy + r * cs + (cs - s) / 2, s, s)

    def _tombol(self):
        """[(kunci, label, rect, utama)] untuk state sekarang."""
        w, h = self.width(), self.height()
        out = []
        if self.state == "awal" and self.a.mulai_mono is None:
            out.append(("mulai", "Mulai", QRectF(w / 2 - 90, h * 0.74, 180, 54), True))
        elif self.state == "hasil":
            out.append(("lanjut", "Lanjut", QRectF(w / 2 - 90, h * 0.60, 180, 54), True))
        elif self.state == "selesai" and self.prototipe:
            out.append(("lagi", "Main lagi", QRectF(w / 2 - 200, h * 0.72, 180, 54), True))
            out.append(("keluar", "Keluar", QRectF(w / 2 + 20, h * 0.72, 180, 54), False))
        if self.prototipe and self.state in ("main", "ungkap", "hasil"):
            y = h - 60
            out.append(("acak", "Acak ulang", QRectF(w - 340, y, 150, 42), False))
            out.append(("stop", "Stop", QRectF(w - 176, y, 150, 42), False))
        return out

    # -- input
    def mousePressEvent(self, ev):
        if ev.button() != Qt.LeftButton:
            return
        p = ev.position()
        for kunci, _l, rect, _u in self._tombol():
            if rect.contains(p):
                self._tekan(kunci)
                return
        if self.state == "main":
            self._klik_kotak(p)

    def keyPressEvent(self, ev):
        if ev.key() == Qt.Key_Escape:
            if self.state == "selesai":
                self.close()
            else:
                self._selesai("stop")

    def _tekan(self, kunci):
        if kunci == "mulai":
            if self.state != "awal":
                return
            self.t_mulai = _jam()
            if self.a.akhir_mono is not None:  # blok berakhir di jam yang ditentukan jadwal protokol
                self.a.durasi = max(0.001, self.a.akhir_mono - self.t_mulai[1])
            if self.a.durasi > 0:
                self.akhir_blok.start(int(self.a.durasi * 1000))
            for k, t in enumerate(self.a.acak_detik):   # pemicu chimp acak, relatif terhadap awal blok
                tm = QTimer(self)
                tm.setSingleShot(True)
                tm.setTimerType(Qt.PreciseTimer)
                tm.timeout.connect(lambda k=k: self._pemicu(k))
                tm.start(int(t * 1000))
                self.timer_acak.append(tm)
            self._tahap_baru()
        elif kunci == "lanjut":
            self._tahap_baru()
        elif kunci == "acak":
            if self.state == "main":
                self._tutup_tahap("acak_ulang")
            self._tahap_baru()
        elif kunci == "stop":
            self._selesai("stop")
        elif kunci == "lagi":
            self._sesi_baru()
        elif kunci == "keluar":
            self.close()

    def _klik_kotak(self, p):
        for angka, c, r in self.tata:
            if angka in self.dibersihkan or not self._kotak(c, r).contains(p):
                continue
            e, m = _jam()
            if self.t_klik1 is None:
                self.t_klik1 = m
            self.no_klik += 1
            benar = angka == self.berikut
            self.log.klik({
                "pid": self.a.pid, "blok": self.a.blok, "percobaan": self.no_percobaan, "n_angka": self.n,
                "klik_ke": self.no_klik, "angka_diharapkan": self.berikut, "angka_diklik": angka,
                "benar": int(benar), "t_epoch": "%.6f" % e, "t_mono": "%.6f" % m,
                "t_sejak_tampil_s": "%.4f" % (m - self.t_tampil[1]), "kol": c, "baris": r,
            })
            if benar:
                self.synth.mainkan(self.synth.nada[angka])
                self.dibersihkan.add(angka)
                if angka == 1 and not self.latihan and not self.a.selalu_terlihat:
                    self.tertutup = True
                    if self.tertunda is not None and self.n >= 3:
                        self._acak_sisa(self.tertunda)
                self.berikut += 1
                if self.berikut > self.n:
                    self._tutup_tahap("berhasil")
                    self.state = "hasil"
                    self._mulai_konfeti()
            else:
                self.synth.mainkan(self.synth.salah)
                self.salah_di = angka
                self._tutup_tahap("gagal")
                self.state = "ungkap"
                self._mulai_goyang()
                QTimer.singleShot(UNGKAP_MS, self._ke_hasil)
            self.update()
            return

    # -- chimp acak terjadwal
    def _pemicu(self, k):
        """Pemicu ke-k dari --acak-detik (lihat docstring modul untuk tiga kasus)."""
        if self.state == "selesai":
            return
        rec = {"pemicu_ke": k + 1, "t_pemicu_s": self.a.acak_detik[k], "t_pemicu_mono": time.monotonic()}
        sisa = self.n - (self.berikut - 1) if self.state == "main" else None
        if self.state == "main" and self.tertutup and sisa >= 2:
            rec["kasus"] = 2
        elif self.state == "main" and self.tertutup:
            rec["kasus"] = 3
        else:
            rec["kasus"] = 1   # belum klik angka 1, tahap latihan, atau di antara tahap
        if self.a.acak_kontrol:
            self._catat_acak(rec, "kontrol")
        elif self.tertunda is not None:
            self.n_dibatalkan += 1
            self._catat_acak(rec, "dibatalkan")
        elif rec["kasus"] == 2 and not self.latihan:
            self._acak_sisa(rec)
        else:
            self.tertunda = rec

    def _acak_sisa(self, rec):
        """Tukar kotak angka yang belum diklik (derangement: tidak ada yang tetap di kotaknya)."""
        sisa = [(a, c, r) for a, c, r in self.tata if a not in self.dibersihkan]
        pos = [(c, r) for _a, c, r in sisa]
        if len(pos) < 2:
            return
        for _ in range(1000):
            perm = pos[:]
            self.rng_acak.shuffle(perm)
            if all(p != q for p, q in zip(pos, perm)):
                break
        else:
            perm = pos[1:] + pos[:1]   # rotasi: selalu derangement
        sebelum = list(self.tata)
        baru = {a: cr for (a, _c, _r), cr in zip(sisa, perm)}
        self.tata = [(a, *baru[a]) if a in baru else (a, c, r) for a, c, r in self.tata]
        self.t_acak = self.t_acak or _jam()
        self.tata_asli = self.tata_asli or sebelum
        self.n_diacak += 1
        self.tertunda = None
        rec.update(t_acak_mono=time.monotonic(), angka_diacak=[a for a, _c, _r in sisa], tata_sebelum=sebelum,
                   tata_sesudah=list(self.tata))
        self._catat_acak(rec, "diacak")

    def _catat_acak(self, rec, status):
        self.log.acak({
            "pid": self.a.pid, "blok": self.a.blok, "pemicu_ke": rec["pemicu_ke"], "t_pemicu_s": rec["t_pemicu_s"],
            "t_pemicu_mono": "%.6f" % rec["t_pemicu_mono"], "mode": "kontrol" if self.a.acak_kontrol else "acak",
            "kasus": rec.get("kasus", ""), "status": status,
            "t_acak_mono": "%.6f" % rec["t_acak_mono"] if "t_acak_mono" in rec else "",
            "percobaan": self.no_percobaan, "n_angka": self.n,
            "angka_diacak": json.dumps(rec.get("angka_diacak", [])),
            "tata_sebelum": json.dumps([list(t) for t in rec.get("tata_sebelum", [])]),
            "tata_sesudah": json.dumps([list(t) for t in rec.get("tata_sesudah", [])]),
        })

    def _ke_hasil(self):
        if self.state == "ungkap":
            self.state = "hasil"
            self.update()

    # -- animasi: konfeti (berhasil) dan layar bergoyang (gagal)
    def _mulai_konfeti(self):
        w, h, sk = self.width(), self.height(), self.height() / 720
        r = self.rng_anim
        self.konfeti = []
        for _ in range(KONFETI_N):
            sudut = r.uniform(-math.pi * 0.95, -math.pi * 0.05)  # ke atas (sumbu y layar mengarah ke bawah)
            laju = r.uniform(500, 1500) * sk
            self.konfeti.append({
                "x": w / 2 + r.uniform(-30, 30) * sk, "y": h * 0.34,
                "vx": math.cos(sudut) * laju, "vy": math.sin(sudut) * laju,
                "rot": r.uniform(0, 360), "vrot": r.uniform(-600, 600),
                "balik": r.uniform(0, 2 * math.pi), "vbalik": r.uniform(6, 14),
                "lebar": r.uniform(7, 12) * sk, "tinggi": r.uniform(11, 19) * sk,
                "umur": r.uniform(1.8, 2.6), "warna": r.choice(KONFETI_WARNA), "bulat": r.random() < 0.2,
            })
        self._jalankan_anim()

    def _mulai_goyang(self):
        self.t_goyang = time.monotonic()
        self._jalankan_anim()

    def _jalankan_anim(self):
        self.t_anim = time.monotonic()
        if not self.anim.isActive():
            self.anim.start()

    def _geser_goyang(self):
        if self.t_goyang is None:
            return 0.0
        t = time.monotonic() - self.t_goyang
        if t >= GOYANG_S:
            return 0.0
        amp = GOYANG_PX * self.height() / 720 * (1 - t / GOYANG_S) ** 2
        return amp * math.sin(2 * math.pi * GOYANG_HZ * t)

    def _langkah_anim(self):
        now = time.monotonic()
        dt, self.t_anim = min(now - self.t_anim, 0.05), now
        sk = self.height() / 720
        gravitasi, hambat = 1300 * sk, 2.6  # hambatan udara: konfeti melayang, tidak jatuh seperti batu
        hidup = []
        for p in self.konfeti:
            p["umur"] -= dt
            if p["umur"] <= 0 or p["y"] > self.height() + 40:
                continue
            p["vx"] += (-hambat * p["vx"] + 40 * sk * math.sin(p["balik"])) * dt
            p["vy"] += (gravitasi - hambat * p["vy"]) * dt
            p["x"] += p["vx"] * dt
            p["y"] += p["vy"] * dt
            p["rot"] += p["vrot"] * dt
            p["balik"] += p["vbalik"] * dt
            hidup.append(p)
        self.konfeti = hidup
        if self.t_goyang is not None and now - self.t_goyang >= GOYANG_S:
            self.t_goyang = None
        if not self.konfeti and self.t_goyang is None:
            self.anim.stop()
        self.update()

    def _gambar_konfeti(self, g):
        g.setPen(Qt.NoPen)
        for p in self.konfeti:
            c = QColor(p["warna"])
            c.setAlphaF(min(1.0, p["umur"] / 0.5))  # memudar di 0,5 detik terakhir
            g.save()
            g.translate(p["x"], p["y"])
            g.rotate(p["rot"])
            g.scale(0.25 + 0.75 * abs(math.cos(p["balik"])), 1.0)  # kesan kertas berputar
            g.setBrush(c)
            if p["bulat"]:
                g.drawEllipse(QRectF(-p["lebar"] / 2, -p["lebar"] / 2, p["lebar"], p["lebar"]))
            else:
                g.drawRect(QRectF(-p["lebar"] / 2, -p["tinggi"] / 2, p["lebar"], p["tinggi"]))
            g.restore()

    # -- gambar
    def _font(self, keluarga, px, tebal=QFont.DemiBold):
        f = QFont()
        f.setFamilies(keluarga)
        f.setPixelSize(max(8, int(px)))
        f.setWeight(tebal)
        return f

    def paintEvent(self, _ev):
        g = QPainter(self)
        g.setRenderHint(QPainter.Antialiasing)
        g.setRenderHint(QPainter.TextAntialiasing)
        g.fillRect(self.rect(), LATAR)
        w, h = self.width(), self.height()
        geser = self._geser_goyang()
        if geser:
            g.translate(geser, 0)  # seluruh isi layar ikut bergoyang
        if self.state == "awal":
            self._gambar_awal(g, w, h)
        elif self.state == "selesai":
            self._gambar_selesai(g, w, h)
        else:
            self._gambar_bar(g, w)
            if self.state in ("main", "ungkap"):
                self._gambar_kotak(g)
            else:
                self._gambar_hasil(g, w, h)
        for _k, label, rect, utama in self._tombol():
            self._gambar_tombol(g, label, rect, utama)
        if geser:
            g.translate(-geser, 0)
        if self.konfeti:
            self._gambar_konfeti(g)
        g.end()

    def _teks(self, g, rect, teks, font, warna=OBJEK, flag=Qt.AlignCenter):
        g.setFont(font)
        g.setPen(warna)
        g.drawText(rect, flag, teks)

    def _gambar_tombol(self, g, label, rect, utama):
        rad = rect.height() / 2
        if utama:
            g.setPen(Qt.NoPen)
            g.setBrush(OBJEK)
            g.drawRoundedRect(rect, rad, rad)
            self._teks(g, rect, label, self._font(self.font_teks, 19), LATAR)
        else:
            g.setPen(QPen(OBJEK, 2))
            g.setBrush(LATAR)
            g.drawRoundedRect(rect.adjusted(1, 1, -1, -1), rad, rad)
            self._teks(g, rect, label, self._font(self.font_teks, 16), OBJEK)

    def _gambar_bar(self, g, w):
        f = self._font(self.font_teks, 19)
        self._teks(g, QRectF(32, 18, 300, 36), "Angka: %d" % self.n, f, OBJEK, Qt.AlignLeft | Qt.AlignVCenter)
        tengah = "Tahap berhasil: %d" % self.n_berhasil if self.a.n_tetap else "Skor tertinggi: %d" % self.skor
        if self.a.target is not None:
            tengah += "   ·   Target: %d" % self.a.target
        self._teks(g, QRectF(w / 2 - 260, 18, 520, 36), tengah, f)
        s = self._sisa()
        if s is not None:
            self._teks(g, QRectF(w - 332, 18, 300, 36), "Sisa %d:%02d" % (int(s) // 60, int(s) % 60), f,
                       OBJEK, Qt.AlignRight | Qt.AlignVCenter)
        g.setPen(QPen(OBJEK_PUCAT, 2))
        g.drawLine(QPointF(28, 62), QPointF(w - 28, 62))

    def _gambar_kotak(self, g):
        ungkap = self.state == "ungkap"
        for angka, c, r in self.tata:
            if angka in self.dibersihkan:
                continue
            rect = self._kotak(c, r)
            rad = rect.width() * 0.16
            font = self._font(self.font_teks, rect.height() * 0.46, QFont.Bold)
            if ungkap and angka == self.salah_di:
                g.setPen(Qt.NoPen)
                g.setBrush(OBJEK_TUA)
                g.drawRoundedRect(rect, rad, rad)
                self._teks(g, rect, "×", self._font(self.font_teks, rect.height() * 0.7, QFont.Bold), LATAR)
            elif self.tertutup and not ungkap:
                g.setPen(Qt.NoPen)
                g.setBrush(OBJEK)
                g.drawRoundedRect(rect, rad, rad)
            else:
                g.setPen(QPen(OBJEK, 3))
                g.setBrush(LATAR)
                g.drawRoundedRect(rect.adjusted(1.5, 1.5, -1.5, -1.5), rad, rad)
                self._teks(g, rect, str(angka), font, OBJEK)
                if ungkap and angka == self.berikut:  # kotak yang seharusnya diklik
                    g.setPen(QPen(OBJEK_TUA, 3))
                    g.setBrush(Qt.NoBrush)
                    g.drawRoundedRect(rect.adjusted(-7, -7, 7, 7), rad + 5, rad + 5)

    def _gambar_hasil(self, g, w, h):
        berhasil = self.hasil_terakhir == "berhasil"
        self._teks(g, QRectF(0, h * 0.26, w, 80), "Benar" if berhasil else "Salah",
                   self._font(self.font_judul, 64, QFont.Bold))
        if self.a.n_tetap:
            lanjut = "Berikutnya: %d angka, posisi baru" % self.n
        else:
            lanjut = ("Berikutnya: %d angka" if berhasil else "Coba lagi: %d angka") % self.n
        self._teks(g, QRectF(0, h * 0.26 + 86, w, 40), lanjut, self._font(self.font_teks, 24))

    def _gambar_awal(self, g, w, h):
        self._teks(g, QRectF(0, h * 0.10, w, 80), "Tes Urutan Angka", self._font(self.font_judul, 54, QFont.Bold))
        baris = ["Kotak bernomor akan muncul di layar.",
                 "Klik kotak sesuai urutan angka: 1, 2, 3, dan seterusnya."]
        if self.a.selalu_terlihat:
            baris.append("Angka tetap terlihat. Tidak perlu mengingat.")
        else:
            baris.append("Setelah angka 1 diklik, angka lainnya tertutup. Ingat posisinya.")
        if self.a.n_tetap:
            baris.append("Jumlah angka selalu %d. Setiap tahap memakai posisi baru." % self.a.n_tetap)
            baris.append("Selesaikan tahap sebanyak mungkin.")
        else:
            baris.append("Benar: jumlah angka bertambah satu. Salah: ulangi dengan jumlah angka yang sama.")
            baris.append("Kumpulkan skor setinggi mungkin.")
        if not self.a.tanpa_latihan and not self.a.selalu_terlihat:
            baris.append("Tahap pertama adalah latihan: angka tetap terlihat.")
        if self.a.target is not None:
            baris.append("Target: kalahkan skor %d." % self.a.target)
        f = self._font(self.font_teks, 20, QFont.Medium)
        y = h * 0.30
        for b in baris:
            self._teks(g, QRectF(40, y, w - 80, 34), b, f)
            y += 38
        if self.a.mulai_mono is not None:
            sisa = self.a.mulai_mono - time.monotonic()
            teks = "Mulai dalam %d" % math.ceil(sisa) if sisa <= 10 else "Dengarkan arahan. Tes mulai sendiri."
            self._teks(g, QRectF(0, h * 0.76, w, 50), teks, self._font(self.font_judul, 30, QFont.Bold))

    def _gambar_selesai(self, g, w, h):
        judul = "Waktu habis" if self.alasan == "waktu_habis" else "Selesai"
        self._teks(g, QRectF(0, h * 0.16, w, 80), judul, self._font(self.font_judul, 58, QFont.Bold))
        if not self.a.n_tetap:
            self._teks(g, QRectF(0, h * 0.16 + 96, w, 50), "Skor tertinggi: %d angka" % self.skor,
                       self._font(self.font_teks, 30))
        coba = sum(v for r in self.rekap.values() for k, v in r.items() if k in ("berhasil", "gagal"))
        self._teks(g, QRectF(0, h * 0.16 + 150, w, 36), "Berhasil %d dari %d tahap" % (self.n_berhasil, coba),
                   self._font(self.font_teks, 20, QFont.Medium))
        if self.prototipe:
            self._teks(g, QRectF(40, h - 64, w - 80, 30), "Log: " + self.log.dasar + "_*",
                       self._font(self.font_teks, 13, QFont.Normal), OBJEK_TUA)
        else:
            self._teks(g, QRectF(0, h * 0.70, w, 40), "Silakan tunggu instruksi peneliti.",
                       self._font(self.font_teks, 22, QFont.Medium))

    def closeEvent(self, ev):
        self.anim.stop()
        self._selesai("jendela_ditutup")
        ev.accept()


def argumen(argv=None):
    p = argparse.ArgumentParser(description="Tes urutan angka (prototipe protokol stres baru)")
    p.add_argument("--pid", default="TEST", help="ID peserta, mis. P05")
    p.add_argument("--blok", default="prototipe", help="label blok, mis. I atau II")
    p.add_argument("--mode", choices=("prototipe", "uji"), default="prototipe")
    p.add_argument("--durasi", type=float, default=None,
                   help="lama blok dalam detik sejak Mulai; 0 = tanpa batas (bawaan: prototipe 0, uji 300)")
    p.add_argument("--tanpa-latihan", action="store_true", help="angka langsung tertutup sejak tahap pertama")
    p.add_argument("--langsung", action="store_true", help="lewati layar awal; waktu blok mulai saat jendela muncul")
    p.add_argument("--tutup-otomatis", type=float, default=None, metavar="DETIK",
                   help="tutup jendela sekian detik setelah waktu habis")
    p.add_argument("--target", type=int, default=None, help="skor target yang ditampilkan di bar atas")
    p.add_argument("--n-tetap", type=int, default=None, metavar="N",
                   help="jumlah angka tetap N; berhasil tidak menambah angka (blok 'mudah' C8-L)")
    p.add_argument("--selalu-terlihat", action="store_true",
                   help="angka tidak pernah ditutup (blok 'motorik' C8-L: gerak sama, tanpa mengingat)")
    p.add_argument("--acak-detik", default="", metavar="T1,T2,..",
                   help="chimp acak: detik sejak blok mulai saat satu pengacakan dipicu, mis. 30,70,210,240,260,280")
    p.add_argument("--acak-kontrol", action="store_true",
                   help="detik --acak-detik hanya dicatat sebagai marker kontrol, tanpa mengacak")
    p.add_argument("--mulai-mono", type=float, default=None, metavar="T",
                   help="mulai sendiri saat time.monotonic() = T (dari jadwal protokol); tanpa tombol Mulai")
    p.add_argument("--akhir-mono", type=float, default=None, metavar="T",
                   help="blok berakhir saat time.monotonic() = T; menggantikan --durasi")
    p.add_argument("--tanpa-suara", action="store_true")
    p.add_argument("--layar-penuh", action="store_true")
    p.add_argument("--ukuran", default="1100x720", help="ukuran jendela LxT")
    p.add_argument("--grid", default="%dx%d" % (KOLOM, BARIS), help="jumlah kolom x baris grid")
    p.add_argument("--sel", type=float, default=SEL_PX, help="sisi sel papan dalam piksel (bawaan %d)" % SEL_PX)
    p.add_argument("--jarak", choices=TINGKAT_JARAK, default=JARAK,
                   help="renggang: kotak tidak bersentuhan sama sekali; sudut (bawaan): boleh bersebelahan diagonal; "
                        "bebas: asal sel berbeda")
    p.add_argument("--kotak", type=float, default=RASIO_KOTAK,
                   help="sisi kotak dibanding sisi sel, 0.5-0.95 (bawaan %.2f)" % RASIO_KOTAK)
    p.add_argument("--font", default=FONT_TEKS, help="font angka dan teks (bawaan %s)" % FONT_TEKS)
    p.add_argument("--font-judul", default=FONT_JUDUL, help="font judul (bawaan %s)" % FONT_JUDUL)
    p.add_argument("--seed", type=int, default=None, help="untuk tata letak yang bisa diulang")
    p.add_argument("--out", default=os.path.join(HERE, "log"), help="folder log")
    a = p.parse_args(argv)
    if a.durasi is None:
        a.durasi = 300.0 if a.mode == "uji" else 0.0
    a.kolom, a.baris = (int(x) for x in a.grid.lower().split("x"))
    if not 0.5 <= a.kotak <= 0.95:
        p.error("--kotak harus di antara 0.5 dan 0.95")
    try:
        a.acak_detik = [float(x) for x in a.acak_detik.split(",") if x.strip()]
    except ValueError:
        p.error("--acak-detik harus berupa angka dipisah koma")
    if any(t <= 0 for t in a.acak_detik) or a.acak_detik != sorted(a.acak_detik):
        p.error("--acak-detik harus positif dan berurutan naik")
    if a.acak_kontrol and not a.acak_detik:
        p.error("--acak-kontrol butuh --acak-detik")
    if a.n_tetap is not None and not 1 <= a.n_tetap <= min(N_MAKS, a.kolom * a.baris):
        p.error("--n-tetap harus di antara 1 dan %d" % min(N_MAKS, a.kolom * a.baris))
    return a


def main(argv=None):
    a = argumen(argv)
    app = QApplication.instance() or QApplication(sys.argv)
    synth = Synth(aktif=not a.tanpa_suara)
    game = ChimpGame(a, synth)
    lebar, tinggi = (int(x) for x in a.ukuran.lower().split("x"))
    game.resize(lebar, tinggi)
    if a.layar_penuh:
        game.showFullScreen()
    else:
        game.show()
    game.raise_()
    game.activateWindow()
    if a.langsung:
        game._tekan("mulai")
    elif a.mulai_mono is not None:
        tunggu = a.mulai_mono - time.monotonic()
        if tunggu <= 0:  # jendela terlambat terbuka: langsung mulai
            game._tekan("mulai")
        else:
            game.mulai_blok = QTimer(game)
            game.mulai_blok.setSingleShot(True)
            game.mulai_blok.setTimerType(Qt.PreciseTimer)
            game.mulai_blok.timeout.connect(lambda: game._tekan("mulai"))
            game.mulai_blok.start(int(tunggu * 1000))
    kode = app.exec()
    synth.tutup()
    print("Log:", game.log.dasar + "_*")
    return kode


if __name__ == "__main__":
    sys.exit(main())
