import calendar
import html
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import ast
import operator
import re
import streamlit as st
import streamlit.components.v1 as components

from data_awal import AREAS, GOALS, HABITS, MONTHLY, QUARTERLY

YEAR = 2027
FILE = Path(__file__).parent / "data.json"
PINK, PINK_SOFT, MATCHA, MATCHA_SOFT, INK = "#D9486E", "#F8C8D4", "#6F8F4E", "#E6F0DA", "#3B2F32"
BULAN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QS = ["Q1", "Q2", "Q3", "Q4"]
SHOLAT_ID = "d01"  # daily routine that gets the prayer detail
WAKTU = ["Subuh", "Dzuhur", "Ashar", "Maghrib", "Isya"]
STATUS = {"": "Choose...", "tepat": "✅ On time", "qada": "🕒 Qada", "belum": "❌ Not yet"}
MATSURAT = ["Pagi", "Petang"]  # Al-Ma'tsurat, every day
MATSURAT_ID = "matsurat"
# "belum" (Not yet) counts as answered (the day can be saved) but not as done
MATSURAT_PILIHAN = {"": "Choose...", "done": "✅ Done", "belum": "❌ Not yet"}
MODE = {"sholat": "🕌 Sholat", "mens": "🌸 Mens (period)"}

st.set_page_config(page_title="My 2027 Goals", page_icon="🍓", layout="wide")

st.markdown(f"""
<style>
@import url('https://fonts.googleapis.com/css2?family=Quicksand:wght@500;700&display=swap');
h1, h2, h3, p, label, button {{ font-family: 'Quicksand', sans-serif !important; }}
.hero {{ background: linear-gradient(120deg, {PINK_SOFT}, {MATCHA_SOFT}); border-radius: 22px;
         padding: 22px 28px; margin-bottom: 18px; color: {INK}; }}
.hero h1 {{ margin: 0; padding: 0; font-size: 2rem; color: {INK}; }}
.hero p {{ margin: 4px 0 0; }}
.card {{ background: #fff; border: 2px solid {PINK_SOFT}; border-radius: 18px; padding: 14px 16px;
         margin-bottom: 12px; color: {INK}; }}
.card.green {{ border-color: #C5DAAA; }}
.big {{ font-size: 1.8rem; font-weight: 700; }}
.bar {{ background: #F3EDEB; border-radius: 99px; height: 10px; overflow: hidden; margin-top: 6px; }}
.bar div {{ height: 100%; border-radius: 99px; background: linear-gradient(90deg, {PINK}, {MATCHA}); }}
/* menu atas berbentuk tab */
.st-key-menu, .st-key-menu [data-testid="stRadio"] {{ width: 100% !important; }}
.st-key-menu [role="radiogroup"] {{ gap: 4px; flex-wrap: wrap; border-bottom: 3px solid {PINK}; width: 100%; }}
.st-key-menu [role="radiogroup"] label {{ background: {MATCHA_SOFT}; border-radius: 14px 14px 0 0;
         padding: 8px 14px; margin: 0; cursor: pointer; }}
.st-key-menu label > div > div:not([data-testid="stMarkdownContainer"]) {{ display: none; }}
.st-key-menu [role="radiogroup"] label:hover {{ background: {PINK_SOFT}; }}
.st-key-menu [role="radiogroup"] label:has(input:checked) {{ background: {PINK}; }}
.st-key-menu [role="radiogroup"] label:has(input:checked) p {{ color: #fff; font-weight: 700; }}
.plan {{ overflow: auto; max-height: 75vh; }}
.plan table {{ border-collapse: collapse; min-width: 1500px; font-size: .8rem; color: {INK}; background: #fff; }}
.plan th {{ background: {PINK}; color: #fff; position: sticky; top: 0; padding: 8px; }}
.plan td {{ border: 1px solid #E8CDD3; padding: 8px; vertical-align: top; min-width: 150px; }}
.plan tr:nth-child(even) td {{ background: {MATCHA_SOFT}; }}
.plan ol {{ padding-left: 16px; margin: 0; }}
.plan li {{ font-size: .8rem; }}
</style>
""", unsafe_allow_html=True)


# ---------- password (opsional) ----------
def cek_password():
    try:
        password = st.secrets.get("password")
    except Exception:  # tidak ada secrets.toml
        password = None
    if not password or st.session_state.get("masuk"):
        return
    st.title("🍓 My 2027 Goals")
    isi = st.text_input("Password", type="password")
    if isi == password:
        st.session_state.masuk = True
        st.rerun()
    if isi:
        st.error("Wrong password")
    st.stop()


# ---------- data ----------
def routines_awal():
    return {j: [{"id": i, "nama": n, "goal": g} for i, n, g in isi]
            for j, isi in (("monthly", MONTHLY), ("quarterly", QUARTERLY))}


def data_awal():
    goals, krs, tasks = {}, [], []
    for code, (nama, steps, plan, kr_list) in GOALS.items():
        goals[code] = {"nama": nama, "selesai": False}
        for k in kr_list:
            k = (k,) if isinstance(k, str) else k
            kr, target, satuan, capaian = (list(k) + [0, "", 0][len(k) - 1:])[:4]
            krs.append({"id": f"k{len(krs)}", "goal": code, "kr": kr, "target": target,
                        "capaian": capaian, "satuan": satuan, "done": False})
        for q, items in zip(["Plan"] + QS, [steps] + plan):
            for t in items:
                tasks.append({"id": f"t{len(tasks)}", "goal": code, "q": q, "task": t, "done": False})
    habits = [{"id": i, "nama": n, "goal": g} for i, n, g in HABITS]
    return {"goals": goals, "krs": krs, "tasks": tasks, "habits": habits, "log": {}, "catatan": {}, "extra": [], "jurnal": {}, "checks": {}, "sholat": {}, "waktu": {}, "cpns": {},
            "routines": routines_awal(), "plan_version": 2}


def load():
    if FILE.exists():
        d = json.loads(FILE.read_text(encoding="utf-8"))
        d.setdefault("extra", [])  # data lama belum punya Little Wins / Journal
        d.setdefault("jurnal", {})
        d.setdefault("checks", {})
        d.setdefault("sholat", {})
        d.setdefault("waktu", {})
        d.setdefault("cpns", {})
        d.setdefault("routines", routines_awal())
        for n, t in enumerate(d["tasks"]):
            t.setdefault("id", f"old-t{n}")
        for n, k in enumerate(d["krs"]):
            k.setdefault("id", f"old-k{n}")
            k.setdefault("done", False)
        return d
    return data_awal()


def save():
    FILE.write_text(json.dumps(data, ensure_ascii=False, indent=1), encoding="utf-8")


def refresh(pesan):
    """Simpan, lalu buat ulang semua widget supaya isinya sesuai data terbaru."""
    save()
    st.session_state.v = st.session_state.get("v", 0) + 1
    st.session_state.pesan = pesan
    st.rerun()


# ---------- hitungan ----------
def rata(xs):
    return sum(xs) / len(xs) if xs else 0.0


def kr_pct(kr):
    if kr["done"]:
        return 1.0
    return min(kr["capaian"] / kr["target"], 1.0) if kr["target"] > 0 else 0.0


def goal_pct(code):
    """Rata-rata progres key results dan action plan. KR tanpa target dihitung 0%."""
    if data["goals"][code]["selesai"]:
        return 1.0
    parts = []
    kr = [kr_pct(k) for k in data["krs"] if k["goal"] == code]
    tk = [float(t["done"]) for t in data["tasks"] if t["goal"] == code]
    if kr:
        parts.append(rata(kr))
    if tk:
        parts.append(rata(tk))
    return rata(parts)


def mens(key):
    return data["sholat"].get(key, {}).get("mode") == "mens"


def libur_saat_mens(h):
    """Prayer, Quran, dhikr and doa routines pause during a period."""
    return h["id"] == SHOLAT_ID or bool(re.search(r"ngaji|qur.?an|tilawah|tadarus|juz|dzikir|zikir|dhikr|\bdoa\b", h["nama"], re.IGNORECASE))


def aktif_pada(h, key):
    """A routine only counts from the day it was added until the day before it was removed."""
    return h.get("mulai", "") <= key and key < h.get("akhir", "9999")


def aktif_antara(h, mulai, akhir):
    """True if the routine was active on at least one day of the range."""
    return h.get("mulai", "") <= akhir.isoformat() and h.get("akhir", "9999") > max(mulai.isoformat(), h.get("mulai", ""))


def ids_hari(key):
    """Daily routines that count on this date: prayer is left out during a period."""
    return [h["id"] for h in data["habits"] if aktif_pada(h, key) and not (libur_saat_mens(h) and mens(key))]


def habit_pct(mulai, akhir, habit_id=None):
    """Persentase habit tercentang pada rentang tanggal (hanya sampai hari ini)."""
    akhir = min(akhir, today)
    ids = [habit_id] if habit_id else [h["id"] for h in data["habits"]]
    if akhir < mulai or not ids:
        return 0.0
    hari = (akhir - mulai).days + 1
    done = total = 0
    for n in range(hari):
        key = (mulai + timedelta(n)).isoformat()
        berlaku = [i for i in ids if i in ids_hari(key)]
        cek = data["log"].get(key, [])
        done += sum(i in cek for i in berlaku)
        total += len(berlaku)
    return done / total if total else 0.0


def periode_ini(jenis):
    """Key of the running day, month or quarter, in the same format as the saved ticks."""
    if jenis == "monthly":
        return f"{today.year}-{today.month:02d}"
    if jenis == "quarterly":
        return f"{today.year}-Q{(today.month - 1) // 3 + 1}"
    return today.isoformat()


def rutin_pct(jenis, key):
    """(done, total) of the monthly or quarterly routines that were active in that period."""
    ids = {h["id"] for h in data["routines"][jenis] if aktif_pada(h, key)}
    return len(ids & set(data["checks"].get(key, []))), len(ids)


def bulan_range(tahun, m):
    return date(tahun, m, 1), date(tahun, m, calendar.monthrange(tahun, m)[1])


def q_range(tahun, i):
    return date(tahun, 3 * i + 1, 1), bulan_range(tahun, 3 * i + 3)[1]


def quarter_recap(i):
    """Summary of quarter i (0-3) of the plan year."""
    mulai, akhir = q_range(YEAR, i)
    tasks = [t for t in data["tasks"] if t["q"] == QS[i]]
    achieved = []
    for code, g in data["goals"].items():
        if g["selesai"]:
            d = date.fromisoformat(g.get("done_date") or today.isoformat())
            # achievements before the plan year count toward Q1
            if max(d, date(YEAR, 1, 1)) >= mulai and max(d, date(YEAR, 1, 1)) <= akhir:
                achieved.append(code)
    return achieved, tasks


