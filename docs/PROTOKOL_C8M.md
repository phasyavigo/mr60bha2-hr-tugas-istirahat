# Protokol C8M

Protokol perekaman skripsi (Subbab 3.4.3). Jadwal blok, aba-aba suara, serta pembukaan dan penutupan jendela tugas dijalankan otomatis oleh `perekaman/run_session.py`, sehingga operator tidak perlu menyentuh laptop selama perekaman.

![Urutan blok protokol C8M pada kedua varian](gambar/protokol_c8m.png)

| Blok | Durasi | Kegiatan | Label klasifikasi |
|---|---|---|---|
| adaptasi | 180 s | Duduk diam dan bernapas biasa | tidak dipakai |
| *baseline* | 300 s | Duduk diam; acuan HR pribadi | acuan ΔIBI |
| motorik | 180 s | Permainan yang sama dengan tugas, tetapi angka selalu terlihat | tugas |
| jeda | 120 s | Duduk diam setelah motorik (varian 1) atau di akhir sesi (varian 2) | tidak dipakai |
| chimp1 | 300 s | Tes urutan angka; tahap pertama berupa latihan | tugas |
| jeda | 120 s | Duduk diam; skor chimp1 dibacakan | tidak dipakai |
| chimp2 | 300 s | Tes urutan angka dengan target mengalahkan skor chimp1 | tugas |
| pemulihan | 360 s | Duduk diam setelah tugas | istirahat |

Ada dua varian yang hanya berbeda pada posisi blok motorik:
- **Varian 1, `C8M_motorik_awal`** (P01, P03, P04, P05, P07, P09): motorik setelah *baseline*.
- **Varian 2, `C8M_motorik_akhir`** (P02, P06, P08, P10): motorik setelah pemulihan.

Pemulihan selalu tepat setelah chimp2. Setiap blok tugas didahului blok `arahan_*` selama 15–30 detik yang berisi aturan main.

## Tugas

![Tampilan tugas: (a) arahan sebelum chimp1; (b) kotak tertutup setelah angka 1 diklik; (c) arahan chimp2 dengan target skor](gambar/tampilan_tugas.png)

Tugasnya adalah tes urutan angka (`perekaman/chimp_game.py`):
- Pada setiap tahap, kotak bernomor muncul acak pada papan 8 × 5 sel. Peserta mengklik kotak sesuai urutan angka.
- Setelah angka 1 diklik, angka lainnya ditutup, jadi peserta harus mengingat posisinya.
- Permainan dimulai dengan empat angka. Jumlah angka bertambah satu setiap tahap berhasil. Bila salah klik, tahap diulang dengan jumlah angka yang sama pada posisi baru.
- Pada blok motorik, angka tidak pernah ditutup. Gerak tangan dan jumlah klik serupa, tetapi tanpa beban mengingat.

## Peserta

- Dewasa 18–60 tahun yang mampu duduk diam selama beberapa menit.
- Dikecualikan bila memiliki alat pacu jantung, aritmia yang diketahui, penyakit jantung atau paru, sedang hamil, atau mengalami iritasi kulit di area sabuk dada.
- Tidak mengonsumsi kafein dan tidak berolahraga berat sedikitnya 2 jam sebelum perekaman.

## Berkas yang dihasilkan

Satu sesi menghasilkan satu folder `perekaman/data/<ID>/<ID>_<kondisi>_<waktu>/`. Format file yang dipakai analisis dijelaskan di [DATA.md](DATA.md).
