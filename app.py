import calendar
import json
from datetime import date, datetime, timedelta
from pathlib import Path
from zoneinfo import ZoneInfo

import pandas as pd
import plotly.graph_objects as go
import streamlit as st

from data_awal import AREAS, GOALS, HABITS, MONTHLY, QUARTERLY

YEAR = 2027
FILE = Path(__file__).parent / "data.json"
PINK, PINK_SOFT, MATCHA, MATCHA_SOFT, INK = "#D9486E", "#F8C8D4", "#6F8F4E", "#E6F0DA", "#3B2F32"
BULAN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
QS = ["Q1", "Q2", "Q3", "Q4"]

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
    for code, (nama, kr_list, plan) in GOALS.items():
        goals[code] = {"nama": nama, "selesai": False}
        for kr, target, satuan in kr_list:
            krs.append({"goal": code, "kr": kr, "target": target, "capaian": 0, "satuan": satuan})
        for q, items in zip(QS, plan):
            tasks += [{"goal": code, "q": q, "task": t, "done": False} for t in items]
    habits = [{"id": i, "nama": n, "goal": g} for i, n, g in HABITS]
    return {"goals": goals, "krs": krs, "tasks": tasks, "habits": habits, "log": {}, "catatan": {}, "extra": [], "jurnal": {}, "checks": {},
            "routines": routines_awal()}


def load():
    if FILE.exists():
        d = json.loads(FILE.read_text(encoding="utf-8"))
        d.setdefault("extra", [])  # data lama belum punya Little Wins / Journal
        d.setdefault("jurnal", {})
        d.setdefault("checks", {})
        d.setdefault("routines", routines_awal())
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


def habit_pct(mulai, akhir, habit_id=None):
    """Persentase habit tercentang pada rentang tanggal (hanya sampai hari ini)."""
    akhir = min(akhir, today)
    ids = [habit_id] if habit_id else [h["id"] for h in data["habits"]]
    if akhir < mulai or not ids:
        return 0.0
    hari = (akhir - mulai).days + 1
    done = 0
    for n in range(hari):
        cek = data["log"].get((mulai + timedelta(n)).isoformat(), [])
        done += sum(i in cek for i in ids)
    return done / (hari * len(ids))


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


def focus_today(d):
    wd = d.weekday()
    if d <= date(YEAR, 4, 12):  # exam season comes first
        plan = ["CPNS exam prep", "English", "CPNS exam prep", "Coding", "CPNS exam prep", "CPNS tryout", "Rest day"]
    else:
        plan = ["English", "Coding", "English", "Coding", "Career / MT prep", "Read a book", "Rest day"]
    return plan[wd]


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
            if e["cerita"]:
                st.write(e["cerita"])
            if hapus and st.button("Delete", key=f"del_{v}_{e['id']}"):
                data["extra"] = [x for x in data["extra"] if x["id"] != e["id"]]
                refresh("Entry deleted")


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


cek_password()
data = load()
today = datetime.now(ZoneInfo("Asia/Jakarta")).date()
v = st.session_state.get("v", 0)
if "pesan" in st.session_state:
    st.toast(st.session_state.pop("pesan"), icon="🍓")

info = f"📅 Today is {today:%A}, {today.day} {today:%B %Y}"
st.markdown(f'<div class="hero"><h1>🍓 My {YEAR} Goals 🍵</h1><p>{info}</p></div>', unsafe_allow_html=True)


# ---------- pages ----------
ICONS = {"Dashboard": "🏠", "Check-in": "✅", "Goals & Key Results": "🎯", "Action Plan": "🗓️",
         "Progress": "📈", "Little Wins": "✨", "Journal": "📔", "Backup": "💾"}
page = st.radio("Menu", list(ICONS), horizontal=True, label_visibility="collapsed", key="menu",
                format_func=lambda x: f"{ICONS[x]} {x}")