TIMELINE = [  # (stage, start, end)
    ("Pengumuman lowongan", "2026-11-25", "2026-12-09"), ("Pendaftaran", "2026-11-27", "2026-12-21"),
    ("Hasil seleksi administrasi", "2027-01-05", "2027-01-08"), ("Masa sanggah administrasi", "2027-01-09", "2027-01-11"),
    ("Pasca sanggah administrasi", "2027-01-14", "2027-01-16"), ("Jadwal SKD", "2027-01-27", "2027-02-01"),
    ("Pelaksanaan SKD", "2027-02-02", "2027-02-21"), ("Hasil SKD", "2027-03-01", "2027-03-07"),
    ("Jadwal SKB", "2027-03-24", "2027-03-29"), ("SKB CAT", "2027-03-30", "2027-04-06"),
    ("SKB tambahan (non CAT)", "2027-04-03", "2027-04-12"), ("Pra sanggah hasil akhir", "2027-04-15", "2027-04-20"),
    ("Masa sanggah hasil akhir", "2027-04-21", "2027-04-23"), ("Pasca sanggah hasil akhir", "2027-04-29", "2027-05-02"),
    ("Pengisian DRH", "2027-05-03", "2027-05-17"),
]
MATERI = {
    "TWK": ["Pancasila", "UUD 1945", "NKRI & Bhinneka Tunggal Ika", "Nasionalisme & integritas", "Bela negara", "Bahasa Indonesia"],
    "TIU": ["Verbal: analogi, silogisme, analitis", "Hitungan & deret", "Perbandingan & soal cerita", "Figural"],
    "TKP": ["Pelayanan publik", "Jejaring kerja & sosial budaya", "TIK & profesionalisme", "Anti radikalisme"],
    "SKB": ["Tugas jabatan Statistisi", "Statistika deskriptif", "Peluang & distribusi", "Sampling & survei",
            "Inferensi & uji hipotesis", "Regresi & deret waktu", "Pengolahan & penyajian data"],
}


def yt(q):
    return "https://www.youtube.com/results?search_query=" + q.replace(" ", "+")


# starting recommendations (YouTube searches), editable in the Materials tab
REKOMENDASI = {
    "TWK": ["Dhedi R Ghazali TWK", "Privat Al Faiz TWK"],
    "TIU": ["Sang Tutor TIU", "Ping Lie TIU"],
    "TKP": ["Fandi AP TKP", "Privat Al Faiz TKP"],
    "SKB": ["SKB CPNS Statistisi"],
}


POMODORO = """
<div style="font-family:sans-serif;text-align:center;color:#4a3b3b;background:#fff;border-radius:16px;padding:12px">
<div>Focus <input id="f" type="number" value="25" min="1" style="width:55px">
 Break <input id="b" type="number" value="5" min="1" style="width:55px"> minutes</div>
<h3 id="mode">Focus 📚</h3><div id="t" style="font-size:64px;font-weight:800">25:00</div>
<button id="go">Start</button> <button id="re">Reset</button> <button id="sk">Skip</button>
<p>Focus sessions done: <b id="n">0</b></p></div>
<style>button{font-size:16px;padding:8px 18px;border:0;border-radius:10px;background:#f4c2cc;cursor:pointer}</style>
<script>
const $=i=>document.getElementById(i);
let fokus=true,sisa=1500,selesai=0,jalan=null,akhir=0,audio;
const durasi=()=>Math.max(1,+$(fokus?'f':'b').value||1)*60;
const tampil=()=>{$('t').textContent=String(Math.floor(sisa/60)).padStart(2,'0')+':'+String(sisa%60).padStart(2,'0')};
function stop(){clearInterval(jalan);jalan=null;$('go').textContent='Start'}
function ganti(){stop();fokus=!fokus;$('mode').textContent=fokus?'Focus 📚':'Break ☕';sisa=durasi();tampil()}
function bunyi(){const o=audio.createOscillator();o.connect(audio.destination);o.start();o.stop(audio.currentTime+0.8)}
$('go').onclick=()=>{
  if(jalan){stop();return}
  audio=audio||new AudioContext();akhir=Date.now()+sisa*1000;$('go').textContent='Pause';
  jalan=setInterval(()=>{sisa=Math.max(0,Math.round((akhir-Date.now())/1000));tampil();
    if(!sisa){bunyi();if(fokus)$('n').textContent=++selesai;ganti()}},250)};
$('re').onclick=()=>{stop();sisa=durasi();tampil()};
$('sk').onclick=ganti;
$('f').onchange=$('b').onchange=()=>{if(!jalan){sisa=durasi();tampil()}};
</script>
"""


def tgl_ujian(nama, awal):
    """Own exam date if filled in, otherwise the first day of the official window."""
    return date.fromisoformat(data["cpns"].get(nama) or awal)


@st.dialog("📝 Study note")
def catatan_belajar(hari):
    d = date.fromisoformat(hari)
    st.markdown(f"**{d:%A}, {d.day} {BULAN[d.month-1]} {d.year}**: {focus_today(d)}")
    notes = dict(data["cpns"].get("notes", {}))
    teks = st.text_area("Your notes", notes.get(hari, ""), height=220, key=f"note_{v}_{hari}")
    if st.button("Save note", type="primary", key=f"save_note_{hari}"):
        if teks.strip():
            notes[hari] = teks.strip()
        else:
            notes.pop(hari, None)
        data["cpns"] = {**data["cpns"], "notes": notes}
        refresh("Note saved")


@st.dialog("📝 Note")
def catatan_rutin(hari, hid, nama):
    st.markdown(f"**{nama}**")
    semua = data.setdefault("catatan_rutin", {})
    teks = st.text_area("Your note", semua.get(hari, {}).get(hid, ""), height=160, key=f"cr_{v}_{hari}_{hid}")
    if st.button("Save note", type="primary", key=f"save_cr_{hari}_{hid}"):
        if teks.strip():
            semua.setdefault(hari, {})[hid] = teks.strip()
        else:
            semua.get(hari, {}).pop(hid, None)
        refresh("Note saved")


SURAT = [(x.rsplit(" ", 1)[0], int(x.rsplit(" ", 1)[1])) for x in (
    "Al-Fatihah 7,Al-Baqarah 286,Ali 'Imran 200,An-Nisa 176,Al-Ma'idah 120,Al-An'am 165,Al-A'raf 206,Al-Anfal 75,At-Taubah 129,Yunus 109,Hud 123,Yusuf 111,Ar-Ra'd 43,Ibrahim 52,Al-Hijr 99,An-Nahl 128,Al-Isra 111,Al-Kahf 110,Maryam 98,Taha 135,Al-Anbiya 112,Al-Hajj 78,Al-Mu'minun 118,An-Nur 64,Al-Furqan 77,Asy-Syu'ara 227,An-Naml 93,Al-Qasas 88,Al-'Ankabut 69,Ar-Rum 60,Luqman 34,As-Sajdah 30,Al-Ahzab 73,Saba 54,Fatir 45,Yasin 83,As-Saffat 182,Sad 88,Az-Zumar 75,Gafir 85,Fussilat 54,Asy-Syura 53,Az-Zukhruf 89,Ad-Dukhan 59,Al-Jasiyah 37,Al-Ahqaf 35,Muhammad 38,Al-Fath 29,Al-Hujurat 18,Qaf 45,Az-Zariyat 60,At-Tur 49,An-Najm 62,Al-Qamar 55,Ar-Rahman 78,Al-Waqi'ah 96,Al-Hadid 29,Al-Mujadalah 22,Al-Hasyr 24,Al-Mumtahanah 13,As-Saff 14,Al-Jumu'ah 11,Al-Munafiqun 11,At-Tagabun 18,At-Talaq 12,At-Tahrim 12,Al-Mulk 30,Al-Qalam 52,Al-Haqqah 52,Al-Ma'arij 44,Nuh 28,Al-Jinn 28,Al-Muzzammil 20,Al-Muddassir 56,Al-Qiyamah 40,Al-Insan 31,Al-Mursalat 50,An-Naba 40,An-Nazi'at 46,'Abasa 42,At-Takwir 29,Al-Infitar 19,Al-Mutaffifin 36,Al-Insyiqaq 25,Al-Buruj 22,At-Tariq 17,Al-A'la 19,Al-Gasyiyah 26,Al-Fajr 30,Al-Balad 20,Asy-Syams 15,Al-Lail 21,Ad-Duha 11,Asy-Syarh 8,At-Tin 8,Al-'Alaq 19,Al-Qadr 5,Al-Bayyinah 8,Az-Zalzalah 8,Al-'Adiyat 11,Al-Qari'ah 11,At-Takasur 8,Al-'Asr 3,Al-Humazah 9,Al-Fil 5,Quraisy 4,Al-Ma'un 7,Al-Kausar 3,Al-Kafirun 6,An-Nasr 3,Al-Lahab 5,Al-Ikhlas 4,Al-Falaq 5,An-Nas 6").split(",")]
DETAIL = {"dzikir": r"dzikir|zikir|dhikr|\bdoa\b", "ngaji": r"ngaji|qur.?an|tilawah|tadarus",
          "buku": r"buku|book|membaca"}


def rutin_detail(jenis):
    """Daily routines that are filled in through a detail block instead of a plain checkbox."""
    return [h["id"] for h in data["habits"] if h["id"] != SHOLAT_ID and re.search(DETAIL[jenis], h["nama"], re.IGNORECASE)]


def detail_ibadah(key, cek, tempat_dzikir=None):
    semua = data.get("ibadah", {}).get(key, {})
    baru, selesai = dict(semua), {}
    if not mens(key):
        with tempat_dzikir or st.container():
            st.markdown("**📿 Dzikir + doa**")
            lama = semua.get("dzikir", {})
            isi = {}
            for kolom, w in zip(st.columns(5), WAKTU):
                isi[w] = kolom.selectbox(w, list(MATSURAT_PILIHAN), format_func=MATSURAT_PILIHAN.get,
                                         index=list(MATSURAT_PILIHAN).index(lama.get(w, "")), key=f"dz_{v}_{key}_{w}")
            if lama or any(isi.values()):
                baru["dzikir"], selesai["dzikir"] = isi, all(x == "done" for x in isi.values())

        st.markdown("**📖 Ngaji**")
        lama = semua.get("ngaji") or []
        if isinstance(lama, dict):  # older data holds a single surat
            lama = [lama]
        pilihan_ngaji = {"": "Choose...", "yes": "✅ Yes", "belum": "❌ Not yet"}
        jawab = semua.get("ngaji_jawab") or ("yes" if lama else "")
        ngaji = st.selectbox("Did you do ngaji today?", list(pilihan_ngaji), format_func=pilihan_ngaji.get,
                             index=list(pilihan_ngaji).index(jawab), key=f"nj_{v}_{key}")
        if ngaji != jawab:
            baru["ngaji_jawab"], selesai["ngaji"] = ngaji, ngaji == "yes" and bool(lama)
        isi, hapus = [], None
        if ngaji == "yes":
            n_key = f"ngn_{v}_{key}"
            jumlah = st.session_state.setdefault(n_key, max(len(lama), 1))
            for r in range(jumlah):
                ada = lama[r] if r < len(lama) else {}
                c1, c2, c3, c4 = st.columns([6, 2, 2, 1], vertical_alignment="bottom")
                no = c1.selectbox("Surat", range(len(SURAT)), index=ada.get("surat"), placeholder="Choose surat",
                                  format_func=lambda i: f"{i + 1}. {SURAT[i][0]}", key=f"ng_{v}_{key}_{r}")
                if no is not None:
                    pilihan = list(range(1, SURAT[no][1] + 1))
                    sama = ada.get("surat") == no
                    dari = c2.selectbox("From ayat", pilihan, index=ada["dari"] - 1 if sama else 0, key=f"nd_{v}_{key}_{r}_{no}")
                    sampai = c3.selectbox("To ayat", pilihan, index=ada["sampai"] - 1 if sama else 0, key=f"ns_{v}_{key}_{r}_{no}")
                    isi.append({"surat": no, "dari": dari, "sampai": sampai})
                    if sampai < dari:
                        st.warning("'To ayat' is smaller than 'From ayat'.")
                if (no is not None or jumlah > 1) and c4.button("🗑️", key=f"nh_{v}_{key}_{r}", help="Remove this surat"):
                    hapus = r
            if st.button("➕ Add another surat", key=f"nt_{v}_{key}", disabled=len(isi) < jumlah):
                st.session_state[n_key] = jumlah + 1
                st.rerun()
            if hapus is not None and hapus < len(isi):
                isi.pop(hapus)
            if isi:
                baru["ngaji"], selesai["ngaji"] = isi, all(x["sampai"] >= x["dari"] for x in isi)
            elif lama:
                baru.pop("ngaji", None)
                selesai["ngaji"] = False

    st.markdown("**📚 Read a book**")
    lama = semua.get("buku", {})
    pilihan = {"": "Choose...", "yes": "✅ Yes", "belum": "❌ Not yet"}
    awal = lama.get("baca") or ("yes" if lama.get("judul") else "")  # older data has no answer stored
    baca = st.selectbox("Did you read a book today?", list(pilihan), format_func=pilihan.get,
                        index=list(pilihan).index(awal), key=f"br_{v}_{key}")
    judul, hal = lama.get("judul", ""), lama.get("halaman", "")
    if baca == "yes":
        with st.form(f"buku_{v}_{key}", border=False):  # the button sends both boxes at once
            c1, c2, c3 = st.columns([6, 2, 2], vertical_alignment="bottom")
            judul = c1.text_input("Book title", judul, key=f"bj_{v}_{key}").strip()
            hal = c2.text_input("Pages", hal, placeholder="e.g. 10-25", key=f"bh_{v}_{key}").strip()
            c3.form_submit_button("Save book", use_container_width=True)
        if judul and hal:
            st.caption(f"Saved: {judul}, pages {hal}")
    if lama or baca:
        baru["buku"] = {"baca": baca, "judul": judul, "halaman": hal}
        selesai["buku"] = baca == "yes" and bool(judul and hal)

    st.markdown("**📌 Today focus**")
    st.caption(focus_today(date.fromisoformat(key)))
    lama = semua.get("fokus_teks", "")
    with st.form(f"fokus_{v}_{key}", border=False):  # the button makes sure the text is sent
        fokus = st.text_area("What did you do for today's focus?", lama, key=f"fk_{v}_{key}").strip()
        st.form_submit_button("Save focus")
    if fokus != lama:
        baru["fokus_teks"] = fokus
    if fokus:
        st.caption("Saved ✅")
    if baru != semua:
        data.setdefault("ibadah", {})[key] = baru
        for jenis, beres in selesai.items():
            if baru.get(jenis) != semua.get(jenis) or (jenis == "ngaji" and baru.get("ngaji_jawab") != semua.get("ngaji_jawab")):
                for i in rutin_detail(jenis):
                    cek.add(i) if beres else cek.discard(i)
        data["log"][key] = list(cek)
        save()
    if not mens(key) and hapus is not None:
        refresh("Surat removed")


