# Evaluasi Laju Detak Jantung Real-Time dari Radar Gelombang Milimeter untuk Membedakan Saat Mengerjakan Tugas Komputer dan Saat Istirahat

Kode skripsi Phasya Vigo Khalil Nugroho, Program Studi Teknik Komputer, Fakultas Ilmu Komputer, Universitas Brawijaya (2026).

Penelitian ini menjawab tiga pertanyaan:
1. Seberapa akurat HR yang diestimasi dari modul radar 60 GHz Seeed MR60BHA2 (chip ADT6101P) dibandingkan dengan HR dari ECG (Polar H10), bila HR dihitung secara *offline* dan secara *real-time*?
2. Seberapa baik aturan ambang dan *machine learning* membedakan saat mengerjakan tugas dan saat istirahat dari HR radar *real-time*?
3. Algoritma dan panjang *window* mana yang paling sesuai?

Data direkam dari sepuluh peserta (P01–P10) yang menjalani protokol C8M, yaitu blok *baseline*, tugas motorik, dua tugas mengingat urutan angka (chimp1 dan chimp2), dan pemulihan.

## Tautan

| Isi | Tempat |
|---|---|
| Dataset yang dipakai skripsi (P01–P10, satu folder per peserta) | [Kaggle: mr60bha2-hr-tugas-istirahat](https://www.kaggle.com/datasets/phasyavigo/mr60bha2-hr-tugas-istirahat) |
| Notebook analisis, dari data mentah sampai angka Bab 4 | [Kaggle: notebook-mr60bha2-hr-tugas-istirahat](https://www.kaggle.com/code/phasyavigo/notebook-mr60bha2-hr-tugas-istirahat) |
| Data lengkap studi (pilot, cohort lain, rekaman ulang) | Tersedia atas permintaan kepada penulis |

## Hasil utama

| Rumusan masalah | Hasil |
|---|---|
| RM1: akurasi HR radar | MAE tingkat sampel 3,39 bpm (*offline*), 3,73 bpm (*real-time* terhadap HR ECG di pusat *window*), dan 5,18 bpm (*real-time* terhadap HR ECG saat nilai tersedia). Keterlambatan HR *real-time* 16,5 s. Kriteria MAE ≤ 5 bpm terpenuhi, juga pada P05–P10 yang tidak dipakai untuk menyetel parameter (3,87 dan 4,01 bpm). |
| RM2: tugas vs istirahat | BA LOSO keenam kandidat 0,56–0,64. Tidak ada kandidat *machine learning* yang berbeda signifikan dari aturan A (ΔIBI < 0). Fitur yang sama dari HR ECG memberi BA pada kisaran yang sama, sedangkan kontrol urutan blok (waktu saja) memperoleh 0,72–0,74. |
| RM3: algoritma terpilih | Regresi logistik ΔIBI, *window* 60 s, setara dengan aturan **tugas jika ΔIBI < −11,9 ms**. BA 0,59 (p = 0,066 terhadap 0,5), keterlambatan keputusan ±46,5 s. |

Semua angka Bab 4 ada di [hasil/angka_bab4.json](hasil/angka_bab4.json). Tabelnya ada di [hasil/tabel/](hasil/tabel/), dan gambarnya di [hasil/gambar/](hasil/gambar/).

## Struktur

```
analisis/      notebook analisis dan pembuatnya (alur Bab 3, angka Bab 4)
hasil/         angka Bab 4 (JSON), Tabel 4.1–4.6 (CSV), Gambar 4.1–4.4, model akhir, log run penuh di Kaggle
perekaman/     perangkat lunak perekaman: jadwal protokol, perekam radar + H10, permainan tugas
firmware/      firmware XIAO ESP32-C6 (penerus frame radar) dan patch baud 460800 aplikasi radar
docs/          format data, protokol C8M, perangkat dan penempatannya
```

## Menjalankan ulang analisis

**Di Kaggle (paling mudah).** Buka notebook, pilih *Copy & Edit*, lalu *Run All*.
- Mode bawaan `HITUNG_ULANG = True` menghitung semua HR radar dari data mentah, sekitar 25–35 menit dengan 4 CPU.
- `HITUNG_ULANG = False` membaca HR yang sudah dihitung dari folder `olahan/` dan selesai dalam beberapa detik.
- Di akhir notebook, 342 angka dicocokkan dengan Bab 4. Log run penuhnya ada di [hasil/log_kaggle_run_penuh.txt](hasil/log_kaggle_run_penuh.txt).

**Di komputer sendiri.**
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
kaggle datasets download -d phasyavigo/mr60bha2-hr-tugas-istirahat --unzip -p data
RADAR_DATA=$PWD/data UJI_LOKAL=1 .venv/bin/jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 analisis/mr60bha2-hr-tugas-istirahat.ipynb --output run_cepat.ipynb
RADAR_DATA=$PWD/data .venv/bin/jupyter nbconvert --to notebook --execute --ExecutePreprocessor.timeout=-1 analisis/mr60bha2-hr-tugas-istirahat.ipynb --output run_penuh.ipynb
```
- Perintah ketiga adalah uji cepat (±1 menit): hanya P05 yang dihitung ulang, dan peserta lain dibaca dari `olahan/`.
- Perintah keempat menghitung semua peserta dari data mentah.
- Hasilnya tersimpan di `analisis/run_*.ipynb`.
- Notebook juga dapat dibuka langsung di Jupyter atau VS Code, asalkan variabel lingkungan `RADAR_DATA` berisi folder dataset.

**Tabel dan gambar Bab 4.**
```bash
.venv/bin/python hasil/buat_tabel.py
.venv/bin/python hasil/buat_gambar.py
```

## Peta skripsi ke kode

| Subbab | Isi | Tempat |
|---|---|---|
| 3.3, 3.4.2 | Peralatan dan penempatan perangkat | [docs/PERANGKAT.md](docs/PERANGKAT.md), [firmware/](firmware/) |
| 3.4.3 | Protokol C8M dan tugas | [docs/PROTOKOL_C8M.md](docs/PROTOKOL_C8M.md), [perekaman/protocols.py](perekaman/protocols.py), [perekaman/chimp_game.py](perekaman/chimp_game.py) |
| 3.5 | Akuisisi, sinkronisasi, dan QC | [perekaman/run_session.py](perekaman/run_session.py), notebook Bagian 2 dan 5 |
| 3.6 | Estimasi HR radar (*offline*, *real-time*) dan HR ECG | notebook Bagian 3 dan 4 |
| 3.7 | *Window*, *baseline*, fitur ΔIBI, label | notebook Bagian 8 |
| 3.8, 3.9 | Kandidat algoritma, LOSO, uji *sign-flip* | notebook Bagian 9 |
| 3.10 | Kriteria keberhasilan | notebook Bagian 11 |
| 4.1–4.5 | Tabel 4.1–4.6, Gambar 4.1–4.4 | notebook Bagian 5–10, [hasil/](hasil/) |

## Merekam ulang

Perekaman membutuhkan kit Seeed MR60BHA2 dengan XIAO ESP32-C6 dan sabuk Polar H10.
1. Patch aplikasi radar ke 460800 baud, lalu flash firmware ESP32 ([firmware/README.md](firmware/README.md)).
2. Pasang dependensi perekaman: `pip install -r perekaman/requirements.txt`.
3. Salin `perekaman/participants.example.csv` menjadi `perekaman/participants.csv`, lalu isi ID samaran peserta dan `consent`.
4. Jalankan dari root repo:
   ```bash
   .venv/bin/python firmware/check_radar.py --collection
   .venv/bin/python perekaman/run_session.py --participant P01 --condition C8M_motorik_awal --h10 <ID H10>
   ```

Data tersimpan di `perekaman/data/<ID>/`. `protocols.py` juga memuat protokol lain yang dicoba selama studi; skripsi hanya memakai `C8M_motorik_awal` dan `C8M_motorik_akhir`.

## Lisensi dan sitasi

- Kode dilisensikan dengan MIT ([LICENSE](LICENSE)).
- Dataset dilisensikan dengan CC BY-NC-SA 4.0.
- Patch baud radar mengikuti [akkauppi/mr60bha2-internals](https://github.com/akkauppi/mr60bha2-internals) (MIT).
- Cara mengutip ada di [CITATION.cff](CITATION.cff).
