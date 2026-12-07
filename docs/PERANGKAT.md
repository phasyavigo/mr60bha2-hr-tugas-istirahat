# Perangkat dan penempatan

Subbab 3.3, 3.4.2, dan 3.5 skripsi.

![Susunan sistem perekaman radar dan ECG](gambar/sistem_perekaman.png)

| No | Perangkat | Fungsi |
|---|---|---|
| 1 | Kit Seeed Studio MR60BHA2 dengan XIAO ESP32-C6 | Radar FMCW 60 GHz. Aplikasi radar v1.6.12 dengan baud UART 460800. Mikrokontroler hanya meneruskan *frame* ke laptop melalui USB ([firmware/](../firmware/)) |
| 2 | Polar H10 | Sabuk dada perekam ECG 130 Hz sebagai acuan HR, melalui *Bluetooth Low Energy* |
| 3 | Laptop | Perekaman data, jadwal blok protokol, tampilan tugas, dan aba-aba suara |
| 4 | *Mouse* | Alat input peserta untuk mengerjakan tugas |

## Penempatan

![Penempatan perangkat: (a) susunan radar, laptop, ECG, dan mouse; (b) pemeriksaan jarak dari keluaran jarak modul; (c) garis batas mouse terhadap sudut pancaran radar; (d) postur lengan. Wajah dan layar terminal diburamkan.](gambar/penempatan_perangkat.png)

- Peserta duduk menghadap meja. Radar menghadap dada pada jarak **40 cm**, diukur dengan meteran.
- Jarak juga diperiksa dari keluaran jarak modul. Keluaran ini bertingkat sekitar 5,7 cm (misalnya 34,4, 40,2, 45,9 cm), sehingga angka yang terbaca dapat berbeda satu tingkat dari jarak meteran.
- Hanya satu orang yang berada dalam jangkauan radar.
- Elektroda Polar H10 dibasahi sebelum dipasang.
- *Mouse* diletakkan di samping radar dan hanya digerakkan di belakang garis batas yang sejajar dengan muka radar, sehingga tangan berada di luar sudut pancaran radar (±60°).
- Lengan bertumpu di meja, jadi gerak hanya di pergelangan dan jari, sedangkan siku dan bahu tetap diam.

## Data radar

- Modul dijalankan dalam mode *collection*, sehingga mengirim pasangan *frame* 0x0A32 (kanal A) dan 0x0A34 (kanal C), masing-masing 8 baris jarak × 32 kolom Doppler dengan dua bilangan 16 bit per sel.
- Pada baud asli 115200 lajunya hanya ±4,9 pasang/s, terlalu lambat untuk sinyal jantung. Karena itu, baud aplikasi radar dinaikkan ke 460800 dengan *patch* satu instruksi dari [akkauppi/mr60bha2-internals](https://github.com/akkauppi/mr60bha2-internals), sehingga lajunya menjadi ±14,1 pasang/s. Langkahnya ada di [firmware/README.md](../firmware/README.md).
- Analisis hanya memakai kolom Doppler nol dari baris jarak 8–15 pada kanal A dan C (16 sel).

## Sinkronisasi

Semua data dicatat pada jam laptop yang sama (`host_t`, jam monotonic). Cap waktu radar (dari XIAO, `dev_us`) dan cap waktu ECG (dari Polar H10) dipetakan ke jam laptop dengan regresi linear. Latensi pengiriman hanya dapat menunda waktu tiba, jadi *offset* diambil dari batas bawah residu (persentil 2), bukan dari rata-ratanya.

## Kualitas data (QC)

Kualitas setiap blok diperiksa dengan aturan berikut:
- **ECG.** Puncak R hasil deteksi dibandingkan dengan interval RR yang dikirim Polar H10, dan sedikitnya 90% harus cocok dalam 20 ms.
- **Radar.** Laju sedikitnya 13,5 pasang/s, dan data yang hilang tidak lebih dari 1 s per blok.
- **Rekam ulang** bila puncak R yang cocok < 75% atau data radar hilang > 5 s.

Selisih HR radar terhadap ECG tidak dipakai sebagai alasan merekam ulang, karena selisih itulah yang diukur. Pemeriksaannya ada di Bagian 5 notebook.