def belum_diisi(key):
    """Blocks that still need input before the day can be saved as complete."""
    aktif = set(ids_hari(key))
    rec = data["sholat"].get(key, {})
    isi = data.get("ibadah", {}).get(key, {})
    kurang = [] if isi.get("fokus_teks") else ["Today focus"]
    if SHOLAT_ID in aktif:
        kurang += [f"Sholat {w}" for w in WAKTU if not rec.get(w)]
    if MATSURAT_ID in aktif:
        kurang += [f"Al-Ma'tsurat {w}" for w in MATSURAT if not rec.get(w)]
    if aktif & set(rutin_detail("dzikir")):
        kurang += [f"Dzikir + doa {w}" for w in WAKTU if not isi.get("dzikir", {}).get(w)]
    if aktif & set(rutin_detail("ngaji")) and isi.get("ngaji_jawab") != "belum":
        ngaji = isi.get("ngaji") or []
        ngaji = [ngaji] if isinstance(ngaji, dict) else ngaji
        if not ngaji or any(x["sampai"] < x["dari"] for x in ngaji):
            kurang.append("Ngaji")
    if aktif & set(rutin_detail("buku")):
        buku = isi.get("buku", {})
        if buku.get("baca") == "belum":
            kosong = []
        elif not (buku.get("baca") or buku.get("judul")):
            kurang.append("Read a book")
            kosong = []
        else:
            kosong = [n for n, k in (("Book title", "judul"), ("Pages", "halaman")) if not buku.get(k)]
        if kosong:
            kurang.append(f"Read a book ({' and '.join(kosong)} still empty)")
    return kurang


def tahap():
    """Result of each stage. A stage stays locked (None) until the one before it is passed."""
    c = data["cpns"]
    adm = c.get("admin", "Waiting")
    skd = c.get("skd_hasil", "Waiting") if adm == "Passed" else None
    skb = c.get("skb_hasil", "Waiting") if skd == "Passed" else None
    return {"Administration": adm, "SKD": skd, "SKB": skb}


def cpns_sesi(d):
    """CPNS session for a date, or None on Sundays and when there is nothing left to prepare."""
    skd, skb = tgl_ujian("skd", "2027-02-02"), tgl_ujian("skb", "2027-03-30")
    hasil = tahap().values()
    if "Not passed" in hasil or tahap()["SKB"] == "Passed" or d > skb or d.weekday() == 6:
        return None
    if d == skd and tahap()["SKD"] != "Passed":
        return "SKD exam day 💪"
    if d > skd or d == skb or tahap()["SKD"] == "Passed":
        return "SKB exam day 💪" if d == skb else ["SKB: materi", "SKB: latihan soal"][d.weekday() % 2]
    if (skd - d).days <= 7:
        return ["SKD: tryout", "SKD: bahas soal yang salah"][d.weekday() % 2]
    sesi = ["TWK", "TIU", "SKB", "TKP", "SKB", "Tryout SKD + review"][d.weekday()]
    fase = "materi dasar" if d < date(2027, 1, 11) else "latihan soal"
    return sesi if "Tryout" in sesi else f"{sesi}: {fase}"


def focus_today(d):
    """Own plan for that date if there is one, otherwise the automatic one."""
    return data["cpns"].get("plan", {}).get(d.isoformat()) or rencana_otomatis(d)


def rencana_otomatis(d):
    if d.weekday() == 6:
        return "Other learning first (coding / reading). CPNS only if you still have energy"
    sesi = cpns_sesi(d)
    if sesi is None:
        return ["English", "Coding", "English", "Coding", "Career / MT prep", "Read a book"][d.weekday()]
    return f"CPNS, {sesi} + English 15-30 min"


def menit(mulai, akhir):
    """Minutes between two HH:MM strings (also works past midnight)."""
    if not (mulai and akhir):
        return 0
    (a, b), (c, d) = (map(int, x.split(":")) for x in (mulai, akhir))
    return ((c * 60 + d) - (a * 60 + b)) % 1440


def lama(m):
    return f"{m // 60} jam {m % 60} menit"


def jam(x):
    return x.strftime("%H:%M") if x else ""


def countdown():
    end = date(YEAR, 12, 31)
    if today < date(YEAR, 1, 1):
        q = 0
    else:
        q = min((today.month - 1) // 3, 3)
    q_start, q_end = q_range(YEAR, q)
    a, b = st.columns(2)
    with a:
        sisa = max((end - today).days, 0)
        card(f"⏳ Until 31 December {YEAR}", f"{sisa} days")
    with b:
        sisa_q = max((q_end - today).days, 0)
        note = f" · starts in {(q_start - today).days} days" if today < q_start else ""
        card(f"🍵 Until {QS[q]} ends ({q_end.day} {BULAN[q_end.month-1]}){note}", f"{sisa_q} days", warna="green")


def card(judul, nilai, pct=None, warna=""):
    bar = "" if pct is None else f'<div class="bar"><div style="width:{pct*100:.0f}%"></div></div>'
    st.markdown(f'<div class="card {warna}"><div>{judul}</div><div class="big">{nilai}</div>{bar}</div>',
                unsafe_allow_html=True)


def bar_chart(x, y, warna, horizontal=False, tinggi=300):
    persen = [round(v * 100) for v in y]
    fig = go.Figure(go.Bar(
        x=persen if horizontal else x, y=x if horizontal else persen,
        orientation="h" if horizontal else "v", marker_color=warna,
        text=[f"{p}%" for p in persen], textposition="outside", cliponaxis=False))
    fig.update_layout(height=tinggi, margin=dict(l=10, r=30, t=20, b=10), paper_bgcolor="rgba(0,0,0,0)",
                      plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK))
    if horizontal:
        fig.update_xaxes(range=[0, 112], visible=False)
        fig.update_yaxes(autorange="reversed")
    else:
        fig.update_yaxes(range=[0, 112], visible=False)
    st.plotly_chart(fig, config={"displayModeBar": False})


JENIS = ["Daily", "Monthly", "Quarterly"]
QUOTES = [
    "Not every good thing has to be planned first. 🌷",
    "A small step is still a step. You are moving.",
    "What feels normal today may be something you once prayed for.",
    "Slow does not mean left behind. 🍵",
    "Celebrate yourself, even for wins only you know about.",
    "Flowers don't rush, yet they still bloom. 🌸",
    "Today doesn't have to be perfect to matter.",
]

def periode(e):
    d = date.fromisoformat(e["tanggal"])
    if e["jenis"] == "Daily":
        return f"{d.day} {BULAN[d.month-1]} {d.year}"
    if e["jenis"] == "Monthly":
        return f"{BULAN[d.month-1]} {d.year}"
    return f"Q{(d.month-1)//3+1} {d.year}"


def nama_area(a):
    return f"{AREAS[a][1]} {AREAS[a][0]}" if a in AREAS else "✨ Other"


def daftar_wins(items, hapus=False):
    for e in sorted(items, key=lambda x: x["tanggal"], reverse=True):
        with st.container(border=True):
            st.markdown(f"**{e['judul']}**")
            st.caption(f"{e['jenis']} · {periode(e)} · {nama_area(e['area'])}")
            if menit(e.get("mulai"), e.get("akhir")):
                st.caption(f"⏱️ {e['mulai']}-{e['akhir']}, {lama(menit(e['mulai'], e['akhir']))}")
            if e["cerita"]:
                st.write(e["cerita"])
            if hapus and st.button("Delete", key=f"del_{v}_{e['id']}"):
                data["extra"] = [x for x in data["extra"] if x["id"] != e["id"]]
                refresh("Entry deleted")


def tambahan(jenis, awal):
    st.divider()
    st.markdown("**✨ Extra: little wins beyond the routine**")
    with st.form(f"win_{v}_{jenis}_{awal}"):
        judul = st.text_input("What did you manage to do?", key=f"wj_{v}_{jenis}_{awal}")
        a, b = st.columns(2)
        area = a.selectbox("Area", list(AREAS) + ["XX"], format_func=nama_area, key=f"wa_{v}_{jenis}_{awal}")
        tgl = b.date_input("Date", awal, format="DD/MM/YYYY", key=f"wt_{v}_{jenis}_{awal}")
        c, d = st.columns(2)
        mulai = c.time_input("Start", None, step=300, key=f"wm_{v}_{jenis}_{awal}")
        akhir = d.time_input("End", None, step=300, key=f"we_{v}_{jenis}_{awal}")
        cerita = st.text_area("Short story (optional)", key=f"wc_{v}_{jenis}_{awal}")
        if st.form_submit_button("Save to the jar 🫙", type="primary"):
            if not judul.strip():
                st.error("Please add a title.")
            else:
                data["extra"].append({"id": f"w{datetime.now():%y%m%d%H%M%S%f}", "jenis": jenis,
                                      "tanggal": tgl.isoformat(), "judul": judul.strip(),
                                      "area": area, "cerita": cerita.strip(),
                                      "mulai": jam(mulai), "akhir": jam(akhir)})
                refresh("Yay, one win saved!")
    wins = [e for e in data["extra"] if e["jenis"] == jenis]
    if wins:
        with st.expander(f"{jenis} wins so far ({len(wins)})"):
            daftar_wins(wins, hapus=True)


