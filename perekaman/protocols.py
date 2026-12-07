"""Recording protocols of the radar-h10-study (version 1.1).

Each condition is a list of blocks run while the radar is in collection mode.
build_schedule() turns a condition into timed events
(t_seconds_from_block_0, kind, value, speech) that run_session.py executes;
"speech" is spoken by macOS `say` (Indonesian voice Damayanti if installed).

Conditions (per participant, in this order; see PROTOCOL.md):
  C1_duduk_diam            seated, still, normal breathing          300 s
  C2_duduk_tahan_napas     seated, 3 x 20 s breath-hold             210 s
  C3_berbaring_diam        supine, still, normal breathing          300 s
  C4_berbaring_napas       supine, paced breathing 6/min            240 s
  C5_stres                 seated: baseline / mental task / recovery 540 s

Stress-protocol pilots (v1.1; never on the same day as C5 or as each other, see PROTOCOL.md):
  C6_stres_diam            seated: adaptation / baseline / control / pause / STRESS
                           (silent PASAT + time pressure + social evaluation) / answer / recovery
  C7_stres_bicara          as C6, but every sum is said aloud (control and stress)

Number-sequence task (v1.2, docs/PROTOKOL_C8M.md):
  C8_tes_urutan_angka      seated: adaptation / baseline / instructions / GAME 1 / pause /
                           instructions / GAME 2 ("beat your score") / recovery. The game window
                           (perekaman/chimp_game.py) is opened by run_session.py through
                           lib/chimp_blocks.py on the cue game_open_<block>.

C8 + motor control (v1.3, chosen 2026-11-13 for the HR-reactivity label; docs/PROTOKOL_C8M.md):
  C8M_motorik_awal         C8 with a 3-min "motorik" block (numbers always visible, count + 1 after every
                           success, so the same clicking and rising tones without memory load) BEFORE game 1
  C8M_motorik_akhir        the same block AFTER the recovery block (then a 2-min closing rest), so the
                           recovery always directly follows game 2. Half of the participants get each variant.

"Chimp acak" (v1.4, 2026-11-21; first designed as session 2 after C8M, recorded alone from P11 on; catatan studi (tidak disertakan)):
  C9A_normal_dulu          adaptasi 1 min, baseline 3 min, practice 1 min, then two adaptive 5-min game blocks with
  C9A_acak_dulu            identical instructions: "normal" (control markers only) and "acak" (one hidden scramble at
                           each of 0:30, 1:10, 3:30, 4:00, 4:20, 4:40), 2-min rest between them, 3-min recovery.
                           ~22 min. Order alternates between participants. Debrief required (impossible rounds).

C8-L rehearsal (mock only, not chosen; catatan studi (tidak disertakan)):
  C8L_mock_u1/u2/u3        5 min: still / three game blocks (motorik: numbers always visible, 4 numbers;
                           mudah: 4 numbers, hidden after the first click; sulit: adaptive as in C8) in one
                           of three Latin-square orders, separated by short pauses / recovery.

C8A rehearsal (mock only, "chimp acak"; catatan studi (tidak disertakan)):
  C8A_mock_u1/u2           13 min: still / 1-min practice / two adaptive 5-min game blocks with identical
                           instructions, "normal" (control markers only) and "acak" (one scramble at each of
                           0:30, 1:10, 3:30, 4:00, 4:20, 4:40), in order normal-acak (u1) or acak-normal (u2).
"""
import random

PROTOCOL_VERSION = "1.4"   # 1.4: C9A (scheduled "chimp acak") added; 1.3: C8M; 1.2: C8; 1.1: C6/C7; C1-C8M unchanged


def _blocks_c2():
    b = [dict(name="napas_normal_0", seconds=30, say="Duduk diam dan bernapas biasa.")]
    for k in range(1, 4):
        b.append(dict(name="tahan_%d" % k, seconds=20, say="Tahan napas."))
        b.append(dict(name="napas_normal_%d" % k, seconds=40, say="Bernapas biasa."))
    return b