if page == "Dashboard":
    countdown()
    plan, recap, luar = st.tabs(["🎯 On Plan", "📊 Quarter Recap", "✨ Beyond the Plan"])
    with plan:
        codes = list(data["goals"])
        hari_ini = data["log"].get(today.isoformat(), [])
        ids = [h["id"] for h in data["habits"]]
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
            bar_chart(nama, nilai, [PINK, MATCHA, PINK, MATCHA, PINK], horizontal=True, tinggi=420)
        with kanan:
            st.subheader("Progress by goal")
            bar_chart([data["goals"][c]["nama"][:28] for c in codes], [goal_pct(c) for c in codes],
                      MATCHA, horizontal=True, tinggi=420)

        q_now = 0 if today.year < YEAR else (today.month - 1) // 3
        st.subheader(f"{QS[q_now]} focus: still to do")
        todo = [t for t in data["tasks"] if t["q"] == QS[q_now] and not t["done"]]
        for t in todo[:8]:
            st.markdown(f"- **{data['goals'][t['goal']]['nama']}**: {t['task']}")
        if len(todo) > 8:
            st.caption(f"+ {len(todo) - 8} more on the Action Plan page")
        if not todo:
            st.success("All action items for this quarter are done! 🎉")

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

    with luar:
        st.subheader("Little Wins: good things beyond the plan 🌷")
        st.markdown(f"*{QUOTES[today.toordinal() % len(QUOTES)]}*")
        wins = data["extra"]
        for kolom, jenis, ikon, warna in zip(st.columns(3), JENIS, ["🍓", "🍵", "🌸"], ["", "green", ""]):
            with kolom:
                card(f"{ikon} {jenis} wins", sum(e["jenis"] == jenis for e in wins), warna=warna)
        if wins:
            st.markdown(f"You have collected **{len(wins)}** good things. Proud of you! 💗")
            daftar_wins(sorted(wins, key=lambda x: x["tanggal"], reverse=True)[:5])
        else:
            st.info("Your jar is still empty. Add your first win on the Little Wins page, however small. 🫙")