FINANCE_AWAL = {
    "saving": [{"nama": "Krom", "rp": 11386564}, {"nama": "JAGO", "rp": 200000}, {"nama": "CASH", "rp": 200000}],
    "aset": [{"nama": "Cincin", "rp": 3820000}, {"nama": "Investment", "rp": 0}],
    "goals": [{"nama": "HP IP 15 (basic/pro)", "rp": 11000000, "kapan": "Feb'27"},
              {"nama": "Laptop", "rp": 10000000, "kapan": "Des'27"},
              {"nama": "Tabungan", "rp": 50000000, "kapan": "Des'27"}],
    "debt": [{"nama": "Ayah", "rp": 1500000}],
    "target": 25000000, "kapan": "Feb'27",
}


def rp(n):
    return f"Rp {n:,.0f}".replace(",", ".")


def angka(n):
    return f"{n:,.0f}".replace(",", ".")


def hitung(teks):
    """Turn '=11.386.564-150.000' or '3*25000' into a number. None if it is not a valid sum."""
    t = re.sub(r"rp|=|\s", "", teks.lower())
    t = re.sub(r"(?<=\d)[.,](?=\d{3}(?!\d))", "", t).replace(",", ".")  # thousands separators
    ops = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul, ast.Div: operator.truediv}

    def nilai(n):
        if isinstance(n, ast.Constant) and type(n.value) in (int, float):
            return n.value
        if isinstance(n, ast.BinOp) and type(n.op) in ops:
            return ops[type(n.op)](nilai(n.left), nilai(n.right))
        if isinstance(n, ast.UnaryOp) and isinstance(n.op, (ast.UAdd, ast.USub)):
            return nilai(n.operand) * (-1 if isinstance(n.op, ast.USub) else 1)
        raise ValueError
    try:
        hasil = round(nilai(ast.parse(t or "0", mode="eval").body))
    except (ValueError, SyntaxError, ZeroDivisionError, OverflowError, RecursionError):
        return None
    return hasil if hasil >= 0 else None


def tabel(judul, kunci, f, label_total=None, tambah=0):
    """Editable table that saves as soon as a cell changes."""
    st.markdown(f"**{judul}**")
    kolom = ["nama", "rp"] + (["kapan"] if kunci == "goals" else [])
    tampil = [{**x, "rp": rp(x["rp"])} for x in f[kunci]]
    edit = st.data_editor(
        pd.DataFrame(tampil, columns=kolom, dtype=str), num_rows="dynamic", hide_index=True,
        use_container_width=True, key=f"fin_{v}_{kunci}", column_config={
            "nama": st.column_config.TextColumn("Item"), "kapan": st.column_config.TextColumn("When"),
            "rp": st.column_config.TextColumn("Amount")})
    mentah = [{k: x[k] if isinstance(x[k], str) else "" for k in kolom} for x in edit.to_dict("records")]
    mentah = [x for x in mentah if x["nama"].strip()]
    baru, salah = [], None
    for i, x in enumerate(mentah):
        n = hitung(x["rp"])
        if n is None:
            salah, n = x["rp"], f[kunci][i]["rp"] if i < len(f[kunci]) else 0
        baru.append({**x, "rp": n})
    if mentah != tampil:
        data["finance"] = {**f, kunci: baru}
        refresh(f"Cannot calculate: {salah}" if salah else "Finance saved")
    if label_total:
        st.markdown(f"{label_total}: **{rp(tambah + sum(x['rp'] for x in baru))}**")


def finance():
    f = data.get("finance") or FINANCE_AWAL
    total = sum(x["rp"] for x in f["saving"])
    hutang = sum(x["rp"] for x in f["debt"])
    st.subheader("💰 Finance")
    st.caption("Click a cell to edit. You can type a sum such as =200.000+50.000 (+ - * / and brackets).")
    a, b = st.columns(2)
    with a:
        tabel("✨ Total savings", "saving", f, "Total")
    with b:
        tabel("✨ Other assets", "aset", f, "Total asset (incl. savings)", total)
        st.caption(f"Account should be {rp(total + hutang)} (savings + debt)")
    persen = total / f["target"] if f["target"] else 0
    st.progress(min(persen, 1.0), text=f"**Level to nearest goal: {persen:.0%}** of {rp(f['target'])} by {f['kapan']}")
    kurang = f["target"] - total
    if kurang > 0:
        st.markdown(f"💸 Still **{rp(kurang)}** to reach your target")
    elif f["target"]:
        st.markdown("🎉 Target reached!")
    st.caption("Harus punya tabungan 2 kali lipat dari harga barang")
    c1, c2 = st.columns(2)
    ketik = {"target": c1.text_input("Nearest goal target", rp(f["target"]), key=f"tar_{v}")}
    lain = {"kapan": c2.text_input("Target month", f["kapan"], key=f"kpn_{v}")}
    for k, teks in ketik.items():
        n = hitung(teks)
        lain[k] = f[k] if n is None else n
    if any(ketik[k] != rp(f[k]) for k in ketik) and all(lain[k] == f[k] for k in lain):
        refresh("Amount format updated")  # same value typed another way: show it as rupiah again
    if any(lain[k] != f[k] for k in lain):
        data["finance"] = {**f, **lain}
        refresh("Finance saved")
    a, b = st.columns(2)
    with a:
        tabel("Detail goals 26-27", "goals", f)
    with b:
        tabel("Debt", "debt", f, "Total")


def teks_tanggal(x):
    """YYYY-MM-DD from whatever the table returns (date, timestamp or text); today if empty."""
    return str(x)[:10] if pd.notna(x) and str(x).strip() else today.isoformat()


def teks_jam(x):
    """HH:MM from whatever the table returns (time, timestamp or text); "" if empty."""
    cocok = re.search(r"\d{2}:\d{2}", str(x)) if pd.notna(x) else None
    return cocok.group() if cocok else ""


def lama_jam(m):
    return f"{m // 60} jam {m % 60} menit"


def pisah(*bagian):
    """Split text into (link, note): the first web address is the link, everything else is the note."""
    teks = " ".join(b.strip() for b in bagian if isinstance(b, str) and b.strip())
    cocok = re.search(r"(?:https?://|www\.)\S+|(?<![\w@.])(?:[\w-]+\.)+(?:com|id|org|net|co|io|ly|gl|be|me|app|link|info|ai)\b(?:[/?]\S*)?",
                      teks, re.IGNORECASE)
    if not cocok:
        return "", teks
    link = cocok.group()
    if not link.lower().startswith(("http://", "https://")):
        link = "https://" + link
    return link, (teks[:cocok.start()] + teks[cocok.end():]).strip()


def planning():
    st.caption("Type the to do first, then fill in the rest. Changes save automatically.")
    lama = data.get("planning", [])
    tampil = [{"date": date.fromisoformat(x["date"]), "todo": x["todo"],
               "start": datetime.strptime(x["start"], "%H:%M").time() if x["start"] else None,
               "end": datetime.strptime(x["end"], "%H:%M").time() if x.get("end") else None,
               **dict(zip(("link", "note"), pisah(x.get("link"), x["note"]))), "done": x["done"],
               "total": lama_jam(menit(x["start"], x.get("end"))) if x.get("end") and x["start"] else ""} for x in lama]
    edit = st.data_editor(
        pd.DataFrame(tampil, columns=["date", "todo", "start", "end", "total", "link", "note", "done"]), num_rows="dynamic",
        hide_index=True, use_container_width=True, key=f"plan_in_{v}", column_config={
            "date": st.column_config.DateColumn("Date", default=today, format="DD/MM/YYYY"),
            "todo": st.column_config.TextColumn("To do", width="large"),
            "start": st.column_config.TimeColumn("Start", format="HH:mm"),
            "end": st.column_config.TimeColumn("End", format="HH:mm"),
            "total": st.column_config.TextColumn("Total", disabled=True),
            "link": st.column_config.LinkColumn("Link", width="medium"),
            "note": st.column_config.TextColumn("Note", width="large"),
            "done": st.column_config.CheckboxColumn("Done", default=False)})
    baru = []
    for x in edit.to_dict("records"):
        if not (isinstance(x["todo"], str) and x["todo"].strip()):
            continue
        baru.append({"date": teks_tanggal(x["date"]),
                     "todo": x["todo"].strip(), "start": teks_jam(x["start"]),
                     "end": teks_jam(x["end"]),
                     **dict(zip(("link", "note"), pisah(x["link"], x["note"]))),
                     "done": bool(x["done"]) if pd.notna(x["done"]) else False})
    if baru != lama:
        data["planning"] = baru
        refresh("Planning saved")
    per_hari = {}
    for x in lama:
        per_hari[x["date"]] = per_hari.get(x["date"], 0) + menit(x["start"], x.get("end"))
    for iso, m in sorted(per_hari.items()):
        if m and iso >= today.isoformat():
            d = date.fromisoformat(iso)
            st.markdown(f"⏱️ {d.day} {BULAN[d.month-1]} {d.year}: **{lama_jam(m)}**")


def hari_ini_dashboard():
    kiri, kanan = st.columns(2)
    with kiri.container(border=True):
        st.markdown("**📌 Today focus**")
        st.write(focus_today(today))
    with kanan.container(border=True):
        st.markdown("**📝 What to do**")
        # everything from the Planning tab: today and later, plus unfinished items from earlier days
        iso = today.isoformat()
        daftar = [x for x in data.get("planning", []) if x["date"] >= iso or not x["done"]]
        for i, x in sorted(enumerate(daftar), key=lambda p: (p[1]["date"], p[1]["start"] or "99")):
            d = date.fromisoformat(x["date"])
            link = pisah(x.get("link"), x["note"])[0].replace("(", "%28").replace(")", "%29")
            teks = " ".join(t for t in (f"**{d.day} {BULAN[d.month-1]}**,", x["start"], x["todo"]) if t)
            kol_teks, kol_link = st.columns([9, 1], vertical_alignment="center")
            centang = kol_teks.checkbox(teks, x["done"], key=f"td_{v}_{i}")
            if link:
                kol_link.markdown(f"[🔗]({link})")  # outside the checkbox so it always shows
            if centang != x["done"]:
                x["done"] = centang
                refresh("Updated")
        total = sum(menit(x["start"], x.get("end")) for x in daftar if x["date"] == iso)
        if total:
            st.markdown(f"⏱️ Total today: **{lama_jam(total)}**")
        if not daftar:
            st.caption("Nothing planned yet. Add it in Check-in, on the Planning tab.")


MOODS = ["🥰 Happy", "😊 Good", "😌 Calm", "😐 Okay", "😮‍💨 Tired", "😟 Anxious", "😢 Sad"]
PROMPTS = {
    "syukur": "🌷 Today I'm grateful for...",
    "cerita": "📝 My day",
    "pelajaran": "💡 What I learned",
    "besok": "🍵 One good thing for tomorrow",
    "bebas": "✏️ Free writing, anything you like",
}

def label(code):
    return f"{code} · {data['goals'][code]['nama']}"


# ---------- callbacks: save right away ----------
def ubah(daftar, item_id, field, key):
    d = load()
    value = st.session_state[key]
    if isinstance(value, str) and field in ("task", "kr"):
        value = value.strip()
        if not value:
            return
    for x in d[daftar]:
        if x["id"] == item_id:
            x[field] = value
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")


def hapus_item(daftar, item_id):
    d = load()
    d[daftar] = [x for x in d[daftar] if x["id"] != item_id]
    FILE.write_text(json.dumps(d, ensure_ascii=False, indent=1), encoding="utf-8")
    st.session_state.pesan = "Deleted"


SEP = " • "
GRID_Q = ["Plan"] + QS
GRID_COLS = ["plan", "q1", "q2", "q3", "q4"]