_FEEDBACK = "Perhatian. Performa Anda di bawah rata-rata peserta lain. Lebih cepat dan lebih teliti."
_RATINGS_C5 = dict(before=[("stress_rating_before", "Skor stres saat ini (0-10): ")],
                   after=[("stress_rating_task", "Skor stres saat tugas hitung (0-10): ")])
_RATINGS_C67 = dict(before=[("stress_rating_before", "Skor stres saat ini (0-10): ")],
                    after=[("stress_rating_control", "Skor stres saat LATIHAN berhitung (0-10): "),
                           ("stress_rating_task", "Skor stres saat TUGAS UTAMA (0-10): ")])
_AFTER_C67 = ("DEBRIEF: jelaskan bahwa umpan balik 'di bawah rata-rata' itu rekaman yang sama untuk semua "
              "peserta dan tugasnya memang dibuat sulit. Lalu periksa kualitas data (Bagian 5 notebook di analisis/).")


def _blocks_stress(speaking):
    """C6 (silent) and C7 (aloud): same blocks, same digits pace; only the answer mode differs."""
    how = ("Sebutkan dengan suara keras jumlah dua angka terakhir" if speaking
           else "Jumlahkan dua angka terakhir di dalam hati")
    b = [
        dict(name="adaptasi", seconds=180, say="Rekaman dimulai. Duduk santai dan diam, bernapas biasa."),
        dict(name="baseline", seconds=300, say="Istirahat. Duduk diam dan bernapas biasa."),
        dict(name="kontrol", seconds=300, pasat=True, pasat_steps=(5.0,), pasat_start=16.0,
             say=("Latihan berhitung. Angka akan dibacakan pelan. " + how +
                  ". Santai saja, bagian ini tidak dinilai.")),
        dict(name="jeda", seconds=120, say="Latihan selesai. Istirahat sebentar, duduk diam."),
        dict(name="stres", seconds=300, pasat=True, pasat_steps=(3.0, 2.4, 2.0), pasat_start=24.0,
             feedback=((90.0, _FEEDBACK), (210.0, _FEEDBACK)), feedback_quiet_s=8.0,
             say=("Tugas utama. Kemampuan berhitung Anda sekarang dinilai dan dibandingkan dengan peserta lain. "
                  + how + (", tanpa menggerakkan badan. " if speaking else ", tanpa bersuara dan tanpa bergerak. ")
                  + "Angka akan datang semakin cepat."
                  + ("" if speaking else " Di akhir, Anda harus menyebutkan jumlah terakhir.") + " Mulai.")),
    ]
    if not speaking:
        b.append(dict(name="jawab", seconds=10, say="Waktu habis. Sebutkan jumlah terakhir Anda."))
    b.append(dict(name="pemulihan", seconds=360, say="Tugas selesai. Istirahat, duduk diam, bernapas biasa."))
    return b


_ARAHAN_CHIMP1 = ("Sebentar lagi muncul tes urutan angka. Klik kotak sesuai urutan angka: satu, dua, tiga, "
                  "dan seterusnya. Setelah angka satu diklik, angka lainnya tertutup, jadi ingat posisinya. "
                  "Kalau benar, jumlah angka bertambah satu. Kalau salah, ulangi dengan jumlah yang sama. "
                  "Tahap pertama adalah latihan. Kumpulkan skor setinggi mungkin.")        # ~25 s (Damayanti)
_ARAHAN_CHIMP2 = ("Tes kedua. Permainannya sama, tanpa latihan. Skor Anda tadi {skor1} angka. "
                  "Kali ini, kalahkan skor itu. Usahakan secepat dan seteliti mungkin.")    # ~12 s
_RATINGS_C8 = dict(before=[("stress_rating_before", "Skor stres saat ini (0-10): ")],
                   after=[("stress_rating_chimp1", "Skor stres saat TES PERTAMA (0-10): "),
                          ("stress_rating_chimp2", "Skor stres saat TES KEDUA (0-10): ")])
_AFTER_C8 = ("Tidak ada debrief khusus (tidak ada umpan balik palsu). Skor game ada di session_info.json "
             "(skor_game). Lalu periksa kualitas data (Bagian 5 notebook di analisis/).")


