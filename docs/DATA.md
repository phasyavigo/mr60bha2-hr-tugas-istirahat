# MR60BHA2 dan ECG: tugas komputer vs istirahat

Dataset ini berisi data skripsi *Evaluasi Laju Detak Jantung Real-Time dari Radar Gelombang Milimeter untuk Membedakan Saat Mengerjakan Tugas Komputer dan Saat Istirahat* (Phasya Vigo Khalil Nugroho, Teknik Komputer, FILKOM Universitas Brawijaya, 2026).

Isinya hanya data yang dipakai di skripsi, yaitu sepuluh peserta (P01–P10) dengan satu sesi utama protokol C8M per peserta. Setiap sesi direkam dengan dua alat secara bersamaan:
- **Radar:** kit Seeed Studio MR60BHA2 (60 GHz) dalam mode *collection*, diletakkan 40 cm di depan dada.
- **ECG:** sabuk dada Polar H10 (130 Hz), sebagai acuan.

## Struktur

```
README.md
peserta.csv                 satu baris per peserta: varian protokol, nama sesi asli, durasi, status QC
window_60s.csv              window klasifikasi 60 s: fitur ΔIBI, tren IBI, dan label (tugas/istirahat)
window_120s.csv             sama, window 120 s
gambar/                     cara data direkam: perangkat, penempatan, protokol, tampilan tugas, alur estimasi HR
P01/
  mentah/                   file asli dari perangkat lunak perekaman
    radar_raw.csv           semua frame UART radar (hex), termasuk frame collection 0x0A32 (kanal A) dan 0x0A34 (kanal C)
    h10_ecg.csv             sampel ECG Polar H10 (µV) per frame PMD
    h10_rr.csv              interval RR yang dikirim Polar H10 (dipakai untuk QC)
    radar_vitals.csv        keluaran vital bawaan modul (dipakai untuk QC)
    events.csv              penanda awal dan akhir setiap blok protokol
    meta.json               waktu awal sesi (start_host_t), jarak radar, varian protokol
  olahan/                   hasil olahan, semua waktu dalam detik sejak awal sesi
    blok.csv                nama blok, waktu mulai, waktu selesai
    radar_doppler0.csv      kolom Doppler nol, baris jarak 8–15, kanal A dan C (16 sel kompleks, re/im) per pasang frame
    ecg_rpeak.csv           waktu puncak R ECG (Pan–Tompkins)
    hr_radar_offline.csv    HR radar mode offline, setiap 0,5 s (waktu = pusat window spektrum)
    hr_radar_realtime.csv   HR radar mode real-time, setiap 0,5 s (waktu = saat nilai tersedia)
P02/ … P10/                 sama
```

## Protokol C8M

| Blok | Durasi | Kegiatan | Label |
|---|---|---|---|
| adaptasi | 180 s | duduk diam | tidak dipakai |
| baseline | 300 s | duduk diam, acuan HR pribadi | acuan ΔIBI |
| motorik | 180 s | permainan dengan angka selalu terlihat | tugas |
| jeda | 120 s | duduk diam | tidak dipakai |
| chimp1 | 300 s | tes urutan angka (memori kerja) | tugas |
| jeda | 120 s | duduk diam | tidak dipakai |
| chimp2 | 300 s | tes urutan angka, target mengalahkan skor chimp1 | tugas |
| pemulihan | 360 s | duduk diam setelah tugas | istirahat |

Varian `motorik_awal` (P01, P03, P04, P05, P07, P09) menempatkan motorik setelah baseline. Varian `motorik_akhir` (P02, P06, P08, P10) menempatkannya setelah pemulihan. Setiap blok tugas didahului blok `arahan_*` selama 15–30 s.

## Cara data direkam

- **Perangkat** (`gambar/sistem_perekaman.png`):
  - Radar MR60BHA2 (chip ADT6101P) mengirim *frame* lewat UART 460800 baud ke XIAO ESP32-C6, lalu diteruskan ke laptop lewat USB.
  - Polar H10 mengirim ECG ke laptop lewat BLE.
  - Semua data dicatat pada jam laptop yang sama.
- **Penempatan** (`gambar/penempatan_perangkat.png`):
  - Peserta duduk menghadap meja, dan radar menghadap dada pada jarak 40 cm (a). Jaraknya juga diperiksa dari keluaran jarak modul (b).
  - *Mouse* hanya digerakkan di belakang garis batas yang sejajar dengan muka radar, sehingga tangan berada di luar sudut pancaran (c).
  - Lengan bertumpu di meja, jadi gerak hanya di pergelangan dan jari (d).
  - Wajah dan layar terminal pada foto sudah diburamkan.
- **Protokol** (`gambar/protokol_c8m.png`): urutan blok kedua varian. Pergantian blok, aba-aba suara, dan jendela tugas berjalan otomatis.
- **Tugas** (`gambar/tampilan_tugas.png`): (a) arahan sebelum chimp1; (b) kotak tertutup setelah angka 1 diklik; (c) arahan chimp2 dengan target skor.
- **Olahan HR** (`gambar/alur_estimasi_hr.png`): alur yang menghasilkan `hr_radar_offline.csv` dan `hr_radar_realtime.csv`.

## Cara membaca

```python
import pandas as pd
blok = pd.read_csv("P05/olahan/blok.csv")
hr_rt = pd.read_csv("P05/olahan/hr_radar_realtime.csv")
w60 = pd.read_csv("window_60s.csv")
w60 = w60[w60.label.notna()]           # 300 window berlabel: 200 tugas, 100 istirahat
```

- `radar_doppler0.csv` cukup untuk mengulang estimasi HR radar tanpa membaca hex di `radar_raw.csv`. Nilai kompleks sel ke-k adalah `A08_re + 1j*A08_im` dan seterusnya, dan laju sampelnya sekitar 14,1 pasang per detik.
- Untuk menyelaraskan waktu dari file mentah, kurangi `host_t` dengan `start_host_t` di `meta.json`. `host_t` adalah jam monotonic laptop, bukan jam dinding.
- Notebook Kaggle *notebook-mr60bha2-hr-tugas-istirahat* menjalankan seluruh alur skripsi dari folder `mentah/` dan mencocokkan hasilnya dengan angka Bab 4. Kodenya ada di repositori GitHub *mr60bha2-hr-tugas-istirahat* (folder `analisis/`).

## Catatan

- Peserta diidentifikasi dengan kode samaran. Dataset ini tidak memuat usia, jenis kelamin, atau data pribadi lain.
- P10 ditandai pada QC karena 5,2 s data radar hilang di blok baseline (batas 5,0 s), tetapi tetap dipakai sesuai keputusan sebelum analisis klasifikasi.
- Parameter estimasi HR dikembangkan dengan data P01–P04, sehingga P05–P10 adalah data yang tidak dipakai untuk menyetel parameter.
- Data lengkap penelitian (cohort lain, rekaman ulang, dan log permainan) disimpan terpisah dan tidak termasuk dalam dataset ini.