def poin(teks):
    """Split a cell into points (separated by • or a new line)."""
    return [p.strip() for p in teks.replace("\n", "•").split("•") if p.strip()]


def area_label(code):
    a = AREAS.get(code[:2])
    return f"{a[1]} {a[0]}" if a else "✨ Other"


def html_list(items):
    return "".join(f"<li>{'✅ ' if done else ''}{html.escape(text)}</li>" for text, done in items)


def plan_preview():
    """Read-only version of the table: every point on its own line, ✅ = done."""
    head = ["Area & Vision", "Goal", "Action Plan", "Q1 (Jan-Mar)", "Q2 (Apr-Jun)", "Q3 (Jul-Sep)",
            "Q4 (Oct-Dec)", "Key Results"]
    rows = ""
    for a, (area, icon, vision) in AREAS.items():
        codes = [c for c in data["goals"] if c.startswith(a)]
        for n, code in enumerate(codes):
            g = data["goals"][code]
            rows += "<tr>"
            if n == 0:
                rows += f'<td rowspan="{len(codes)}"><b>{icon} {area}</b><br><i>{html.escape(vision)}</i></td>'
            rows += f"<td><b>{'🏆' if g['selesai'] else '⬜'} {code}</b><br>{html.escape(g['nama'])}</td>"
            for q in GRID_Q:
                items = [(t["task"], t["done"]) for t in data["tasks"] if t["goal"] == code and t["q"] == q]
                rows += f"<td><ol>{html_list(items)}</ol></td>"
            krs = [(k["kr"], kr_pct(k) >= 1) for k in data["krs"] if k["goal"] == code]
            rows += f"<td><ol>{html_list(krs)}</ol></td></tr>"
    other = [c for c in data["goals"] if c[:2] not in AREAS]
    for code in other:
        g = data["goals"][code]
        rows += f"<tr><td><b>✨ Other</b></td><td><b>{'🏆' if g['selesai'] else '⬜'} {code}</b><br>{html.escape(g['nama'])}</td>"
        for q in GRID_Q:
            items = [(t["task"], t["done"]) for t in data["tasks"] if t["goal"] == code and t["q"] == q]
            rows += f"<td><ol>{html_list(items)}</ol></td>"
        krs = [(k["kr"], kr_pct(k) >= 1) for k in data["krs"] if k["goal"] == code]
        rows += f"<td><ol>{html_list(krs)}</ol></td></tr>"
    ths = "".join(f"<th>{h}</th>" for h in head)
    st.markdown(f'<div class="plan"><table><tr>{ths}</tr>{rows}</table></div>', unsafe_allow_html=True)


def simpan_plan(records):
    """Rebuild goals, action plan items and key results from the edited table.
    Items whose text did not change keep their done status, target and progress."""
    old_tasks, old_krs = data["tasks"], data["krs"]
    goals, tasks, krs, dipakai = {}, [], [], set()
    for r in records:
        code = r["code"].strip().upper() if isinstance(r["code"], str) else ""
        nama = r["goal"].strip() if isinstance(r["goal"], str) else ""
        if not code or not nama or code in goals:
            continue
        selesai = bool(r["done"]) if pd.notna(r["done"]) else False
        goals[code] = {**data["goals"].get(code, {}), "nama": nama, "selesai": selesai}
        if not selesai:
            goals[code]["done_date"] = ""
        for q, col in zip(GRID_Q, GRID_COLS):
            for teks in poin(r[col] if isinstance(r[col], str) else ""):
                lama = next((t for t in old_tasks if t["id"] not in dipakai and t["goal"] == code
                             and t["q"] == q and t["task"] == teks), None)
                if lama:
                    dipakai.add(lama["id"])
                    tasks.append(lama)
                else:
                    tasks.append({"id": f"t{datetime.now():%y%m%d%H%M%S%f}{len(tasks)}", "goal": code, "q": q,
                                  "task": teks, "done": False})
        for teks in poin(r["kr"] if isinstance(r["kr"], str) else ""):
            lama = next((k for k in old_krs if k["id"] not in dipakai and k["goal"] == code and k["kr"] == teks), None)
            if lama:
                dipakai.add(lama["id"])
                krs.append(lama)
            else:
                krs.append({"id": f"k{datetime.now():%y%m%d%H%M%S%f}{len(krs)}", "goal": code, "kr": teks,
                            "target": 0, "capaian": 0, "satuan": "", "done": False})
    data.update(goals=goals, tasks=tasks, krs=krs)
    for item in data["habits"] + data["routines"]["monthly"] + data["routines"]["quarterly"]:
        if item.get("goal") not in goals:
            item["goal"] = ""


def plan_grid():
    """Whole plan as one table: one goal per row, editable, with a done checkbox in the first column."""
    codes = list(data["goals"])
    n = sum(g["selesai"] for g in data["goals"].values())
    st.progress(n / max(len(codes), 1), text=f"**Goals done: {n}/{len(codes)}**")
    with st.expander("👀 Preview (every point on its own line, ✅ = done)", expanded=True):
        plan_preview()

    st.markdown("**✏️ Edit table**")
    df = pd.DataFrame([{
        "done": data["goals"][c]["selesai"], "code": c, "area": area_label(c), "goal": data["goals"][c]["nama"],
        **{col: SEP.join(t["task"] for t in data["tasks"] if t["goal"] == c and t["q"] == q)
           for q, col in zip(GRID_Q, GRID_COLS)},
        "kr": SEP.join(k["kr"] for k in data["krs"] if k["goal"] == c)} for c in codes],
        columns=["done", "code", "area", "goal"] + GRID_COLS + ["kr"])
    cfg = {"done": st.column_config.CheckboxColumn("✔", default=False, width="small"),
           "code": st.column_config.TextColumn("Code", width="small", required=True),
           "area": st.column_config.TextColumn("Area", width="medium"),
           "goal": st.column_config.TextColumn("Goal", width="large", required=True),
           "plan": st.column_config.TextColumn("Action Plan", width="large"),
           "q1": st.column_config.TextColumn("Q1 (Jan-Mar)", width="large"),
           "q2": st.column_config.TextColumn("Q2 (Apr-Jun)", width="large"),
           "q3": st.column_config.TextColumn("Q3 (Jul-Sep)", width="large"),
           "q4": st.column_config.TextColumn("Q4 (Oct-Dec)", width="large"),
           "kr": st.column_config.TextColumn("Key Results", width="large")}
    edit = st.data_editor(df, num_rows="dynamic", hide_index=True, column_config=cfg, disabled=["area"],
                          key=f"plan_{v}")
    st.caption("Double-click a cell to edit. One goal per row. Separate points inside a cell with • . "
               "Tick ✔ when a goal is done. Add a goal in the empty line at the bottom (give it a new Code like "
               "CA-03, the first 2 letters pick the area). Don't change the Code of an existing goal. "
               "Select a row and press Delete to remove a goal. Numeric targets are set in ✏️ Update progress.")
    if st.button("💾 Save table", type="primary"):
        simpan_plan(edit.to_dict("records"))
        refresh("Table saved")


cek_password()
data = load()
today = datetime.now(ZoneInfo("Asia/Jakarta")).date()
v = st.session_state.get("v", 0)
if "pesan" in st.session_state:
    st.toast(st.session_state.pop("pesan"), icon="🍓")

info = f"📅 Today is {today:%A}, {today.day} {today:%B %Y}"
st.markdown(f'<div class="hero"><h1>🍓 My {YEAR} Goals 🍵</h1><p>{info}</p></div>', unsafe_allow_html=True)


# ---------- pages ----------
ICONS = {"Dashboard": "🏠", "Check-in": "✅", "CPNS": "📝", "Goals & Key Results": "🎯", "Action Plan": "🗓️",
         "Progress": "📈", "Journal": "📔", "Backup": "💾"}
page = st.radio("Menu", list(ICONS), horizontal=True, label_visibility="collapsed", key="menu",
                format_func=lambda x: f"{ICONS[x]} {x}")

# register the detail blocks as routines so they show up in Progress
ada = {h["id"] for h in data["habits"]}
for hid, nama, goal, jenis in ((MATSURAT_ID, "Al-Ma'tsurat Pagi & Petang", "FT-02", None),
                               ("dzikir", "Dzikir + doa", "FT-02", "dzikir"),
                               ("ngaji", "Ngaji", "FT-01", "ngaji"), ("buku", "Baca buku", "PS-03", "buku")):
    if hid not in ada and not (jenis and rutin_detail(jenis)):
        data["habits"].append({"id": hid, "nama": nama, "goal": goal})

if page == "Dashboard":
    countdown()
    plan, recap = st.tabs(["🎯 Overview", "📊 Quarter Recap"])
    with plan:
        if today.weekday() == 4:  # Friday
            st.success("🤲 **Jumat berkah!** Jangan lupa sedekah hari ini.")
        hari_ini_dashboard()
        codes = list(data["goals"])
        hari_ini = data["log"].get(today.isoformat(), [])
        ids = ids_hari(today.isoformat())
        n_hari = sum(i in hari_ini for i in ids)
        c1, c2, c3, c4 = st.columns(4)
        total = rata([goal_pct(c) for c in codes])
        with c1:
            card("🎯 2027 progress", f"{total:.0%}", total)
        with c2:
            done = sum(t["done"] for t in data["tasks"])
            card("✅ Action plan", f"{done}/{len(data['tasks'])}", done / max(len(data["tasks"]), 1), "green")
        with c3:
            card("🌸 Today's habits", f"{n_hari}/{len(ids)}", n_hari / max(len(ids), 1))
        with c4:
            card("🏆 Goals achieved", f"{sum(g['selesai'] for g in data['goals'].values())}/{len(codes)}", warna="green")

        kiri, kanan = st.columns(2)
        with kiri:
            st.subheader("Progress by area")
            nama = [f"{ic} {n}" for n, ic, _ in AREAS.values()]
            nilai = [rata([goal_pct(c) for c in codes if c.startswith(a)]) for a in AREAS]
            bar_chart(nama, nilai, [PINK, MATCHA, PINK, MATCHA, PINK], horizontal=True, tinggi=400)
        with kanan:
            q_now = 0 if today.year < YEAR else (today.month - 1) // 3
            st.subheader(f"{QS[q_now]} focus: still to do")
            todo = [t for t in data["tasks"] if t["q"] == QS[q_now] and not t["done"]]
            with st.container(height=400):
                for t in todo:
                    st.markdown(f"- **{data['goals'][t['goal']]['nama']}**: {t['task']}")
                if not todo:
                    st.success("All action items for this quarter are done! 🎉")
        finance()

        st.subheader("By area: plan and little wins 🌷")
        st.markdown(f"*{QUOTES[today.toordinal() % len(QUOTES)]}*")
        for a in list(AREAS) + ["XX"]:
            wins = [e for e in data["extra"] if (e["area"] if e["area"] in AREAS else "XX") == a]
            goals = [c for c in codes if (c[:2] if c[:2] in AREAS else "XX") == a]
            if not (wins or goals):
                continue
            persen = f"{rata([goal_pct(c) for c in goals]):.0%} on plan, " if goals else ""
            with st.expander(f"{nama_area(a)}: {persen}{len(wins)} little wins"):
                for c in goals:
                    st.progress(goal_pct(c), text=f"{label(c)}: {goal_pct(c):.0%}")
                daftar_wins(wins)

        if data.get("plan_version") != 2:
            st.info("You still have the old plan. Go to Backup to switch to your new table.")

    with recap:
        i = st.selectbox("Quarter", range(4), index=0 if today.year < YEAR else (today.month - 1) // 3,
                         format_func=lambda x: f"{QS[x]} {YEAR}")
        achieved, tasks = quarter_recap(i)
        done = [t for t in tasks if t["done"]]
        a, b, c = st.columns(3)
        with a:
            card("🏆 Goals achieved", len(achieved))
        with b:
            card("✅ Action items done", f"{len(done)}/{len(tasks)}", len(done) / max(len(tasks), 1), "green")
        with c:
            card("🌸 Daily habit consistency", f"{habit_pct(*q_range(YEAR, i)):.0%}")
        st.markdown(f"**Goals achieved in {QS[i]}**")
        for code in achieved:
            st.markdown(f"- 🏆 {label(code)}")
        if not achieved:
            st.caption("None yet. Mark a goal as achieved on the Goals & Key Results page.")
        st.markdown("**Action items completed**")
        for t in done:
            st.markdown(f"- {data['goals'][t['goal']]['nama']}: {t['task']}")
        if not done:
            st.caption("Nothing ticked yet.")