def _blocks_chimp(awal, main_s, jeda_s, pemulihan_s, arahan1_s=30, arahan2_s=15):
    """C8 and its mock. `{skor1}` in a spoken text is filled in at run time with the game-1 score.
    The game window opens at the start of the instruction block (rules on screen, countdown) and
    starts by itself exactly at the start of the game block; it stops exactly at the block end."""
    b = list(awal)
    b.append(dict(name="arahan_chimp1", seconds=arahan1_s, say=_ARAHAN_CHIMP1))
    b.append(dict(name="chimp1", seconds=main_s, say="Mulai.",
                  game=dict(latihan=True, buka_sebelum=arahan1_s)))
    b.append(dict(name="jeda", seconds=jeda_s, say="Waktu habis. Skor Anda {skor1} angka. Istirahat sebentar, duduk diam."))
    b.append(dict(name="arahan_chimp2", seconds=arahan2_s, say=_ARAHAN_CHIMP2))
    b.append(dict(name="chimp2", seconds=main_s, say="Mulai.",
                  game=dict(latihan=False, target="chimp1", buka_sebelum=arahan2_s)))
    if pemulihan_s:
        b.append(dict(name="pemulihan", seconds=pemulihan_s, say="Tes selesai. Istirahat, duduk diam, bernapas biasa."))
    return b


CONDITIONS = {
    "C1_duduk_diam": dict(
        posture="duduk",
        setup="Duduk tegak bersandar, radar setinggi dada, 50 cm di depan dada, menghadap lurus.",
        blocks=[dict(name="diam", seconds=300,
                     say="Duduk diam, bernapas biasa, jangan bicara.")]),
    "C2_duduk_tahan_napas": dict(
        posture="duduk",
        setup="Sama seperti C1.",
        blocks=_blocks_c2()),
    "C3_berbaring_diam": dict(
        posture="berbaring",
        setup="Berbaring telentang, radar di atas dada (50 cm), menghadap lurus ke dada.",
        blocks=[dict(name="diam", seconds=300,
                     say="Berbaring diam, bernapas biasa, jangan bicara.")]),
    "C4_berbaring_napas": dict(
        posture="berbaring",
        setup="Sama seperti C3.",
        blocks=[dict(name="napas_6pm", seconds=240, pace_bpm=6,
                     say="Ikuti aba-aba. Tarik napas dan buang napas perlahan.")]),
    "C5_stres": dict(
        posture="duduk",
        setup="Sama seperti C1. Peneliti menanyakan skor stres sebelum dan sesudah.",
        ratings=_RATINGS_C5,
        blocks=[
            dict(name="baseline", seconds=180, say="Istirahat. Duduk diam dan bernapas biasa."),
            dict(name="tugas", seconds=180, pasat=True,
                 say=("Tugas hitung. Anda akan mendengar angka satu per satu. "
                      "Jumlahkan dua angka terakhir di dalam hati, tanpa bersuara dan tanpa bergerak. "
                      "Angka akan datang semakin cepat. Mulai.")),
            dict(name="pemulihan", seconds=180, say="Tugas selesai. Istirahat, duduk diam, bernapas biasa."),
        ]),
    "C6_stres_diam": dict(
        posture="duduk",
        setup=("Duduk bersandar, radar di depan tulang dada (jarak diukur meteran). Pengamat duduk menghadap "
               "peserta dan 'mencatat' selama blok stres, tanpa bicara. Peserta TIDAK bicara kecuali saat "
               "diminta menyebutkan jumlah terakhir."),
        ratings=_RATINGS_C67, after=_AFTER_C67,
        blocks=_blocks_stress(speaking=False)),
    "C7_stres_bicara": dict(
        posture="duduk",
        setup=("Sama seperti C6, tetapi peserta MENJAWAB KERAS setiap jumlah (latihan dan tugas utama). "
               "Pengamat tidak menanggapi jawaban."),
        ratings=_RATINGS_C67, after=_AFTER_C67,
        blocks=_blocks_stress(speaking=True)),
    "C8_tes_urutan_angka": dict(
        posture="duduk",
        setup=("Duduk bersandar menghadap laptop, radar di depan tulang dada (jarak diukur meteran). Peserta "
               "memakai trackpad dengan satu tangan, lengan bertumpu di meja; tangan lain diam di pangkuan. "
               "Jendela tes muncul sendiri (layar penuh) di blok arahan dan tertutup sendiri di akhir blok game."),
        ratings=_RATINGS_C8, after=_AFTER_C8,
        blocks=_blocks_chimp([dict(name="adaptasi", seconds=180, say="Rekaman dimulai. Duduk santai dan diam, bernapas biasa."),
                              dict(name="baseline", seconds=300, say="Istirahat. Duduk diam dan bernapas biasa.")],
                             main_s=300, jeda_s=120, pemulihan_s=360)),
}