elif page == "Check-in":
    daily, monthly, quarterly = st.tabs(["☀️ Daily", "🗓️ Monthly", "🌸 Quarterly"])
    with daily:
        tgl = st.date_input("Date", today, max_value=today, format="DD/MM/YYYY")
        key = tgl.isoformat()
        st.info(f"Today's focus ({tgl:%A}): **{focus_today(tgl)}**")
        cek = set(data["log"].get(key, []))
        cols = st.columns(2)
        baru = []
        for n, h in enumerate(data["habits"]):
            if cols[n % 2].checkbox(h["nama"], value=h["id"] in cek, key=f"h_{v}_{key}_{h['id']}"):
                baru.append(h["id"])
        if set(baru) != cek & {h["id"] for h in data["habits"]}:
            data["log"][key] = baru
            save()
        card("Done", f"{len(baru)}/{len(data['habits'])}", len(baru) / max(len(data["habits"]), 1))
        catatan = st.text_area("Quick note", data["catatan"].get(key, ""), key=f"c_{v}_{key}")
        if st.button("Save note", type="primary"):
            data["catatan"][key] = catatan
            refresh("Note saved")

    def checklist(jenis, key):
        items = data["routines"][jenis]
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
    with quarterly:
        i = st.selectbox("Quarter", range(4), index=0 if today.year < YEAR else (today.month - 1) // 3,
                         format_func=lambda x: f"{QS[x]} {YEAR}", key="q_check")
        checklist("quarterly", f"{YEAR}-{QS[i]}")

    with st.expander("✏️ Edit routines"):
        jenis = st.radio("List", ["Daily", "Monthly", "Quarterly"], horizontal=True)
        items = data["habits"] if jenis == "Daily" else data["routines"][jenis.lower()]
        edit = st.data_editor(pd.DataFrame(items, columns=["id", "nama", "goal"]), num_rows="dynamic",
                              hide_index=True, key=f"routine_{v}_{jenis}", column_config={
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
            if jenis == "Daily":
                data["habits"] = hasil
            else:
                data["routines"][jenis.lower()] = hasil
            refresh("Routines updated")

elif page == "Goals & Key Results":
    area = st.selectbox("Area", list(AREAS), format_func=lambda a: f"{AREAS[a][1]} {AREAS[a][0]}")
    st.info(f"**Vision:** {AREAS[area][2]}")
    for code in [c for c in data["goals"] if c.startswith(area)]:
        g = data["goals"][code]
        with st.container(border=True):
            st.subheader(label(code))
            st.progress(goal_pct(code), text=f"{goal_pct(code):.0%}")
            idx = [i for i, k in enumerate(data["krs"]) if k["goal"] == code]
            with st.form(f"f_{v}_{code}", border=False):
                selesai = st.checkbox("This goal is achieved 🏆", g["selesai"])
                tgl_done = st.date_input("Achieved on (used in the quarter recap)",
                                         date.fromisoformat(g.get("done_date") or today.isoformat()),
                                         format="DD/MM/YYYY", key=f"dd_{v}_{code}")
                isi = {}
                for i in idx:
                    k = data["krs"][i]
                    st.markdown(f"**{k['kr']}** ({k['satuan']}) · {kr_pct(k):.0%}")
                    a, b = st.columns(2)
                    step = 100000.0 if k["satuan"] == "Rp" else 1.0
                    isi[i] = (
                        a.number_input("Current", 0.0, value=float(k["capaian"]), step=step,
                                       format="%.0f", key=f"cap_{v}_{i}"),
                        b.number_input("Target", 0.0, value=float(k["target"]), step=step,
                                       format="%.0f", key=f"tar_{v}_{i}"))
                    if k["target"] == 0:
                        st.caption("Fill in your target so progress can be counted.")
                if st.form_submit_button("Save", type="primary"):
                    g["selesai"] = selesai
                    g["done_date"] = tgl_done.isoformat() if selesai else ""
                    for i, (cap, tar) in isi.items():
                        data["krs"][i].update(capaian=cap, target=tar)
                    refresh(f"{code} saved")

elif page == "Action Plan":
    pilih = st.selectbox("Goal", ["All"] + list(data["goals"]),
                         format_func=lambda c: c if c == "All" else label(c))
    st.caption("Tick what is done, edit the text, or add a row at the bottom. Then click Save.")
    for tab, q in zip(st.tabs(["Q1 · Jan-Mar", "Q2 · Apr-Jun", "Q3 · Jul-Sep", "Q4 · Oct-Dec"]), QS):
        with tab:
            rows = [t for t in data["tasks"] if t["q"] == q and pilih in ("All", t["goal"])]
            n = sum(t["done"] for t in rows)
            st.progress(n / max(len(rows), 1), text=f"{n}/{len(rows)} done")
            edit = st.data_editor(
                pd.DataFrame(rows, columns=["done", "goal", "task"]), num_rows="dynamic", hide_index=True,
                key=f"t_{v}_{q}_{pilih}", column_config={
                    "done": st.column_config.CheckboxColumn("✓", default=False, width="small"),
                    "goal": st.column_config.SelectboxColumn(
                        "Goal", options=list(data["goals"]), width="small",
                        default=None if pilih == "All" else pilih),
                    "task": st.column_config.TextColumn("Action", width="large")})
            if st.button(f"Save {q}", type="primary", key=f"s_{q}"):
                baru, kurang = [], False
                for r in edit.to_dict("records"):
                    if not (isinstance(r["task"], str) and r["task"].strip()):
                        continue
                    if r["goal"] not in data["goals"]:
                        kurang = True
                        continue
                    baru.append({"goal": r["goal"], "q": q, "task": r["task"].strip(), "done": r["done"] is True})
                if kurang:
                    st.error("Some rows have no goal. Pick one, then save again.")
                else:
                    lain = [t for t in data["tasks"] if not (t["q"] == q and pilih in ("All", t["goal"]))]
                    data["tasks"] = lain + baru
                    refresh(f"Action plan {q} saved")

elif page == "Progress":
    tahun = st.selectbox("Year", [YEAR, today.year] if today.year != YEAR else [YEAR])
    harian, bulanan, kuartal = st.tabs(["Daily", "Monthly", "Quarterly"])
    default_m = today.month if today.year == tahun else 1

    with harian:
        m = st.selectbox("Month", range(1, 13), index=default_m - 1, format_func=lambda x: BULAN[x - 1])
        mulai, akhir = bulan_range(tahun, m)
        hari = [mulai + timedelta(n) for n in range(akhir.day)]
        ids = [h["id"] for h in data["habits"]]
        z = [[1 if h in data["log"].get(d.isoformat(), []) else 0 for d in hari] for h in ids]
        if ids:
            fig = go.Figure(go.Heatmap(
                z=z, x=[d.day for d in hari], y=[h["nama"] for h in data["habits"]], zmin=0, zmax=1,
                colorscale=[[0, "#F6E3E6"], [1, MATCHA]], showscale=False, xgap=3, ygap=3,
                hovertemplate="%{y}<br>Day %{x}<extra></extra>"))
            fig.update_layout(height=80 + 32 * len(ids), margin=dict(l=10, r=10, t=10, b=10),
                              paper_bgcolor="rgba(0,0,0,0)", font=dict(color=INK))
            fig.update_yaxes(autorange="reversed")
            fig.update_xaxes(dtick=1)
            st.plotly_chart(fig, config={"displayModeBar": False})
            st.caption("Green = done")
        catatan = {k: t for k, t in data["catatan"].items() if k.startswith(f"{tahun}-{m:02d}") and t.strip()}
        for k in sorted(catatan, reverse=True):
            st.markdown(f"**{k[8:]} {BULAN[m-1]}**: {catatan[k]}")

    with bulanan:
        st.subheader("Daily habit consistency by month")
        bar_chart(BULAN, [habit_pct(*bulan_range(tahun, i)) for i in range(1, 13)], PINK)
        m2 = st.selectbox("Month detail", range(1, 13), index=default_m - 1,
                          format_func=lambda x: BULAN[x - 1], key="detail")
        for h in data["habits"]:
            p = habit_pct(*bulan_range(tahun, m2), h["id"])
            st.progress(p, text=f"{h['nama']}: {p:.0%}")

    with kuartal:
        a, b = st.columns(2)
        with a:
            st.subheader("Habit")
            bar_chart(QS, [habit_pct(*q_range(tahun, i)) for i in range(4)], PINK)
        with b:
            st.subheader(f"Action plan {YEAR}")
            bar_chart(QS, [rata([float(t["done"]) for t in data["tasks"] if t["q"] == q]) for q in QS], MATCHA)

elif page == "Little Wins":
    st.subheader("✨ Little Wins")
    st.write("An unexpected chance? Tried something new? Survived a hard week? Save it here.")
    jenis = st.radio("Type", JENIS, horizontal=True)
    with st.form(f"win_{v}"):
        if jenis == "Daily":
            tgl = st.date_input("Date", today, format="DD/MM/YYYY")
        else:
            a, b = st.columns(2)
            thn = a.selectbox("Year", sorted({today.year, YEAR}), index=0)
            if jenis == "Monthly":
                m = b.selectbox("Month", range(1, 13), index=today.month - 1, format_func=lambda x: BULAN[x - 1])
            else:
                m = 3 * b.selectbox("Quarter", range(4), index=(today.month - 1) // 3,
                                    format_func=lambda i: QS[i]) + 1
            tgl = date(thn, m, 1)
        judul = st.text_input("What did you manage to do?")
        area = st.selectbox("Area", list(AREAS) + ["XX"], format_func=nama_area)
        cerita = st.text_area("Short story (optional)")
        if st.form_submit_button("Save to the jar 🫙", type="primary"):
            if not judul.strip():
                st.error("Please add a title.")
            else:
                data["extra"].append({"id": f"w{datetime.now():%y%m%d%H%M%S%f}", "jenis": jenis,
                                      "tanggal": tgl.isoformat(), "judul": judul.strip(),
                                      "area": area, "cerita": cerita.strip()})
                refresh("Yay, one win saved!")
    st.divider()
    saring = st.radio("Show", ["All"] + JENIS, horizontal=True)
    daftar_wins([e for e in data["extra"] if saring in ("All", e["jenis"])], hapus=True)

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
    with st.expander("🔄 Switch old data to the new English plan"):
        st.write("Only needed if you used an earlier version. Goals, routines and action plan are replaced "
                 "(ticks and custom items there are lost). Journal, Little Wins, daily history and "
                 "key result numbers are kept. Download a backup first.")
        if st.checkbox("I have downloaded a backup") and st.button("Switch now"):
            baru = data_awal()
            for code in baru["goals"]:
                lama_k = [k for k in data["krs"] if k["goal"] == code]
                for k, old in zip([k for k in baru["krs"] if k["goal"] == code], lama_k):
                    k.update(capaian=old["capaian"], target=old["target"])
            for f in ("log", "catatan", "extra", "jurnal", "checks"):
                baru[f] = data[f]
            data = baru
            refresh("Switched to the new plan")
    up = st.file_uploader("Restore from a backup", type="json", key=f"up_{v}")
    if up and st.button("Restore now (overwrites current data)"):
        try:
            baru = json.load(up)
            baru.setdefault("extra", [])
            baru.setdefault("jurnal", {})
            baru.setdefault("checks", {})
            baru.setdefault("routines", routines_awal())
            assert set(data_awal()) <= set(baru)
        except Exception:
            st.error("This file is not a valid backup.")
        else:
            data = baru
            refresh("Data restored")