elif page == "Check-in":
    daily, rencana, monthly, quarterly = st.tabs(["☀️ Daily", "📝 Planning", "🗓️ Monthly", "🌸 Quarterly"])
    with rencana:
        planning()
    with daily:
        tgl = st.date_input("Date", today, max_value=today, format="DD/MM/YYYY")
        key = tgl.isoformat()
        st.info(f"Today's focus ({tgl:%A}): **{focus_today(tgl)}**")
        cek = set(data["log"].get(key, []))
        cek = set(data["log"].get(key, []))
        tempat_dzikir = None
        ada_sholat = SHOLAT_ID in {h["id"] for h in data["habits"] if aktif_pada(h, key)}
        if ada_sholat:
            st.markdown("**Prayer**")
            rec = data["sholat"].get(key, {})
            mode = st.selectbox("Today I am on", list(MODE), format_func=MODE.get,
                                index=list(MODE).index(rec.get("mode", "sholat")), key=f"mode_{v}_{key}")
            isi = {w: rec.get(w, "") for w in WAKTU + MATSURAT}
            if mode == "sholat":
                for kolom, w in zip(st.columns(5), WAKTU):
                    isi[w] = kolom.selectbox(w, list(STATUS), format_func=STATUS.get,
                                             index=list(STATUS).index(isi[w]), key=f"s_{v}_{key}_{w}")
            else:
                st.caption("Period day: prayer is not counted, so your percentage won't drop.")
            tempat_dzikir = st.container()  # filled by detail_ibadah: sholat, dzikir, then Al-Ma'tsurat
            st.markdown("**Al-Ma'tsurat Pagi & Petang**")
            for kolom, w in zip(st.columns(2), MATSURAT):
                isi[w] = kolom.selectbox(w, list(MATSURAT_PILIHAN), format_func=MATSURAT_PILIHAN.get,
                                         index=list(MATSURAT_PILIHAN).index(isi[w]), key=f"mt_{v}_{key}_{w}")
            baru_rec = {"mode": mode, **isi}
            # only save once something is chosen, so older ticks are not erased
            if baru_rec != rec and (rec or mode == "mens" or any(isi.values())):
                data["sholat"][key] = baru_rec
                cek.discard(SHOLAT_ID)
                cek.discard(MATSURAT_ID)
                if all(isi[w] == "done" for w in MATSURAT):
                    cek.add(MATSURAT_ID)
                if mode == "sholat" and all(isi[w] in ("tepat", "qada") for w in WAKTU):
                    cek.add(SHOLAT_ID)
                data["log"][key] = list(cek)
                save()
        detail_ibadah(key, cek, tempat_dzikir)
        st.markdown("**Other routines**")
        baru = [SHOLAT_ID] if ada_sholat and SHOLAT_ID in cek and not mens(key) else []
        lain = [h for h in data["habits"] if h["id"] not in (SHOLAT_ID, MATSURAT_ID) and h["id"] in ids_hari(key)]
        if MATSURAT_ID in cek and MATSURAT_ID in ids_hari(key):
            baru.append(MATSURAT_ID)
        notes = data.get("catatan_rutin", {}).get(key, {})
        berdetail = {i for jenis in DETAIL for i in rutin_detail(jenis)}
        baru += [h["id"] for h in lain if h["id"] in berdetail and h["id"] in cek]
        for h in [h for h in lain if h["id"] not in berdetail]:
            c1, c2 = st.columns([9, 1], vertical_alignment="center")
            if c1.checkbox(h["nama"], value=h["id"] in cek, key=f"h_{v}_{key}_{h['id']}"):
                baru.append(h["id"])
            if h["id"] in notes:
                c1.caption(notes[h["id"]])
            if c2.button("🗒️" if h["id"] in notes else "➕", key=f"nr_{key}_{h['id']}", help="Note"):
                catatan_rutin(key, h["id"], h["nama"])
        rencana_hari = [x for x in data.get("planning", []) if x["date"] == key]
        if rencana_hari:
            st.markdown("**📝 From Planning**")
        for i, x in sorted(enumerate(rencana_hari), key=lambda p: p[1]["start"] or "99"):
            c1, c2 = st.columns([9, 1], vertical_alignment="center")
            centang = c1.checkbox(" ".join(t for t in (x["start"], x["todo"]) if t), x["done"],
                                  key=f"ci_{v}_{key}_{i}")
            link, note = pisah(x.get("link"), x["note"])
            if link:
                c2.markdown(f"[🔗]({link})")
            if note:
                c1.caption(note)
            if centang != x["done"]:
                x["done"] = centang
                refresh("Updated")
        aktif = set(ids_hari(key))
        if set(baru) != cek & aktif:
            data["log"][key] = baru
            save()
        card("Done", f"{len(baru)}/{len(aktif)}", len(baru) / max(len(aktif), 1))
        catatan = st.text_area("Quick note", data["catatan"].get(key, ""), key=f"c_{v}_{key}")
        if st.button("Save note", type="primary"):
            data["catatan"][key] = catatan
            refresh("Note saved")
        st.divider()
        kurang = belum_diisi(key)
        tersimpan = data.get("selesai_hari", {}).get(key, False) and not kurang
        if tersimpan:
            st.success("✅ Complete: this day is saved.")
        elif kurang:
            st.warning("Still missing: " + ", ".join(kurang))
        st.caption("Your entries are kept automatically as a draft. Save day unlocks once every block is filled in.")
        if st.button("💾 Save day", type="primary", disabled=bool(kurang) or tersimpan, key=f"sd_{v}_{key}"):
            data.setdefault("selesai_hari", {})[key] = True
            data["catatan"][key] = catatan
            refresh("Day saved ✅")
        tambahan("Daily", tgl)

    def checklist(jenis, key):
        items = [h for h in data["routines"][jenis] if aktif_pada(h, key)]
        cek = set(data["checks"].get(key, []))
        baru = [h["id"] for h in items
                if st.checkbox(h["nama"], value=h["id"] in cek, key=f"r_{v}_{key}_{h['id']}")]
        if set(baru) != cek & {h["id"] for h in items}:
            data["checks"][key] = baru
            save()
        card("Done", f"{len(baru)}/{len(items)}", len(baru) / max(len(items), 1), "green")

    with monthly:
        m = st.selectbox("Month", range(1, 13), index=0 if today.year < YEAR else today.month - 1,
                         format_func=lambda x: f"{BULAN[x-1]} {YEAR}")
        checklist("monthly", f"{YEAR}-{m:02d}")
        tambahan("Monthly", today)
    with quarterly:
        i = st.selectbox("Quarter", range(4), index=0 if today.year < YEAR else (today.month - 1) // 3,
                         format_func=lambda x: f"{QS[x]} {YEAR}", key="q_check")
        checklist("quarterly", f"{YEAR}-{QS[i]}")
        tambahan("Quarterly", today)

    with st.expander("✏️ Edit routines"):
        jenis = st.radio("List", ["Daily", "Monthly", "Quarterly"], horizontal=True)
        semua_rutin = data["habits"] if jenis == "Daily" else data["routines"][jenis.lower()]
        items = [h for h in semua_rutin if "akhir" not in h]
        satuan = {"Daily": "today", "Monthly": "this month", "Quarterly": "this quarter"}[jenis]
        st.caption(f"A new routine counts from {satuan}. A removed one stops counting from {satuan}, "
                   "and its past ticks stay saved.")
        edit = st.data_editor(pd.DataFrame(items, columns=["id", "nama", "goal"]), num_rows="dynamic",
                              key=f"routine_{v}_{jenis}", column_config={
                                  "id": None,
                                  "nama": st.column_config.TextColumn("Routine", required=True),
                                  "goal": st.column_config.SelectboxColumn("Goal", options=list(data["goals"]))})
        if st.button("Save routines"):
            hasil = []
            for n, r in enumerate(edit.to_dict("records")):
                if isinstance(r["nama"], str) and r["nama"].strip():
                    hid = r["id"] if isinstance(r["id"], str) else f"x{datetime.now():%y%m%d%H%M%S}{n}"
                    goal = r["goal"] if isinstance(r["goal"], str) else ""
                    hasil.append({"id": hid, "nama": r["nama"].strip(), "goal": goal})
            sekarang = periode_ini(jenis.lower())
            dulu = {h["id"]: h for h in semua_rutin}
            baru_ids = {h["id"] for h in hasil}
            hasil = [{**dulu.get(h["id"], {"mulai": sekarang}), **h} for h in hasil]
            # removed routines are kept with an end date, so their history is not lost
            hasil += [{**h, "akhir": h.get("akhir", sekarang)} for h in semua_rutin if h["id"] not in baru_ids]
            if jenis == "Daily":
                data["habits"] = hasil
            else:
                data["routines"][jenis.lower()] = hasil
            refresh("Routines updated")