# C8-L: three game blocks whose order varies between participants (Latin square: every block type
# appears once in every position). motorik = same clicking with the numbers always visible (motor
# control, almost no memory load); mudah = fixed number count, hidden after the first click; sulit =
# adaptive (count + 1 after a success), as in C8. The first block that hides the numbers starts with
# a practice round. No score target and no deception.
C8L_ORDERS = {1: ("motorik", "mudah", "sulit"), 2: ("mudah", "sulit", "motorik"), 3: ("sulit", "motorik", "mudah")}
C8L_N_FIXED = 4
_ANGKA_KATA = {3: "tiga", 4: "empat", 5: "lima", 6: "enam"}


def _arahan_c8l(kind, latihan, n_fixed=C8L_N_FIXED):
    if kind == "motorik":
        text = ("Bagian berikut: angka tetap terlihat, tidak perlu mengingat. "
                "Klik kotak sesuai urutan angka, satu, dua, tiga, dan seterusnya.")
    elif kind == "mudah":
        text = ("Bagian berikut: selalu %s angka. Setelah angka satu diklik, angka lain tertutup. "
                "Ingat posisinya, lalu klik sesuai urutan." % _ANGKA_KATA.get(n_fixed, str(n_fixed)))
    else:
        text = ("Bagian berikut: setelah angka satu diklik, angka lain tertutup. "
                "Kalau benar, jumlah angka bertambah satu. Kumpulkan skor setinggi mungkin.")
    return text + (" Tahap pertama adalah latihan." if latihan else "")


def _blocks_c8l(awal, order, main_s, arahan_s, jeda_s, pemulihan_s, n_fixed=C8L_N_FIXED):
    """C8-L blocks: instructions (game window opens, rules + countdown) -> game block, three times."""
    b, practice_done = list(awal), False
    for k, kind in enumerate(order):
        hides = kind != "motorik"
        latihan = hides and not practice_done
        practice_done = practice_done or hides
        game = dict(latihan=latihan, buka_sebelum=arahan_s)
        if kind in ("motorik", "mudah"):
            game["n_tetap"] = n_fixed
        if kind == "motorik":
            game["selalu_terlihat"] = True
        b.append(dict(name="arahan_%s" % kind, seconds=arahan_s, say=_arahan_c8l(kind, latihan, n_fixed)))
        b.append(dict(name=kind, seconds=main_s, say="Mulai.", game=game))
        if k < len(order) - 1:
            b.append(dict(name="jeda_%d" % (k + 1), seconds=jeda_s, say="Waktu habis. Istirahat sebentar, duduk diam."))
    if pemulihan_s:
        b.append(dict(name="pemulihan", seconds=pemulihan_s, say="Tes selesai. Istirahat, duduk diam, bernapas biasa."))
    return b


_ARAHAN_MOTORIK = ("Bagian berikut: angka tetap terlihat, tidak perlu mengingat. Klik kotak sesuai urutan angka. "
                   "Kalau berhasil, jumlah angka bertambah satu.")                              # ~12 s