elif page == "CPNS":
    c = data["cpns"]
    opsi = ["Waiting", "Passed", "Not passed"]
    ikon = {"Waiting": "🕒", "Passed": "✅", "Not passed": "❌", None: "🔒"}
    baru = dict(c)
    for n, (kolom, (nama, hasil)) in enumerate(zip(st.columns(3), tahap().items()), 1):
        kunci = {"Administration": "admin", "SKD": "skd_hasil", "SKB": "skb_hasil"}[nama]
        with kolom.container(border=True, height=250):
            st.markdown(f"### {ikon[hasil]} {n}. {nama}")
            if hasil is None:
                st.caption(f"Opens after you pass {'Administration' if nama == 'SKD' else 'SKD'}.")
                continue
            if nama != "Administration":
                k = nama.lower()
                tgl = st.date_input(f"My {nama} date", date.fromisoformat(c[k]) if c.get(k) else None,
                                    format="DD/MM/YYYY", key=f"{k}_{v}")
                baru[k] = tgl.isoformat() if tgl else ""
            baru[kunci] = st.selectbox(f"{nama} result", opsi, index=opsi.index(hasil), key=f"{kunci}_{v}")
    bawaan = {"admin": "Waiting", "skd": "", "skd_hasil": "Waiting", "skb": "", "skb_hasil": "Waiting"}
    if {**bawaan, **baru} != {**bawaan, **c}:
        data["cpns"] = baru
        refresh("Progress updated")
    admin = c.get("admin", "Waiting")
    if admin == "Not passed":
        st.warning("Cek masa sanggah (9-11 Jan 2027) kalau menurutmu ada kekeliruan.")
    elif tahap()["SKB"] == "Passed":
        st.success("Lolos SKB! 🎉 Cek pengumuman hasil akhir, lalu siapkan DRH.")
    elif "Not passed" in tahap().values():
        st.info("Makasih sudah berjuang. Ilmunya tetap kepakai untuk kesempatan berikutnya.")
    nanti = "SKB" if tahap()["SKD"] == "Passed" else "SKD"
    awal = "2027-03-30" if nanti == "SKB" else "2027-02-02"
    sisa = (tgl_ujian(nanti.lower(), awal) - today).days
    kotak = st.container()
    sisa = (tgl_ujian("skd", "2027-02-02") - today).days
    gaya = f"border:2px solid {PINK};border-radius:16px;padding:18px;text-align:center;min-height:150px"
    with kotak:
        kiri, kanan = st.columns(2)
        kiri.markdown(f'<div style="{gaya}">📌 Today<br><span style="font-size:1.5rem;font-weight:700">'
                      f'{html.escape(focus_today(today))}</span></div>', unsafe_allow_html=True)
        if sisa >= 0 and "Not passed" not in tahap().values() and tahap()["SKB"] != "Passed":
            ket = "" if c.get(nanti.lower()) else f"assuming {'30 Mar' if nanti == 'SKB' else '2 Feb'}, the earliest date"
            kanan.markdown(f'<div style="{gaya}">⏳ Countdown<br><span style="font-size:2.6rem;font-weight:800;'
                           f'color:{PINK}">{sisa} days</span><br>to {nanti}<br><small>{ket}</small></div>',
                           unsafe_allow_html=True)

    jadwal, fokus, tryout, materi, proses = st.tabs(["🗓️ Study schedule", "🍅 Pomodoro", "📈 Tryout", "📚 Materials", "🚩 Timeline"])
    with jadwal:
        sampai = max(tgl_ujian("skb", "2027-03-30"), today + timedelta(13))
        hari = [today + timedelta(n) for n in range((sampai - today).days + 1)]
        notes = c.get("notes", {})
        lebar = [2, 6, 1]
        for kolom, judul in zip(st.columns(lebar), ["Date", "Plan", "Note"]):
            kolom.markdown(f"**{judul}**")
        with st.container(height=500):
            # past days (since the schedule started) go to the bottom, newest first
            mulai = date(2026, 12, 22)
            lewat = [today - timedelta(n) for n in range(1, (today - mulai).days + 1)]
            tambahan_plan = c.get("baris", [])
            semua = set(hari + lewat) | {date.fromisoformat(e["tanggal"]) for e in tambahan_plan}
            urutan = sorted(d for d in semua if d >= today) + sorted((d for d in semua if d < today), reverse=True)
            sudah_garis = False
            for x in urutan:
                if x < today and not sudah_garis:
                    st.divider()
                    st.markdown("**✔️ Past days**")
                    sudah_garis = True
                iso = x.isoformat()
                tanggal = f"{x:%a}, {x.day} {BULAN[x.month-1]} {x.year}"
                if x in hari or x in lewat:
                    c1, c2, c3 = st.columns(lebar, vertical_alignment="center")
                    c1.write(tanggal)
                    lama_plan = focus_today(x)
                    teks = c2.text_input("Plan", lama_plan, key=f"pl_{v}_{iso}", label_visibility="collapsed").strip()
                    if teks != lama_plan:
                        plan = data["cpns"].setdefault("plan", {})
                        if teks and teks != rencana_otomatis(x):
                            plan[iso] = teks
                        else:
                            plan.pop(iso, None)
                        refresh("Plan updated")
                    if c3.button("🗒️" if iso in notes else "➕", key=f"nb_{iso}", help="Note"):
                        catatan_belajar(iso)
                for e in [e for e in tambahan_plan if e["tanggal"] == iso]:
                    c1, c2, c3 = st.columns(lebar, vertical_alignment="center")
                    c1.write(tanggal)
                    teks = c2.text_input("Plan", e["plan"], key=f"px_{v}_{e['id']}", label_visibility="collapsed").strip()
                    if teks and teks != e["plan"]:
                        e["plan"] = teks
                        refresh("Plan updated")
                    if c3.button("🗑️", key=f"hb_{e['id']}", help="Delete this row"):
                        data["cpns"]["baris"] = [y for y in tambahan_plan if y["id"] != e["id"]]
                        refresh("Row deleted")

        with st.form(f"baris_{v}", clear_on_submit=True):
            st.markdown("**➕ Add a row**")
            f1, f2 = st.columns([2, 7])
            tgl_baru = f1.date_input("Date", today, format="DD/MM/YYYY")
            isi_baru = f2.text_input("Plan")
            if st.form_submit_button("Add to schedule") and isi_baru.strip():
                data["cpns"].setdefault("baris", []).append(
                    {"id": f"p{datetime.now():%y%m%d%H%M%S%f}", "tanggal": tgl_baru.isoformat(), "plan": isi_baru.strip()})
                refresh("Row added")

    with fokus:
        components.html(POMODORO, height=300)
    with tryout:
        batas = {"TWK": (65, 150), "TIU": (80, 175), "TKP": (166, 225)}  # formasi umum: (passing, max)
        hasil = sorted(c.get("tryout", []), key=lambda x: x["tanggal"])
        st.caption("Passing grade formasi umum: TWK 65, TIU 80, TKP 166 (total 311 of 550)")
        with st.form(f"to_{v}"):
            kol = st.columns(4)
            tgl = kol[0].date_input("Date", today, format="DD/MM/YYYY")
            nilai = {n: k.number_input(n, 0, maks, 0, step=1) for k, (n, (_, maks)) in zip(kol[1:], batas.items())}
            if st.form_submit_button("Save tryout score", type="primary"):
                entri = {"id": f"to{datetime.now():%y%m%d%H%M%S%f}", "tanggal": tgl.isoformat(), **nilai}
                data["cpns"] = {**c, "tryout": hasil + [entri]}
                refresh("Tryout saved")
        if hasil:
            akhir = hasil[-1]
            for k, (n, (lulus, _)) in zip(st.columns(3), batas.items()):
                k.metric(f"Latest {n}", akhir[n], f"{akhir[n] - lulus:+d} vs passing")
            label_x = [f"#{i} ({x['tanggal'][8:]}/{x['tanggal'][5:7]})" for i, x in enumerate(hasil, 1)]
            st.markdown("**Total score progress**")
            skor = [sum(x[n] for n in batas) for x in hasil]
            fig = go.Figure(go.Bar(x=label_x, y=skor, marker_color=MATCHA, text=skor, textposition="outside"))
            fig.add_hline(y=311, line_dash="dash", line_color=PINK, annotation_text="Passing total 311")
            fig.update_layout(height=300, margin=dict(l=10, r=10, t=30, b=10), paper_bgcolor="rgba(0,0,0,0)",
                              plot_bgcolor="rgba(0,0,0,0)", font=dict(color=INK))
            fig.update_yaxes(range=[0, 580])
            st.plotly_chart(fig, config={"displayModeBar": False})
            tabel = pd.DataFrame([{"Date": x["tanggal"], **{n: x[n] for n in batas},
                                   "Total": sum(x[n] for n in batas),
                                   "Passed all": "✅" if all(x[n] >= batas[n][0] for n in batas) else "Not yet"}
                                  for x in hasil])
            st.dataframe(tabel, hide_index=True)
            if st.button("Delete latest entry"):
                data["cpns"] = {**c, "tryout": hasil[:-1]}
                refresh("Entry deleted")
        else:
            st.info("No tryout yet. Your first one is the starting point, a low score is fine.")
    with materi:
        sudah = set(c.get("materi", []))
        pilih = []
        rek = c.get("rekomendasi", {})
        for tab, (grup, isi) in zip(st.tabs(list(MATERI)), MATERI.items()):
            with tab:
                daftar = rek.get(grup, [{"nama": q, "link": yt(q)} for q in REKOMENDASI[grup]])
                st.markdown("**🔗 Recommended material**")
                for i in range(0, len(daftar), 4):  # 4 side by side, then a new row
                    for kolom, x in zip(st.columns(4), daftar[i:i + 4]):
                        if x["link"].startswith(("http://", "https://")):
                            kolom.link_button(x["nama"] or x["link"], x["link"], use_container_width=True)
                        else:
                            kolom.write(f"{x['nama']} {x['link']}")
                n = sum(f"{grup}|{m}" in sudah for m in isi)
                st.progress(n / len(isi), text=f"**{grup}: {n}/{len(isi)}**")
                for m in isi:
                    if st.checkbox(m, f"{grup}|{m}" in sudah, key=f"m_{v}_{grup}_{m}"):
                        pilih.append(f"{grup}|{m}")
                with st.expander("✏️ Edit recommendations"):
                    edit = st.data_editor(pd.DataFrame(daftar, columns=["nama", "link"]), num_rows="dynamic",
                                          hide_index=True, key=f"rek_{v}_{grup}", column_config={
                                              "nama": st.column_config.TextColumn("Name"),
                                              "link": st.column_config.TextColumn("Link (YouTube, Drive, etc.)")})
                    if st.button("Save recommendations", key=f"save_rek_{grup}"):
                        hasil = [{k: x[k].strip() if isinstance(x[k], str) else "" for k in ("nama", "link")}
                                 for x in edit.to_dict("records")]
                        data["cpns"] = {**c, "rekomendasi": {**rek, grup: [x for x in hasil if any(x.values())]}}
                        refresh("Recommendations saved")
        if set(pilih) != sudah:
            data["cpns"] = {**data["cpns"], "materi": pilih}
            refresh("Progress saved")
    with proses:
        for nama, mulai, akhir in TIMELINE:
            m, k = date.fromisoformat(mulai), date.fromisoformat(akhir)
            ikon = "✅" if today > k else "🟡" if today >= m else "🕒"
            st.markdown(f"{ikon} **{nama}**: {m.day} {BULAN[m.month-1]} - {k.day} {BULAN[k.month-1]} {k.year}")

elif page == "Goals & Key Results":
    mode = st.radio("View", ["📋 Plan table", "✏️ Update progress"], horizontal=True, key="goal_view")
    if mode == "📋 Plan table":
        plan_grid()
    else:
        area = st.selectbox("Area", list(AREAS), format_func=lambda a: f"{AREAS[a][1]} {AREAS[a][0]}")
        st.info(f"**Vision:** {AREAS[area][2]}")
        code = st.selectbox("Goal", [c for c in data["goals"] if c.startswith(area)], format_func=label)
        g = data["goals"][code]
        st.progress(goal_pct(code), text=f"{goal_pct(code):.0%}")
        selesai = st.checkbox("This goal is achieved 🏆", g["selesai"], key=f"sel_{v}_{code}")
        tgl_done = None
        if selesai:
            tgl_done = st.date_input("Achieved on (used in the quarter recap)",
                                     date.fromisoformat(g.get("done_date") or today.isoformat()),
                                     format="DD/MM/YYYY", key=f"dd_{v}_{code}")
        tgl_iso = tgl_done.isoformat() if tgl_done else ""
        if selesai != g["selesai"] or tgl_iso != g.get("done_date", ""):
            g.update(selesai=selesai, done_date=tgl_iso)
            refresh(f"{code} saved")

        st.subheader("Key results")
        edit_kr = st.toggle("✏️ Edit mode (rename, set targets, delete)", key="edit_kr")
        for k in [k for k in data["krs"] if k["goal"] == code]:
            i = k["id"]
            with st.container(border=True):
                if edit_kr:
                    st.text_input("Key result", k["kr"], key=f"kt_{v}_{i}", on_change=ubah,
                                  args=("krs", i, "kr", f"kt_{v}_{i}"))
                    st.number_input("Target number (0 = just a tick)", 0.0, value=float(k["target"]), format="%.0f",
                                    key=f"kg_{v}_{i}", on_change=ubah, args=("krs", i, "target", f"kg_{v}_{i}"))
                    st.button("🗑️ Delete", key=f"kd_{v}_{i}", on_click=hapus_item, args=("krs", i))
                else:
                    st.checkbox(k["kr"], k["done"], key=f"kc_{v}_{i}", on_change=ubah,
                                args=("krs", i, "done", f"kc_{v}_{i}"))
                    if k["target"] > 0:
                        unit = k["satuan"]
                        st.number_input(f"Current (target {k['target']:,.0f} {unit})", 0.0, value=float(k["capaian"]),
                                        step=100000.0 if unit == "Rp" else 1.0, format="%.0f", key=f"kn_{v}_{i}",
                                        on_change=ubah, args=("krs", i, "capaian", f"kn_{v}_{i}"))
                        st.progress(kr_pct(k), text=f"{kr_pct(k):.0%}")
        with st.form(f"add_kr_{v}", clear_on_submit=True):
            teks = st.text_input("New key result")
            angka = st.number_input("Target number (optional)", 0.0, format="%.0f")
            if st.form_submit_button("➕ Add key result") and teks.strip():
                data["krs"].append({"id": f"k{datetime.now():%y%m%d%H%M%S%f}", "goal": code, "kr": teks.strip(),
                                    "target": angka, "capaian": 0, "satuan": "", "done": False})
                refresh("Key result added")