def _blocks_c8m(awal, motorik_first, main_s, motorik_s, jeda_s, pemulihan_s, arahan1_s=30, arahan2_s=15,
                arahan_m_s=20, jeda_m_s=120, akhir_s=120):
    """C8 plus one motor-control block: same game, numbers never hidden, count grows after each success.
    motorik_first: the block (+ a pause) comes before game 1; otherwise after the recovery block, followed
    by a closing rest, so the recovery block always directly follows game 2."""
    mot = [dict(name="arahan_motorik", seconds=arahan_m_s, say=_ARAHAN_MOTORIK),
           dict(name="motorik", seconds=motorik_s, say="Mulai.",
                game=dict(latihan=False, selalu_terlihat=True, buka_sebelum=arahan_m_s))]
    if motorik_first:
        mot.append(dict(name="jeda_motorik", seconds=jeda_m_s, say="Waktu habis. Istirahat sebentar, duduk diam."))
        return _blocks_chimp(list(awal) + mot, main_s, jeda_s, pemulihan_s, arahan1_s, arahan2_s)
    mot.append(dict(name="istirahat_akhir", seconds=akhir_s, say="Selesai. Istirahat, duduk diam, bernapas biasa."))
    return _blocks_chimp(awal, main_s, jeda_s, pemulihan_s, arahan1_s, arahan2_s) + mot


_C8_AWAL = [dict(name="adaptasi", seconds=180, say="Rekaman dimulai. Duduk santai dan diam, bernapas biasa."),
            dict(name="baseline", seconds=300, say="Istirahat. Duduk diam dan bernapas biasa.")]
for _first, _suffix in ((True, "awal"), (False, "akhir")):
    CONDITIONS["C8M_motorik_%s" % _suffix] = dict(
        posture="duduk",
        setup=(CONDITIONS["C8_tes_urutan_angka"]["setup"] + " Blok motorik di %s (bergantian antarpeserta)."
               % ("awal, sebelum tes pertama" if _first else "akhir, setelah pemulihan")),
        ratings=_RATINGS_C8, after=_AFTER_C8,
        blocks=_blocks_c8m(_C8_AWAL, _first, main_s=300, motorik_s=180, jeda_s=120, pemulihan_s=360))

# Rehearsal without radar and ECG (mock_session.py, tidak disertakan); not offered by run_session.py.
MOCK_CONDITIONS = {
    "C8_mock": dict(
        posture="duduk", setup="Mock tanpa radar dan ECG.", ratings=_RATINGS_C8, after=_AFTER_C8,
        blocks=_blocks_chimp([dict(name="diam", seconds=30, say="Sesi latihan dimulai. Duduk santai dan diam, bernapas biasa.")],
                             main_s=60, jeda_s=30, pemulihan_s=0)),
}
for _first, _suffix in ((True, "awal"), (False, "akhir")):   # ~6 min rehearsal of C8M
    MOCK_CONDITIONS["C8M_mock_%s" % _suffix] = dict(
        posture="duduk", setup="Mock C8M tanpa radar dan ECG, motorik di %s." % _suffix,
        ratings=_RATINGS_C8, after=_AFTER_C8,
        blocks=_blocks_c8m([dict(name="diam", seconds=30, say="Sesi latihan dimulai. Duduk santai dan diam, bernapas biasa.")],
                           _first, main_s=60, motorik_s=60, jeda_s=30, pemulihan_s=20, arahan_m_s=15, jeda_m_s=20,
                           akhir_s=15))
# C8A rehearsal ("chimp acak", supervisor's idea; catatan studi (tidak disertakan)):
# a short practice block, then two adaptive 5-min game blocks with the SAME instructions. In block "acak" one
# scramble is triggered at each of C8A_ACAK_DETIK (seconds from block start; numbers not yet clicked swap
# boxes, see perekaman/chimp_game.py --acak-detik); block "normal" logs the same seconds as control
# markers without scrambling. Practice is a separate block, so a scramble never lands on a practice round.
# Order varies between participants: u1 normal first, u2 acak first. Mock only, not offered by run_session.py.
C8A_ORDERS = {1: ("normal", "acak"), 2: ("acak", "normal")}
C8A_ACAK_DETIK = (30, 70, 210, 240, 260, 280)      # 0:30, 1:10, 3:30, 4:00, 4:20, 4:40
_ARAHAN_C8A = ("Bagian berikut: setelah angka satu diklik, angka lain tertutup. "
               "Kalau benar, jumlah angka bertambah satu. Kumpulkan skor setinggi mungkin.")
_ARAHAN_C8A_LATIHAN = ("Latihan dulu. Klik kotak sesuai urutan angka. Di tahap pertama angka tetap terlihat; "
                       "sesudahnya, angka lain tertutup setelah angka satu diklik.")


def _blocks_c8a(awal, order, main_s, latihan_s, arahan_s, jeda_s, pemulihan_s, acak_detik=C8A_ACAK_DETIK):
    """jeda_s: rest before each main block, one number for all or one per position (after practice, between)."""
    jeda = list(jeda_s) if isinstance(jeda_s, (list, tuple)) else [jeda_s] * len(order)
    b = list(awal)
    b.append(dict(name="arahan_latihan", seconds=arahan_s, say=_ARAHAN_C8A_LATIHAN))
    b.append(dict(name="latihan", seconds=latihan_s, say="Mulai.", game=dict(latihan=True, buka_sebelum=arahan_s)))
    for kind, js in zip(order, jeda):
        b.append(dict(name="jeda_%s" % kind, seconds=js, say="Waktu habis. Istirahat sebentar, duduk diam."))
        game = dict(latihan=False, buka_sebelum=arahan_s, acak_detik=list(acak_detik))
        if kind == "normal":
            game["acak_kontrol"] = True
        b.append(dict(name="arahan_%s" % kind, seconds=arahan_s, say=_ARAHAN_C8A))
        b.append(dict(name=kind, seconds=main_s, say="Mulai.", game=game))
    if pemulihan_s:
        b.append(dict(name="pemulihan", seconds=pemulihan_s, say="Tes selesai. Istirahat, duduk diam, bernapas biasa."))
    return b


for _u, _order in C8A_ORDERS.items():   # 30 + (15 + 60) + 2 x (15 + 15 + 300) + 15 = 780 s
    MOCK_CONDITIONS["C8A_mock_u%d" % _u] = dict(
        posture="duduk", setup="Mock chimp acak tanpa radar dan ECG, urutan %d: %s." % (_u, ", ".join(_order)),
        blocks=_blocks_c8a([dict(name="diam", seconds=30, say="Sesi latihan dimulai. Duduk santai dan diam, bernapas biasa.")],
                           _order, main_s=300, latihan_s=60, arahan_s=15, jeda_s=15, pemulihan_s=15))

# C9A: the recorded version of C8A (session 2, after C8M). Ratings per test (first/second main block, not the
# practice) are asked after the session; the order of the variant tells which test was "acak".
_RATINGS_C9A = dict(before=[("stress_rating_before", "Skor stres saat ini (0-10): ")],
                    after=[("confusion_rating_tes1", "Skor BINGUNG saat TES PERTAMA, bukan latihan (0-10): "),
                           ("stress_rating_tes1", "Skor STRES saat TES PERTAMA, bukan latihan (0-10): "),
                           ("confusion_rating_tes2", "Skor BINGUNG saat TES KEDUA (0-10): "),
                           ("stress_rating_tes2", "Skor STRES saat TES KEDUA (0-10): ")])
_AFTER_C9A = ("DEBRIEF WAJIB sebelum peserta pulang: di salah satu tes, posisi angka sengaja ditukar enam kali tanpa "
              "terlihat, jadi tahap-tahap itu memang tidak mungkin diselesaikan; kesalahan di sana bukan karena "
              "kemampuan peserta. Tujuannya meneliti respons jantung saat hal tak terduga terjadi. Tanyakan apakah "
              "peserta tetap setuju datanya dipakai dan catat jawabannya; minta peserta tidak menceritakan detail ini "
              "ke calon peserta lain. Skor game ada di session_info.json (skor_game). Lalu periksa kualitas data (Bagian 5 notebook di analisis/).")