elif page == "Action Plan":
    bagian = {"Plan": "📌 Action Plan", "Q1": "Q1 · Jan-Mar", "Q2": "Q2 · Apr-Jun",
              "Q3": "Q3 · Jul-Sep", "Q4": "Q4 · Oct-Dec"}
    pilih = st.selectbox("Show goal", ["All"] + list(data["goals"]),
                         format_func=lambda c: "All goals" if c == "All" else label(c))
    semua = [t for t in data["tasks"] if pilih in ("All", t["goal"])]

    # progress on top
    n = sum(t["done"] for t in semua)
    st.progress(n / max(len(semua), 1), text=f"**Done: {n}/{len(semua)}** ({n / max(len(semua), 1):.0%})")
    for kolom, (q, nama) in zip(st.columns(5), bagian.items()):
        isi = [t for t in semua if t["q"] == q]
        with kolom:
            card(nama, f"{sum(t['done'] for t in isi)}/{len(isi)}")

    q = st.radio("Section", list(bagian), format_func=bagian.get, horizontal=True, key="section")
    with st.form(f"add_task_{v}", clear_on_submit=True):
        st.markdown(f"**➕ Add to {bagian[q]}**")
        goal = st.selectbox("Goal", list(data["goals"]), format_func=label,
                            index=list(data["goals"]).index(pilih) if pilih != "All" else 0)
        teks = st.text_input("What do you want to do?")
        if st.form_submit_button("Add", type="primary"):
            if teks.strip():
                data["tasks"].append({"id": f"t{datetime.now():%y%m%d%H%M%S%f}", "goal": goal, "q": q,
                                      "task": teks.strip(), "done": False})
                refresh("Added")
            else:
                st.error("Write the action first.")

    edit_mode = st.toggle("✏️ Edit mode (change text or goal, delete)", key="edit_task")
    rows = [t for t in semua if t["q"] == q]
    for code in data["goals"]:
        milik = [t for t in rows if t["goal"] == code]
        if not milik:
            continue
        st.markdown(f"**{label(code)}**")
        for t in milik:
            i = t["id"]
            if edit_mode:
                with st.container(border=True):
                    st.text_input("Action", t["task"], key=f"tt_{v}_{i}", on_change=ubah,
                                  args=("tasks", i, "task", f"tt_{v}_{i}"))
                    a, b = st.columns([4, 1], vertical_alignment="bottom")
                    a.selectbox("Goal", list(data["goals"]), index=list(data["goals"]).index(t["goal"]),
                                format_func=label, key=f"tg_{v}_{i}", on_change=ubah,
                                args=("tasks", i, "goal", f"tg_{v}_{i}"))
                    b.button("🗑️ Delete", key=f"td_{v}_{i}", on_click=hapus_item, args=("tasks", i))
            else:
                st.checkbox(t["task"], t["done"], key=f"tc_{v}_{i}", on_change=ubah,
                            args=("tasks", i, "done", f"tc_{v}_{i}"))
    if not rows:
        st.info("Nothing here yet. Add your first item above.")

elif page == "Progress":
    tahun = st.selectbox("Year", [YEAR, today.year] if today.year != YEAR else [YEAR])
    harian, bulanan, kuartal = st.tabs(["Daily", "Monthly", "Quarterly"])
    default_m = today.month if today.year == tahun else 1

    with harian:
        m = st.selectbox("Month", range(1, 13), index=default_m - 1, format_func=lambda x: BULAN[x - 1])
        mulai, akhir = bulan_range(tahun, m)
        hari = [mulai + timedelta(n) for n in range(akhir.day)]
        rutin = [h for h in data["habits"] if aktif_antara(h, mulai, akhir)]
        ids = [h["id"] for h in rutin]
        z = [[None if not aktif_pada(h, d.isoformat()) else
              0.5 if mens(d.isoformat()) and libur_saat_mens(h) else
              int(h["id"] in data["log"].get(d.isoformat(), [])) for d in hari] for h in rutin]
        nama_rutin = [h["nama"] + (f" (until {h['akhir']})" if "akhir" in h else "") for h in rutin]
        if ids:
            fig = go.Figure(go.Heatmap(
                z=z, x=[d.day for d in hari], y=nama_rutin, zmin=0, zmax=1,
                colorscale=[[0, "#F6E3E6"], [0.5, PINK], [1, MATCHA]], showscale=False, xgap=3, ygap=3,
                hovertemplate="%{y}<br>Day %{x}<extra></extra>"))
            fig.update_layout(height=80 + 32 * len(ids), margin=dict(l=10, r=10, t=10, b=10),
                              paper_bgcolor="rgba(0,0,0,0)", font=dict(color=INK))
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(dtick=1)
            st.plotly_chart(fig, config={"displayModeBar": False})
            st.caption("Green = done, dark pink = period day, blank = routine not active")
        rekap = [data["sholat"].get(d.isoformat(), {}) for d in hari]
        sholat = [x.get(w) for x in rekap if x.get("mode") == "sholat" for w in WAKTU]
        st.markdown(f"**Prayer this month:** {sholat.count('tepat')} on time, {sholat.count('qada')} qada, "
                    f"{sum(x.get('mode') == 'mens' for x in rekap)} period days")
        catatan = {k: t for k, t in data["catatan"].items() if k.startswith(f"{tahun}-{m:02d}") and t.strip()}
        for k in sorted(catatan, reverse=True):
            st.markdown(f"**{k[8:]} {BULAN[m-1]}**: {catatan[k]}")

    with bulanan:
        st.subheader("Daily habit consistency by month")
        bar_chart(BULAN, [habit_pct(*bulan_range(tahun, i)) for i in range(1, 13)], PINK)
        m2 = st.selectbox("Month detail", range(1, 13), index=default_m - 1,
                          format_func=lambda x: BULAN[x - 1], key="detail")
        for h in [h for h in data["habits"] if aktif_antara(h, *bulan_range(tahun, m2))]:
            p = habit_pct(*bulan_range(tahun, m2), h["id"])
            st.progress(p, text=f"{h['nama']}: {p:.0%}")
        st.subheader("Monthly routines")
        for i in range(1, 13):
            n, total = rutin_pct("monthly", f"{tahun}-{i:02d}")
            if total:
                st.progress(n / total, text=f"{BULAN[i-1]}: {n}/{total}")

    with kuartal:
        a, b = st.columns(2)
        with a:
            st.subheader("Habit")
            bar_chart(QS, [habit_pct(*q_range(tahun, i)) for i in range(4)], PINK)
        with b:
            st.subheader(f"Action plan {YEAR}")
            bar_chart(QS, [rata([float(t["done"]) for t in data["tasks"] if t["q"] == q]) for q in QS], MATCHA)
        st.subheader("Quarterly routines")
        for q in QS:
            n, total = rutin_pct("quarterly", f"{tahun}-{q}")
            if total:
                st.progress(n / total, text=f"{q}: {n}/{total}")

elif page == "Journal":
    st.subheader("📔 Journal")
    st.caption("Your own space. Fill in only what you like.")
    tulis, riwayat = st.tabs(["✍️ Write", "📚 History"])
    with tulis:
        tgl = st.date_input("Date", today, max_value=today, format="DD/MM/YYYY", key="tgl_jurnal")
        key = tgl.isoformat()
        lama = data["jurnal"].get(key, {})
        with st.form(f"j_{v}_{key}"):
            mood = st.radio("How do you feel today?", MOODS, horizontal=True,
                            index=MOODS.index(lama["mood"]) if lama.get("mood") in MOODS else None,
                            key=f"mood_{v}_{key}")
            isi = {k: st.text_area(t, lama.get(k, ""), height=180 if k in ("cerita", "bebas") else 80, key=f"{k}_{v}_{key}")
                   for k, t in PROMPTS.items()}
            if st.form_submit_button("Save journal", type="primary"):
                if not mood and not any(x.strip() for x in isi.values()):
                    st.error("The journal is still empty.")
                else:
                    data["jurnal"][key] = {"mood": mood or "", **isi}
                    refresh("Journal saved 💗")
    with riwayat:
        cari = st.text_input("Search your journal")
        ada = False
        for k in sorted(data["jurnal"], reverse=True):
            e = data["jurnal"][k]
            if cari.lower() not in " ".join(e.values()).lower():
                continue
            ada = True
            d = date.fromisoformat(k)
            with st.expander(f"{d.day} {BULAN[d.month-1]} {d.year}  {e['mood']}"):
                for f, t in PROMPTS.items():
                    if e.get(f, "").strip():
                        st.markdown(f"**{t}**")
                        st.text(e[f])
                yakin = st.checkbox("Yes, I want to delete this", key=f"y_{v}_{k}")
                if st.button("Delete", key=f"hj_{v}_{k}", disabled=not yakin):
                    del data["jurnal"][k]
                    refresh("Journal entry deleted")
        if not ada:
            st.info("No matching entries yet.")

else:  # Backup
    st.subheader("💾 Backup")
    st.write("On Streamlit Cloud, data can be lost when the app restarts or updates. "
             "Download a backup often, and upload it again if your data is empty.")
    st.download_button("Download backup", json.dumps(data, ensure_ascii=False, indent=1),
                       f"goals_backup_{today}.json", "application/json", type="primary")
    with st.expander("🔄 Switch old data to the plan from your table"):
        st.write("Only needed if you used an earlier version. Goals, key results, routines and action plan are "
                 "replaced. Journal, Little Wins and daily history are kept. Download a backup first.")
        if st.checkbox("I have downloaded a backup") and st.button("Switch now"):
            baru = data_awal()
            for f in ("log", "catatan", "extra", "jurnal", "checks", "sholat", "waktu", "cpns"):
                baru[f] = data[f]
            baru["finance"] = data.get("finance", {})
            baru["planning"] = data.get("planning", [])
            baru["catatan_rutin"] = data.get("catatan_rutin", {})
            baru["ibadah"] = data.get("ibadah", {})
            baru["selesai_hari"] = data.get("selesai_hari", {})
            data = baru
            refresh("Switched to the new plan")
    up = st.file_uploader("Restore from a backup", type="json", key=f"up_{v}")
    if up and st.button("Restore now (overwrites current data)"):
        try:
            baru = json.load(up)
            baru.setdefault("extra", [])
            baru.setdefault("jurnal", {})
            baru.setdefault("checks", {})
            baru.setdefault("sholat", {})
            baru.setdefault("waktu", {})
            baru.setdefault("cpns", {})
            baru.setdefault("routines", routines_awal())
            assert set(data_awal()) <= set(baru)
        except Exception:
            st.error("This file is not a valid backup.")
        else:
            data = baru
            refresh("Data restored")