_C9A_AWAL = [dict(name="adaptasi", seconds=60, say="Rekaman dimulai. Duduk santai dan diam, bernapas biasa."),
             dict(name="baseline", seconds=180, say="Istirahat. Duduk diam dan bernapas biasa.")]
for _name, _order in (("C9A_normal_dulu", C8A_ORDERS[1]), ("C9A_acak_dulu", C8A_ORDERS[2])):
    CONDITIONS[_name] = dict(
        posture="duduk",
        setup=(CONDITIONS["C8_tes_urutan_angka"]["setup"] + " Sejak 21 Nov 2026 direkam sebagai session tunggal "
               "(tanpa C8M). Urutan: %s (bergantian antarpeserta)." % ", ".join(_order)),
        ratings=_RATINGS_C9A, after=_AFTER_C9A,
        blocks=_blocks_c8a(_C9A_AWAL, _order, main_s=300, latihan_s=60, arahan_s=15, jeda_s=(60, 120),
                           pemulihan_s=180))
for _u, _order in C8L_ORDERS.items():   # 30 + 3 x (15 + 60) + 2 x 15 + 15 = 300 s
    MOCK_CONDITIONS["C8L_mock_u%d" % _u] = dict(
        posture="duduk", setup="Mock C8-L tanpa radar dan ECG, urutan %d: %s." % (_u, ", ".join(_order)),
        blocks=_blocks_c8l([dict(name="diam", seconds=30, say="Sesi latihan dimulai. Duduk santai dan diam, bernapas biasa.")],
                           _order, main_s=60, arahan_s=15, jeda_s=15, pemulihan_s=15))


def _spec(condition):
    return CONDITIONS[condition] if condition in CONDITIONS else MOCK_CONDITIONS[condition]


def build_schedule(condition, seed=None):
    """[(t, kind, value, speech)] sorted by t; t = 0 is the start of block 0.
    kinds: block_start, block_end, cue. Total length = sum of block seconds.
    Game blocks (C8) add the cue game_open_<block> `buka_sebelum` seconds before the block starts."""
    spec = _spec(condition)
    rng = random.Random(seed)
    ev, t = [], 0.0
    for blk in spec["blocks"]:
        name, dur = blk["name"], float(blk["seconds"])
        ev.append((t, "block_start", name, blk.get("say")))
        if blk.get("game"):
            ev.append((t - blk["game"].get("buka_sebelum", 0.0), "cue", "game_open_%s" % name, None))
        if blk.get("pace_bpm"):
            half = 30.0 / blk["pace_bpm"]
            k, tt = 0, t + 8.0                       # let the instruction finish
            while tt < t + dur - 1.0:
                ev.append((tt, "cue", "in" if k % 2 == 0 else "out",
                           "tarik" if k % 2 == 0 else "buang"))
                k += 1
                tt += half
        if blk.get("pasat"):
            # PASAT-style addition after the spoken instruction (pasat_start s): the
            # digit interval steps through pasat_steps in equal parts of the block
            # (C5 default 3.0 -> 2.4 -> 2.0 s). Scheduled feedback messages pause the
            # digits for feedback_quiet_s, because speak() does not block and two
            # voices would overlap.
            steps = blk.get("pasat_steps", (3.0, 2.4, 2.0))
            fb = [(t + rel, text) for rel, text in blk.get("feedback", ())]
            quiet = blk.get("feedback_quiet_s", 8.0)
            for k, (tf, text) in enumerate(fb):
                ev.append((tf, "cue", "feedback_%d" % (k + 1), text))
            tt = t + blk.get("pasat_start", 14.0)
            while tt < t + dur - 1.0:
                rel = tt - t
                step = steps[min(int(rel / (dur / len(steps))), len(steps) - 1)]
                if not any(tf <= tt < tf + quiet for tf, _ in fb):
                    d = rng.randint(1, 9)
                    ev.append((tt, "cue", "digit_%d" % d, str(d)))
                tt += step
        t += dur
        ev.append((t, "block_end", name, None))
    return sorted(ev, key=lambda e: (e[0], e[1] != "block_end"))


def total_seconds(condition):
    return float(sum(b["seconds"] for b in _spec(condition)["blocks"]))
