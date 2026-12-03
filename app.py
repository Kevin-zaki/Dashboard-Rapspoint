import base64
import os
import sqlite3

import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# BRAND RAPSPOINT
# ------------------------------------------
# Hanya NAVY (#04193B) yang terkonfirmasi dari situs resmi rapspoint.com
# (meta theme-color). Warna aksen lain adalah pilihan pelengkap — ganti di
# dictionary ini bila ingin disesuaikan dengan logo asli.
# Logo: taruh file "logo.png" (atau .webp/.jpg/.svg) di folder yang sama dengan
# app.py agar dipakai otomatis; jika tidak ada, diambil dari LOGO_URL.
# ==========================================
BRAND = {
    "navy": "#04193B",
    "navy_2": "#0A2A5E",
    "navy_3": "#0F3C85",
    "accent": "#1FA2FF",
    "accent_soft": "#E0F1FF",
    "bg": "#F1F5FB",
    "ink": "#0B1B33",
    "muted": "#5B6B82",
    "line": "#DCE5F2",
    "profit": "#059669",
    "loss": "#DC2626",
    "warn": "#D97706",
}
LOGO_URL = "https://rapspoint.com/assets/logos/logo.png"

T1 = "Tier 1 - Kerugian Langsung"
T2 = "Tier 2 - Risiko & Eskalasi"
T3 = "Tier 3 - Teknis Ringan (Terselamatkan)"
TIER_COLORS = {T1: BRAND["loss"], T2: BRAND["warn"], T3: BRAND["profit"]}
TIER_SHORT = {T1: "Tier 1 · Kerugian Langsung", T2: "Tier 2 · Risiko & Eskalasi", T3: "Tier 3 · Terselamatkan"}

ID_MONTHS = ["Jan", "Feb", "Mar", "Apr", "Mei", "Jun", "Jul", "Agu", "Sep", "Okt", "Nov", "Des"]
DB_PATH = "dm_reporting.db"
REQUIRED_RAW_COLS = {"Nomor Transaksi", "Harga Jual", "Jenis Masalah", "Admin Service Proses"}
JT = 1_000_000  # grafik memakai satuan Juta Rupiah agar sumbu tidak tertulis "M" (mega) yang ambigu dengan Miliar

THEME_TOML = f"""[theme]
base = "light"
primaryColor = "{BRAND['accent']}"
backgroundColor = "{BRAND['bg']}"
secondaryBackgroundColor = "#FFFFFF"
textColor = "{BRAND['ink']}"
font = "sans serif"
"""


def ensure_theme_config():
    """Buat .streamlit/config.toml bila belum ada (warna merah bawaan Streamlit -> biru brand).
    Berlaku setelah Streamlit dijalankan ulang satu kali."""
    path = os.path.join(".streamlit", "config.toml")
    if os.path.exists(path):
        return
    try:
        os.makedirs(".streamlit", exist_ok=True)
        with open(path, "w", encoding="utf-8") as f:
            f.write(THEME_TOML)
    except Exception:
        pass


ensure_theme_config()

st.set_page_config(
    page_title="RAPSPOINT | Financial & Risk Intelligence",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="expanded",
)

CSS_TEMPLATE = """
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

    html, body, [class*="css"], .stApp {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }
    .stApp { background-color: __BG__; color: __INK__; }
    .block-container { padding-top: 1.6rem; padding-bottom: 3rem; max-width: 1400px; }
    header[data-testid="stHeader"] { background: transparent; }

    /* ---------- Sidebar ---------- */
    section[data-testid="stSidebar"] {
        background: linear-gradient(180deg, __NAVY__ 0%, __NAVY_2__ 100%);
        border-right: 1px solid __NAVY_3__;
    }
    section[data-testid="stSidebar"] h1,
    section[data-testid="stSidebar"] h2,
    section[data-testid="stSidebar"] h3,
    section[data-testid="stSidebar"] p,
    section[data-testid="stSidebar"] label,
    section[data-testid="stSidebar"] label *,
    section[data-testid="stSidebar"] [data-testid="stCaptionContainer"],
    section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] *,
    section[data-testid="stSidebar"] [data-testid="stThumbValue"],
    section[data-testid="stSidebar"] [data-testid="stTickBarMin"],
    section[data-testid="stSidebar"] [data-testid="stTickBarMax"] {
        color: #DCE8FF !important;
    }
    section[data-testid="stSidebar"] hr { border-color: __NAVY_3__; }
    section[data-testid="stSidebar"] .side-brand { padding: 0.25rem 0 0.9rem 0; }
    section[data-testid="stSidebar"] .side-sub {
        font-size: 0.72rem; letter-spacing: 0.1em; text-transform: uppercase;
        color: __ACCENT__ !important; margin-top: 0.4rem; font-weight: 700;
    }

    /* ---------- Slider (thumb) ---------- */
    div[data-testid="stSlider"] [role="slider"],
    div[data-testid="stSelectSlider"] [role="slider"] {
        background-color: __ACCENT__ !important;
        border-color: __ACCENT__ !important;
    }
    div[data-testid="stSlider"] [data-testid="stThumbValue"],
    div[data-testid="stSelectSlider"] [data-testid="stThumbValue"] { color: __NAVY_3__; font-weight: 700; }

    /* ---------- Banner ---------- */
    .top-banner {
        background: linear-gradient(120deg, __NAVY__ 0%, __NAVY_2__ 100%);
        border-radius: 14px;
        border-bottom: 4px solid __ACCENT__;
        padding: 1.3rem 1.6rem;
        margin-bottom: 1.25rem;
        display: flex; align-items: center; gap: 1.4rem;
        box-shadow: 0 6px 18px rgba(4, 25, 59, 0.18);
    }
    .top-banner .brand-logo { height: 54px; width: auto; display: block; }
    .top-banner .divider { width: 1px; align-self: stretch; background: rgba(255,255,255,0.18); }
    .top-banner .eyebrow {
        font-size: 0.72rem; font-weight: 700; letter-spacing: 0.1em;
        text-transform: uppercase; color: __ACCENT__; margin-bottom: 0.2rem;
    }
    .top-banner h1 { font-size: 1.4rem; font-weight: 800; color: #FFFFFF; margin: 0; padding: 0; line-height: 1.25; }
    .top-banner p { font-size: 0.85rem; color: #B9CCEB; margin: 0.3rem 0 0 0; }

    /* ---------- Section label ---------- */
    .sec-label {
        font-size: 0.78rem; font-weight: 700; letter-spacing: 0.07em;
        text-transform: uppercase; color: __NAVY_3__;
        margin: 1rem 0 0.55rem 0; display: flex; align-items: center; gap: 0.5rem;
    }
    .sec-label::before {
        content: ""; width: 4px; height: 14px; border-radius: 2px; background: __ACCENT__; display: inline-block;
    }

    /* ---------- KPI ---------- */
    .kpi-card {
        background: #FFFFFF; border: 1px solid __LINE__; border-radius: 12px;
        padding: 1rem 1.15rem; height: 100%;
        box-shadow: 0 1px 3px rgba(4, 25, 59, 0.05);
    }
    .kpi-profit { border-left: 4px solid __PROFIT__; }
    .kpi-loss { border-left: 4px solid __LOSS__; }
    .kpi-warn { border-left: 4px solid __WARN__; }
    .kpi-neutral { border-left: 4px solid __NAVY_3__; }
    .kpi-title { font-size: 0.76rem; font-weight: 600; color: __MUTED__; margin-bottom: 0.35rem; }
    .kpi-value { font-size: 1.4rem; font-weight: 800; line-height: 1.2; color: __INK__; }
    .kpi-value-profit { color: #047857; }
    .kpi-value-loss { color: #B91C1C; }
    .kpi-value-warn { color: #B45309; }
    .kpi-sub { font-size: 0.75rem; color: __MUTED__; margin-top: 0.35rem; }

    /* ---------- Brief ---------- */
    .brief-card {
        background: #FFFFFF; border: 1px solid __LINE__; border-radius: 12px;
        padding: 1rem 1.2rem; height: 100%;
    }
    .brief-tag {
        display: inline-block; font-size: 0.68rem; font-weight: 700; text-transform: uppercase;
        letter-spacing: 0.06em; padding: 0.2rem 0.55rem; border-radius: 4px; margin-bottom: 0.5rem;
    }
    .tag-green { background: #D1FAE5; color: #065F46; }
    .tag-red { background: #FEE2E2; color: #991B1B; }
    .tag-blue { background: __ACCENT_SOFT__; color: __NAVY_3__; }
    .brief-text { font-size: 0.85rem; color: #25364F; line-height: 1.55; margin: 0; }

    /* ---------- Tabs (selector ganda agar cocok di berbagai versi Streamlit) ---------- */
    div[data-baseweb="tab-list"] { gap: 0.25rem; }
    button[role="tab"], button[data-baseweb="tab"] {
        color: __MUTED__ !important;
        font-weight: 600 !important;
    }
    button[role="tab"] *, button[data-baseweb="tab"] * {
        color: inherit !important;
        font-weight: 600 !important;
        font-size: 0.87rem !important;
    }
    button[role="tab"][aria-selected="true"], button[data-baseweb="tab"][aria-selected="true"] {
        color: __NAVY_3__ !important;
    }
    div[data-baseweb="tab-highlight"], [data-baseweb="tab-highlight"] { background-color: __ACCENT__ !important; }
    div[data-baseweb="tab-border"], [data-baseweb="tab-border"] { background-color: __LINE__ !important; }
</style>
"""

_css = CSS_TEMPLATE
for _k, _v in BRAND.items():
    _css = _css.replace(f"__{_k.upper()}__", _v)
st.markdown(_css, unsafe_allow_html=True)


# ==========================================
# HELPER UMUM
# ==========================================
def logo_html(height=54):
    mime = {"png": "image/png", "jpg": "image/jpeg", "jpeg": "image/jpeg", "webp": "image/webp", "svg": "image/svg+xml"}
    for name in ("logo.png", "logo.webp", "logo.jpg", "logo.jpeg", "logo.svg"):
        if os.path.exists(name):
            with open(name, "rb") as f:
                b64 = base64.b64encode(f.read()).decode()
            src = f"data:{mime[name.rsplit('.', 1)[1]]};base64,{b64}"
            return f'<img class="brand-logo" src="{src}" alt="RAPSPOINT" style="height:{height}px">'
    return f'<img class="brand-logo" src="{LOGO_URL}" alt="RAPSPOINT" style="height:{height}px" referrerpolicy="no-referrer">'


def month_label(period_str):
    try:
        y, m = str(period_str).split("-")
        return f"{ID_MONTHS[int(m) - 1]} {y}"
    except Exception:
        return str(period_str)


def idn(x, d=0):
    """Format angka gaya Indonesia: titik ribuan, koma desimal (1.234,5)."""
    s = f"{x:,.{d}f}"
    return s.replace(",", "§").replace(".", ",").replace("§", ".")


def fmt_pct(x, d=1):
    return f"{idn(x, d)}%"


def format_rp_short(val):
    sign = "-" if val < 0 else ""
    v = abs(val)
    if v >= 1e9:
        return f"{sign}Rp {idn(v / 1e9, 2)} M"
    elif v >= 1e6:
        return f"{sign}Rp {idn(v / 1e6, 2)} Jt"
    return f"{sign}Rp {idn(v, 0)}"


def fmt_rp(x):
    return f"{'-' if x < 0 else ''}Rp {idn(abs(x), 0)}"


def pct_change(new, old):
    if old == 0:
        return None
    return (new - old) / abs(old) * 100


def show_chart(fig, key):
    try:
        st.plotly_chart(fig, width="stretch", key=key)
    except Exception:
        st.plotly_chart(fig, use_container_width=True, key=key)


def show_table(df):
    try:
        st.dataframe(df, width="stretch", hide_index=True)
    except Exception:
        st.dataframe(df, use_container_width=True, hide_index=True)


def base_layout(fig, title, height=420, top=70):
    fig.update_layout(
        title=dict(text=title, font=dict(size=14, color=BRAND["ink"]), x=0.02, y=0.96, xanchor="left", yanchor="top"),
        height=height,
        paper_bgcolor="#FFFFFF",
        plot_bgcolor="#FFFFFF",
        font=dict(family="Plus Jakarta Sans, sans-serif", color=BRAND["ink"], size=12),
        margin=dict(t=top, l=25, r=25, b=40),
        separators=",.",  # desimal koma, ribuan titik
    )
    fig.update_xaxes(gridcolor="#EEF2F8", linecolor=BRAND["line"])
    fig.update_yaxes(gridcolor="#EEF2F8", zerolinecolor=BRAND["line"], exponentformat="none")
    return fig


def render_kpi_card(title, value, subtitle, variant="neutral"):
    value_cls = f"kpi-value kpi-value-{variant}" if variant != "neutral" else "kpi-value"
    st.markdown(
        f"""
    <div class="kpi-card kpi-{variant}">
        <div class="kpi-title">{title}</div>
        <div class="{value_cls}">{value}</div>
        <div class="kpi-sub">{subtitle}</div>
    </div>
    """,
        unsafe_allow_html=True,
    )


def render_brief(tag_text, tag_cls, body_html):
    st.markdown(
        f"""
    <div class="brief-card">
        <span class="brief-tag {tag_cls}">{tag_text}</span>
        <p class="brief-text">{body_html}</p>
    </div>
    """,
        unsafe_allow_html=True,
    )


# ==========================================
# PIPELINE ETL & DATA CLEANING OTOMATIS
# ==========================================
def run_etl_pipeline(uploaded_file):
    xls = pd.ExcelFile(uploaded_file)
    sheet_target = "Lembar1" if "Lembar1" in xls.sheet_names else xls.sheet_names[0]
    df_raw = pd.read_excel(xls, sheet_name=sheet_target)

    if not REQUIRED_RAW_COLS.issubset(set(df_raw.columns)):
        missing = REQUIRED_RAW_COLS - set(df_raw.columns)
        raise ValueError(f"Kolom wajib tidak ditemukan: {', '.join(missing)}")

    df_raw = df_raw[df_raw["Nomor Transaksi"].notna()].copy()
    df_raw["Nomor Transaksi"] = df_raw["Nomor Transaksi"].astype(str).str.strip()
    df_raw = df_raw[~df_raw["Nomor Transaksi"].isin(["0", "", "nan", "None"])].copy()

    for col in ["Jenis Masalah", "Admin Service Proses"]:
        df_raw[col] = df_raw[col].astype(str).str.strip()
    df_raw["Harga Jual"] = pd.to_numeric(df_raw["Harga Jual"], errors="coerce").fillna(0)

    total_awal = len(df_raw)
    df_tiket = df_raw.drop_duplicates().copy().reset_index(drop=True)
    duplikat_dihapus = total_awal - len(df_tiket)

    # Ekstraksi Tanggal dari SELL-YYYY-MMDD-XXXX
    extracted = df_tiket["Nomor Transaksi"].str.extract(r"^SELL-(\d{4})-(\d{2})(\d{2})-")
    df_tiket["Tanggal_Asli"] = pd.to_datetime(
        extracted[0] + "-" + extracted[1] + "-" + extracted[2],
        errors="coerce",
    )
    df_tiket["Sumber_Tanggal"] = np.where(
        df_tiket["Tanggal_Asli"].notna(),
        "Ekstrak Nomor Transaksi",
        "Estimasi Logis (Non-SELL)",
    )

    # Imputasi tanggal logis pada periode aktif Q1 2026 untuk kode tanpa tanggal
    rng = np.random.default_rng(seed=42)
    valid_q1_dates = df_tiket.loc[
        (df_tiket["Tanggal_Asli"] >= "2026-01-01") & (df_tiket["Tanggal_Asli"] <= "2026-03-31"),
        "Tanggal_Asli",
    ]
    pool_dates = valid_q1_dates if len(valid_q1_dates) > 0 else df_tiket["Tanggal_Asli"].dropna()

    tx_tanpa_tgl = df_tiket.loc[df_tiket["Tanggal_Asli"].isna(), "Nomor Transaksi"].unique()
    sampled_dates = rng.choice(pool_dates.values, size=len(tx_tanpa_tgl), replace=True)
    imputed_map = dict(zip(tx_tanpa_tgl, pd.to_datetime(sampled_dates)))

    df_tiket["Tanggal"] = df_tiket["Tanggal_Asli"].fillna(df_tiket["Nomor Transaksi"].map(imputed_map))
    df_tiket["Periode_Bulan"] = df_tiket["Tanggal"].dt.to_period("M").astype(str)

    tier_map = {
        "Refund": T1,
        "Claim Garansi": T1,
        "Hackback": T1,
        "Data Hilang": T1,
        "Beda Spesifikasi": T1,
        "Admin Bermasalah": T1,
        "Kontak GM": T2,
        "Third Party": T2,
        "Akun Nabrak": T2,
        "Trick": T2,
        "Amankan Akun": T2,
        "Bayar 2 Bulan": T2,
        "Ganti Email": T3,
        "Login Zimbra": T3,
        "Login Moonton": T3,
        "Ganti Password Zimbra": T3,
        "Zimbra Internal / Localhost": T3,
        "Masalah Lain": T3,
        "Gmail Non": T3,
    }
    priority_map = {T1: 1, T2: 2, T3: 3}

    df_tiket["Tier_Dampak"] = df_tiket["Jenis Masalah"].map(tier_map).fillna(T3)
    df_tiket["Prioritas_Tier"] = df_tiket["Tier_Dampak"].map(priority_map)
    df_tiket["Status_Nominal"] = np.where(df_tiket["Harga Jual"] > 0, "Bernilai Nominal", "Non-Nominal (Rp 0)")

    df_unik = (
        df_tiket.sort_values(["Nomor Transaksi", "Prioritas_Tier"])
        .groupby("Nomor Transaksi", as_index=False)
        .agg(
            Harga_Jual=("Harga Jual", "first"),
            Tanggal=("Tanggal", "first"),
            Periode_Bulan=("Periode_Bulan", "first"),
            Sumber_Tanggal=("Sumber_Tanggal", "first"),
            Tier_Dampak=("Tier_Dampak", "first"),
            Masalah_Utama=("Jenis Masalah", "first"),
            Daftar_Masalah=("Jenis Masalah", lambda x: ", ".join(dict.fromkeys(x))),
            Jumlah_Tiket=("Jenis Masalah", "count"),
            Admin_Penangan=("Admin Service Proses", lambda x: ", ".join(dict.fromkeys(x))),
            Status_Nominal=("Status_Nominal", "first"),
        )
    )

    df_tiket_save = df_tiket.drop(columns=["Tanggal_Asli", "Prioritas_Tier"])
    with sqlite3.connect(DB_PATH) as conn:
        df_unik.to_sql("transaksi_unik", conn, if_exists="replace", index=False)
        df_tiket_save.to_sql("tiket_clean", conn, if_exists="replace", index=False)

    return {
        "total_awal": total_awal,
        "duplikat_dihapus": duplikat_dihapus,
        "tiket_bersih": len(df_tiket_save),
        "transaksi_unik": len(df_unik),
        "tgl_asli": int((df_unik["Sumber_Tanggal"] == "Ekstrak Nomor Transaksi").sum()),
        "tgl_estimasi": int((df_unik["Sumber_Tanggal"] == "Estimasi Logis (Non-SELL)").sum()),
    }


def init_db():
    with sqlite3.connect(DB_PATH) as conn:
        cursor = conn.cursor()
        cursor.execute("SELECT name FROM sqlite_master WHERE type='table' AND name='transaksi_unik'")
        if cursor.fetchone() is None:
            return False
        cols = [row[1] for row in cursor.execute("PRAGMA table_info(transaksi_unik)").fetchall()]
        return "Sumber_Tanggal" in cols


@st.cache_data
def load_data():
    with sqlite3.connect(DB_PATH) as conn:
        df_unik = pd.read_sql("SELECT * FROM transaksi_unik", conn)
        df_tiket = pd.read_sql("SELECT * FROM tiket_clean", conn)
    return df_unik, df_tiket


# ==========================================
# FORECAST: 3 BULAN KE BELAKANG -> 3 BULAN KE DEPAN
# ==========================================
def build_forecast(df_unik, anchor, margin_asumsi=0.20, efisiensi_bulanan=0.03):
    """3 bulan aktual berakhir di `anchor` (format 'YYYY-MM') + 3 bulan prediksi sesudahnya."""
    anchor_p = pd.Period(anchor, freq="M")
    act_months = [str(anchor_p - 2), str(anchor_p - 1), str(anchor_p)]
    fut_months = [str(anchor_p + 1), str(anchor_p + 2), str(anchor_p + 3)]

    def monthly_sum(tier):
        s = df_unik[df_unik["Tier_Dampak"] == tier].groupby("Periode_Bulan")["Harga_Jual"].sum()
        return s.reindex(act_months, fill_value=0).astype(float).values

    omzet_act = monthly_sum(T3)
    loss_act = monthly_sum(T1)
    profit_act = omzet_act * margin_asumsi

    # Rata-rata tertimbang: bulan terbaru berbobot paling besar
    weights = np.array([0.2, 0.3, 0.5])
    base_profit = float(np.dot(profit_act, weights))
    base_loss = float(np.dot(loss_act, weights))

    rows = []
    for i, bln in enumerate(act_months):
        rows.append({
            "Periode_Bulan": bln,
            "Fase_Periode": "Aktual",
            "Omzet_Terselamatkan": omzet_act[i],
            "Keuntungan_Rp": profit_act[i],
            "Kerugian_Rp": loss_act[i],
            "Net_Profit_Loss_Rp": profit_act[i] - loss_act[i],
        })
    for idx, bln in enumerate(fut_months, start=1):
        est_profit = base_profit * (1 + efisiensi_bulanan) ** idx
        est_loss = base_loss * max(0.35, (1 - efisiensi_bulanan) ** idx)
        rows.append({
            "Periode_Bulan": bln,
            "Fase_Periode": "Prediksi",
            "Omzet_Terselamatkan": est_profit / margin_asumsi if margin_asumsi > 0 else 0,
            "Keuntungan_Rp": est_profit,
            "Kerugian_Rp": est_loss,
            "Net_Profit_Loss_Rp": est_profit - est_loss,
        })
    res = pd.DataFrame(rows)
    res["Label_Bulan"] = res["Periode_Bulan"].map(month_label)
    return res


def pct_text(p):
    if p is None:
        return "tidak dapat dihitung (basis 0)"
    arrow = "naik" if p >= 0 else "turun"
    return f"{arrow} {fmt_pct(abs(p))}"


# ==========================================
# SIDEBAR NAVIGASI
# ==========================================
st.sidebar.markdown(
    f'<div class="side-brand">{logo_html(44)}<div class="side-sub">Financial & Risk Intelligence</div></div>',
    unsafe_allow_html=True,
)
menu = st.sidebar.radio("Navigasi Halaman", ["Executive Dashboard", "Upload & ETL Data Mentah"])

has_data = init_db()

if menu == "Upload & ETL Data Mentah" or not has_data:
    st.markdown(
        f"""
    <div class="top-banner">
        {logo_html(54)}
        <div class="divider"></div>
        <div>
            <div class="eyebrow">Data Pipeline & Cleansing</div>
            <h1>Import Data Transaksi Mentah</h1>
            <p>Unggah file Excel mentah (Data-DM.xlsx) untuk menjalankan pembersihan duplikat, ekstraksi tanggal transaksi, dan pembaruan database otomatis.</p>
        </div>
    </div>
    """,
        unsafe_allow_html=True,
    )

    uploaded = st.file_uploader("Pilih file Excel (.xlsx)", type=["xlsx"])
    if uploaded is not None:
        if st.button("Proses & Simpan ke Database", type="primary"):
            try:
                with st.spinner("Menjalankan validasi struktur, deduplikasi, dan ekstraksi tanggal..."):
                    stats = run_etl_pipeline(uploaded)
                    st.cache_data.clear()

                st.success("Data berhasil diproses dan disimpan ke database.")
                c1, c2, c3, c4 = st.columns(4)
                with c1:
                    render_kpi_card("Baris Mentah Awal", idn(stats["total_awal"]), "Total baris terbaca")
                with c2:
                    render_kpi_card("Duplikat Dihapus", idn(stats["duplikat_dihapus"]), "Baris kembar identik", "loss")
                with c3:
                    render_kpi_card("Tiket Layanan Bersih", idn(stats["tiket_bersih"]), "Level beban kerja admin")
                with c4:
                    render_kpi_card(
                        "Transaksi Unik",
                        idn(stats["transaksi_unik"]),
                        f"{idn(stats['tgl_asli'])} tgl asli | {idn(stats['tgl_estimasi'])} estimasi",
                        "profit",
                    )
            except Exception as e:
                st.error(f"Gagal memproses file: {e}")
    st.stop()


# ==========================================
# HALAMAN EXECUTIVE DASHBOARD
# ==========================================
df_unik, df_tiket = load_data()

st.markdown(
    f"""
<div class="top-banner">
    {logo_html(54)}
    <div class="divider"></div>
    <div>
        <div class="eyebrow">Management System Reporting</div>
        <h1>Analisis Beban Kerugian & Proyeksi Keuntungan–Kerugian</h1>
        <p>Sumber kerugian yang paling membebani perusahaan, serta prediksi 3 bulan terakhir (aktual) hingga 3 bulan ke depan.</p>
    </div>
</div>
""",
    unsafe_allow_html=True,
)

# ---------- Sidebar Filter (tanpa tag/multiselect agar rapi & tidak terpotong) ----------
st.sidebar.markdown("---")
st.sidebar.markdown("### Filter Data Historis")
all_periods = sorted([p for p in df_unik["Periode_Bulan"].dropna().unique().tolist() if p != "NaT"])

if len(all_periods) >= 2:
    lo, hi = st.sidebar.select_slider(
        "Rentang Periode",
        options=all_periods,
        value=(all_periods[0], all_periods[-1]),
        format_func=month_label,
    )
    selected_periods = [p for p in all_periods if lo <= p <= hi]
else:
    selected_periods = all_periods
st.sidebar.caption(f"{len(selected_periods)} dari {len(all_periods)} bulan ditampilkan")

st.sidebar.markdown("**Kategori Dampak Finansial**")
all_tiers = sorted(df_unik["Tier_Dampak"].dropna().unique().tolist())
selected_tiers = []
for _t in all_tiers:
    if st.sidebar.checkbox(TIER_SHORT.get(_t, _t), value=True, key=f"tier_{_t}"):
        selected_tiers.append(_t)
if not selected_tiers:
    st.sidebar.warning("Pilih minimal satu kategori. Sementara semua kategori ditampilkan.")
    selected_tiers = all_tiers

f_unik = df_unik[(df_unik["Periode_Bulan"].isin(selected_periods)) & (df_unik["Tier_Dampak"].isin(selected_tiers))]
f_tiket = df_tiket[(df_tiket["Periode_Bulan"].isin(selected_periods)) & (df_tiket["Tier_Dampak"].isin(selected_tiers))]

# ==========================================
# RINGKASAN POSISI HISTORIS
# ==========================================
total_nominal = f_unik["Harga_Jual"].sum()
kerugian_t1 = f_unik[f_unik["Tier_Dampak"] == T1]["Harga_Jual"].sum()
risiko_t2 = f_unik[f_unik["Tier_Dampak"] == T2]["Harga_Jual"].sum()
aman_t3 = f_unik[f_unik["Tier_Dampak"] == T3]["Harga_Jual"].sum()
n_t1 = int((f_unik["Tier_Dampak"] == T1).sum())
n_t2 = int((f_unik["Tier_Dampak"] == T2).sum())
n_t3 = int((f_unik["Tier_Dampak"] == T3).sum())
rasio_rugi = (kerugian_t1 / total_nominal * 100) if total_nominal > 0 else 0
rasio_aman = (aman_t3 / total_nominal * 100) if total_nominal > 0 else 0

st.markdown('<div class="sec-label">Ringkasan Historis (Data Terfilter)</div>', unsafe_allow_html=True)
col_k1, col_k2, col_k3, col_k4 = st.columns(4)
with col_k1:
    render_kpi_card(
        "Omzet Terselamatkan (Profit Base)",
        format_rp_short(aman_t3),
        f"{fmt_pct(rasio_aman)} dari total nilai ({idn(n_t3)} transaksi)",
        "profit",
    )
with col_k2:
    render_kpi_card(
        "Kerugian Langsung (Direct Loss)",
        format_rp_short(kerugian_t1),
        f"{fmt_pct(rasio_rugi)} dari total nilai ({idn(n_t1)} transaksi)",
        "loss",
    )
with col_k3:
    render_kpi_card("Nilai Dalam Eskalasi (Tier 2)", format_rp_short(risiko_t2), f"{idn(n_t2)} transaksi berisiko tinggi", "warn")
with col_k4:
    render_kpi_card(
        "Total Nilai Transaksi Unik",
        format_rp_short(total_nominal),
        f"{idn(len(f_unik))} transaksi unik | {idn(len(f_tiket))} tiket",
        "neutral",
    )

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# ==========================================
# TABS
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs(
    [
        "Sumber Kerugian Terbesar",
        "Prediksi −3 s.d. +3 Bulan",
        "Kinerja & Beban Kerja Admin",
        "Audit Data Bersih & Tanggal",
    ]
)

BAR_REDS = ["#991B1B", "#DC2626", "#F97316", "#F59E0B", "#FBBF24", "#94A3B8", "#CBD5E1"]

# --- TAB 1: SUMBER KERUGIAN YANG PALING MEMBEBANI ---
with tab1:
    inc_t2 = st.checkbox(
        "Sertakan Tier 2 (Risiko & Eskalasi) sebagai potensi beban",
        value=False,
        help="Default hanya Tier 1 (kerugian langsung yang benar-benar keluar). Centang untuk melihat beban termasuk kasus yang masih dalam eskalasi.",
    )
    tiers_loss = [T1] + ([T2] if inc_t2 else [])

    # Analisis kerugian hanya mengikuti filter periode (bukan filter kategori sidebar)
    base_u = df_unik[df_unik["Periode_Bulan"].isin(selected_periods)]
    loss_u = base_u[base_u["Tier_Dampak"].isin(tiers_loss)]

    if loss_u.empty or loss_u["Harga_Jual"].sum() <= 0:
        st.info("Belum ada nilai kerugian pada periode yang dipilih.")
    else:
        grp = (
            loss_u.groupby("Masalah_Utama", as_index=False)
            .agg(
                Jumlah_Transaksi=("Nomor Transaksi", "count"),
                Total_Kerugian=("Harga_Jual", "sum"),
                Rata_Rata=("Harga_Jual", "mean"),
            )
            .sort_values("Total_Kerugian", ascending=False)
            .reset_index(drop=True)
        )
        total_loss = grp["Total_Kerugian"].sum()
        grp["Share"] = grp["Total_Kerugian"] / total_loss * 100
        grp["Cum"] = grp["Share"].cumsum()

        top = grp.iloc[0]
        top3_share = grp["Share"].head(3).sum()
        n80 = int(min(len(grp), (grp["Cum"] < 80).sum() + 1))
        priciest = grp.sort_values("Rata_Rata").iloc[-1]

        st.markdown('<div class="sec-label">Siapa yang Paling Membebani Perusahaan</div>', unsafe_allow_html=True)
        a1, a2, a3, a4 = st.columns(4)
        with a1:
            render_kpi_card("Total Beban Terukur", format_rp_short(total_loss), f"{idn(int(grp['Jumlah_Transaksi'].sum()))} transaksi bermasalah", "loss")
        with a2:
            render_kpi_card("Penyumbang Terbesar", top["Masalah_Utama"], f"{format_rp_short(top['Total_Kerugian'])} · {fmt_pct(top['Share'])} dari total", "loss")
        with a3:
            render_kpi_card("3 Penyumbang Teratas", fmt_pct(top3_share), ", ".join(grp["Masalah_Utama"].head(3).tolist()), "warn")
        with a4:
            render_kpi_card(
                "Kasus Paling Mahal per Transaksi",
                priciest["Masalah_Utama"],
                f"Rata-rata {format_rp_short(priciest['Rata_Rata'])} per transaksi",
                "neutral",
            )

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

        gl, gr = st.columns([1.35, 1])
        with gl:
            fig_par = go.Figure()
            fig_par.add_trace(
                go.Bar(
                    x=grp["Masalah_Utama"],
                    y=grp["Total_Kerugian"] / JT,
                    name="Total Kerugian",
                    marker_color=BRAND["loss"],
                    text=[format_rp_short(v) for v in grp["Total_Kerugian"]],
                    textposition="outside",
                    cliponaxis=False,
                    hovertemplate="%{x}<br>Rp %{y:,.1f} Jt<extra></extra>",
                )
            )
            fig_par.add_trace(
                go.Scatter(
                    x=grp["Masalah_Utama"],
                    y=grp["Cum"],
                    name="Kumulatif %",
                    yaxis="y2",
                    mode="lines+markers",
                    line=dict(color=BRAND["navy_3"], width=2.5),
                    marker=dict(size=7),
                    hovertemplate="%{x}<br>Kumulatif %{y:.1f}%<extra></extra>",
                )
            )
            # Garis acuan 80% pada sumbu kanan
            fig_par.add_shape(
                type="line", xref="paper", x0=0, x1=1, yref="y2", y0=80, y1=80,
                line=dict(color="#94A3B8", width=1.2, dash="dot"),
            )
            fig_par.add_annotation(
                xref="paper", x=0.995, xanchor="right", yref="y2", y=80, yanchor="bottom",
                text="batas 80%", showarrow=False, font=dict(size=10, color=BRAND["muted"]),
            )
            fig_par = base_layout(fig_par, "Pareto: Sumber Kerugian & Kontribusi Kumulatif", height=460, top=95)
            fig_par.update_layout(
                yaxis=dict(title="Total Kerugian (Rp juta)", gridcolor="#EEF2F8"),
                yaxis2=dict(
                    title="Kumulatif (%)",
                    overlaying="y",
                    side="right",
                    range=[0, 105],
                    tickmode="array",
                    tickvals=[0, 20, 40, 60, 80, 100],
                    ticktext=["0%", "20%", "40%", "60%", "80%", "100%"],
                    showgrid=False,
                ),
                legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0),
                xaxis=dict(tickangle=-25),
            )
            show_chart(fig_par, "pareto_loss")
        with gr:
            fig_share = px.pie(
                grp,
                values="Total_Kerugian",
                names="Masalah_Utama",
                hole=0.55,
                color_discrete_sequence=BAR_REDS,
            )
            fig_share.update_traces(textinfo="percent", sort=False)
            fig_share = base_layout(fig_share, "Porsi Beban per Jenis Masalah", height=460, top=95)
            fig_share.update_layout(legend=dict(orientation="h", y=-0.15))
            show_chart(fig_share, "share_loss")

        # Tren bulanan per jenis masalah (satuan Juta Rupiah)
        top5 = grp["Masalah_Utama"].head(5).tolist()
        trend = loss_u.copy()
        trend["Kelompok"] = np.where(trend["Masalah_Utama"].isin(top5), trend["Masalah_Utama"], "Lainnya")
        trend = trend.groupby(["Periode_Bulan", "Kelompok"], as_index=False)["Harga_Jual"].sum()
        trend["Kerugian_Jt"] = trend["Harga_Jual"] / JT
        trend["Label_Bulan"] = trend["Periode_Bulan"].map(month_label)
        order_months = sorted(trend["Periode_Bulan"].unique().tolist())
        fig_trend = px.bar(
            trend.sort_values("Periode_Bulan"),
            x="Label_Bulan",
            y="Kerugian_Jt",
            color="Kelompok",
            barmode="stack",
            category_orders={"Label_Bulan": [month_label(m) for m in order_months], "Kelompok": top5 + ["Lainnya"]},
            color_discrete_sequence=BAR_REDS,
            labels={"Kerugian_Jt": "Kerugian (Rp juta)", "Label_Bulan": "", "Kelompok": ""},
        )
        fig_trend = base_layout(fig_trend, "Tren Bulanan Beban per Jenis Masalah (Top 5 + Lainnya)", height=420, top=95)
        fig_trend.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0))

        # Beban per admin (transaksi unik per admin)
        t_base = df_tiket[df_tiket["Periode_Bulan"].isin(selected_periods) & df_tiket["Tier_Dampak"].isin(tiers_loss)]
        adm = (
            t_base.drop_duplicates(["Admin Service Proses", "Nomor Transaksi"])
            .groupby("Admin Service Proses", as_index=False)
            .agg(Transaksi=("Nomor Transaksi", "nunique"), Nilai=("Harga Jual", "sum"))
            .sort_values("Nilai", ascending=False)
            .head(10)
            .sort_values("Nilai", ascending=True)
        )
        adm["Nilai_Jt"] = adm["Nilai"] / JT

        tl, tr = st.columns([1.3, 1])
        with tl:
            show_chart(fig_trend, "trend_loss")
        with tr:
            fig_adm = px.bar(
                adm,
                x="Nilai_Jt",
                y="Admin Service Proses",
                orientation="h",
                color_discrete_sequence=[BRAND["navy_3"]],
                labels={"Nilai_Jt": "Nilai kasus ditangani (Rp juta)", "Admin Service Proses": ""},
            )
            fig_adm = base_layout(fig_adm, "Top 10 Admin: Nilai Kasus Bermasalah", height=420, top=95)
            show_chart(fig_adm, "admin_loss")
            st.caption("Nilai kasus yang ditangani, bukan kesalahan admin. Transaksi yang ditangani lebih dari satu admin dihitung untuk tiap admin.")

        b1, b2, b3 = st.columns(3)
        with b1:
            render_brief(
                "Pemicu Utama",
                "tag-red",
                f"<b>{top['Masalah_Utama']}</b> menyumbang <b>{format_rp_short(top['Total_Kerugian'])}</b> "
                f"(<b>{fmt_pct(top['Share'])}</b>) dari seluruh beban, dari {idn(int(top['Jumlah_Transaksi']))} transaksi.",
            )
        with b2:
            render_brief(
                "Konsentrasi Risiko",
                "tag-blue",
                f"<b>{n80} dari {len(grp)}</b> jenis masalah sudah mewakili sekitar 80% total beban. "
                f"Fokus perbaikan di sini memberi dampak terbesar.",
            )
        with b3:
            render_brief(
                "Rekomendasi",
                "tag-green",
                f"Prioritaskan pencegahan <b>{top['Masalah_Utama']}</b> (verifikasi kepemilikan akun, escrow untuk seller baru), "
                f"lalu audit waktu respons admin pada kasus bernilai tinggi.",
            )

        st.markdown('<div class="sec-label">Rincian Peringkat Kerugian</div>', unsafe_allow_html=True)
        tbl = grp.copy()
        tbl.columns = ["Jenis Masalah", "Jumlah Transaksi", "Total Kerugian", "Rata-rata / Transaksi", "Porsi (%)", "Kumulatif (%)"]
        tbl["Jumlah Transaksi"] = tbl["Jumlah Transaksi"].map(lambda x: idn(x))
        tbl["Total Kerugian"] = tbl["Total Kerugian"].apply(fmt_rp)
        tbl["Rata-rata / Transaksi"] = tbl["Rata-rata / Transaksi"].apply(fmt_rp)
        tbl["Porsi (%)"] = tbl["Porsi (%)"].map(lambda x: fmt_pct(x))
        tbl["Kumulatif (%)"] = tbl["Kumulatif (%)"].map(lambda x: fmt_pct(x))
        show_table(tbl)

# --- TAB 2: PREDIKSI 3 BULAN KE BELAKANG s.d. 3 BULAN KE DEPAN ---
with tab2:
    if len(all_periods) == 0:
        st.info("Belum ada data periode untuk diproyeksikan.")
    else:
        c1, c2, c3 = st.columns(3)
        with c1:
            anchor = st.selectbox(
                "Bulan acuan (akhir data aktual)",
                options=all_periods,
                index=len(all_periods) - 1,
                format_func=month_label,
                help="3 bulan aktual berakhir di bulan ini; prediksi mencakup 3 bulan sesudahnya. Default: bulan terakhir yang ada di data.",
            )
        with c2:
            margin_sim = (
                st.slider("Margin keuntungan dari omzet terselamatkan (%)", min_value=5, max_value=50, value=20, step=5) / 100.0
            )
        with c3:
            efisiensi_sim = st.slider("Perbaikan operasional per bulan (%)", min_value=0, max_value=10, value=3, step=1) / 100.0

        df_proj = build_forecast(df_unik, anchor, margin_asumsi=margin_sim, efisiensi_bulanan=efisiensi_sim)
        act = df_proj[df_proj["Fase_Periode"] == "Aktual"]
        pred = df_proj[df_proj["Fase_Periode"] == "Prediksi"]

        profit_act, profit_pred = act["Keuntungan_Rp"].sum(), pred["Keuntungan_Rp"].sum()
        loss_act, loss_pred = act["Kerugian_Rp"].sum(), pred["Kerugian_Rp"].sum()
        net_act, net_pred = profit_act - loss_act, profit_pred - loss_pred
        rng_act = f"{month_label(act['Periode_Bulan'].iloc[0])} – {month_label(act['Periode_Bulan'].iloc[-1])}"
        rng_pred = f"{month_label(pred['Periode_Bulan'].iloc[0])} – {month_label(pred['Periode_Bulan'].iloc[-1])}"

        def delta_txt(new, old):
            p = pct_change(new, old)
            return "vs aktual: n/a" if p is None else f"{'+' if p >= 0 else '−'}{fmt_pct(abs(p))} vs aktual"

        st.markdown('<div class="sec-label">Arus Keuntungan (Estimasi dari Transaksi Terselamatkan)</div>', unsafe_allow_html=True)
        p1, p2, p3 = st.columns(3)
        with p1:
            render_kpi_card("Keuntungan Aktual (3 bulan)", format_rp_short(profit_act), rng_act, "profit")
        with p2:
            render_kpi_card("Prediksi Keuntungan (3 bulan)", format_rp_short(profit_pred), f"{rng_pred} · {delta_txt(profit_pred, profit_act)}", "profit")
        with p3:
            render_kpi_card("Asumsi Model", f"Margin {int(round(margin_sim * 100))}%", f"Perbaikan operasional {int(round(efisiensi_sim * 100))}% per bulan", "neutral")

        st.markdown('<div class="sec-label">Beban Kerugian (Kerugian Langsung Tier 1)</div>', unsafe_allow_html=True)
        l1, l2, l3 = st.columns(3)
        with l1:
            render_kpi_card("Kerugian Aktual (3 bulan)", format_rp_short(loss_act), rng_act, "loss")
        with l2:
            render_kpi_card("Prediksi Kerugian (3 bulan)", format_rp_short(loss_pred), f"{rng_pred} · {delta_txt(loss_pred, loss_act)}", "loss")
        with l3:
            render_kpi_card(
                "Selisih Bersih Prediksi",
                format_rp_short(net_pred),
                f"Aktual: {format_rp_short(net_act)}",
                "profit" if net_pred >= 0 else "loss",
            )

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

        g_left, g_right = st.columns([1.45, 1])
        labels = df_proj["Label_Bulan"].tolist()
        opac = [1.0] * 3 + [0.55] * 3
        hov = "%{x}<br>Rp %{y:,.1f} Jt<extra>%{fullData.name}</extra>"

        with g_left:
            fig_bar = go.Figure()
            fig_bar.add_trace(go.Bar(x=labels, y=df_proj["Keuntungan_Rp"] / JT, name=f"Keuntungan ({int(round(margin_sim * 100))}%)",
                                     marker=dict(color=BRAND["profit"], opacity=opac), hovertemplate=hov))
            fig_bar.add_trace(go.Bar(x=labels, y=df_proj["Kerugian_Rp"] / JT, name="Kerugian (Tier 1)",
                                     marker=dict(color=BRAND["loss"], opacity=opac), hovertemplate=hov))
            fig_bar.add_vrect(x0=2.5, x1=5.5, fillcolor=BRAND["accent"], opacity=0.07, line_width=0)
            fig_bar.add_shape(type="line", x0=2.5, x1=2.5, y0=0, y1=1, yref="paper", line=dict(color=BRAND["navy_3"], width=1.5, dash="dash"))
            fig_bar.add_annotation(x=1, y=1.03, yref="paper", text="Aktual (3 bulan terakhir)", showarrow=False, font=dict(size=11, color=BRAND["muted"]))
            fig_bar.add_annotation(x=4, y=1.03, yref="paper", text="Prediksi (3 bulan ke depan)", showarrow=False, font=dict(size=11, color=BRAND["navy_3"]))
            fig_bar.update_xaxes(type="category", categoryorder="array", categoryarray=labels)
            fig_bar = base_layout(fig_bar, "Keuntungan vs Kerugian: Aktual dan Prediksi", height=440, top=110)
            fig_bar.update_layout(
                barmode="group",
                bargap=0.25,
                yaxis=dict(title="Nominal (Rp juta)", gridcolor="#EEF2F8"),
                legend=dict(orientation="h", yanchor="bottom", y=1.1, xanchor="left", x=0),
            )
            show_chart(fig_bar, "fc_bar")

        with g_right:
            net_colors = [BRAND["profit"] if v >= 0 else BRAND["loss"] for v in df_proj["Net_Profit_Loss_Rp"]]
            fig_net = go.Figure()
            fig_net.add_trace(go.Bar(x=labels, y=df_proj["Net_Profit_Loss_Rp"] / JT, name="Selisih Bersih",
                                     marker=dict(color=net_colors, opacity=opac), hovertemplate=hov))
            fig_net.add_trace(
                go.Scatter(x=labels, y=df_proj["Net_Profit_Loss_Rp"] / JT, mode="lines+markers", name="Tren",
                           line=dict(color=BRAND["navy"], width=2), marker=dict(size=6), hovertemplate=hov)
            )
            fig_net.add_hline(y=0, line_color="#94A3B8", line_width=1)
            fig_net.add_shape(type="line", x0=2.5, x1=2.5, y0=0, y1=1, yref="paper", line=dict(color=BRAND["navy_3"], width=1.5, dash="dash"))
            fig_net.update_xaxes(type="category", categoryorder="array", categoryarray=labels)
            fig_net = base_layout(fig_net, "Selisih Bersih (Keuntungan − Kerugian)", height=440, top=110)
            fig_net.update_layout(yaxis=dict(title="Selisih Bersih (Rp juta)", gridcolor="#EEF2F8"), showlegend=False)
            show_chart(fig_net, "fc_net")

        i1, i2 = st.columns(2)
        with i1:
            verdict = "surplus" if net_pred >= 0 else "defisit"
            render_brief(
                "Proyeksi",
                "tag-blue",
                f"Selisih bersih 3 bulan ke depan diperkirakan <b>{format_rp_short(net_pred)}</b> ({verdict}), "
                f"dibanding <b>{format_rp_short(net_act)}</b> pada 3 bulan terakhir. Kerugian {pct_text(pct_change(loss_pred, loss_act))}, "
                f"keuntungan {pct_text(pct_change(profit_pred, profit_act))}.",
            )
        with i2:
            render_brief(
                "Catatan Metode",
                "tag-red",
                "Prediksi memakai rata-rata tertimbang 3 bulan aktual (bobot 20/30/50) lalu disesuaikan faktor perbaikan operasional. "
                "Ini model sederhana, bukan ramalan statistik. Keuntungan adalah estimasi dari asumsi margin, bukan laba akuntansi.",
            )

        st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
        df_table = df_proj[["Label_Bulan", "Fase_Periode", "Omzet_Terselamatkan", "Keuntungan_Rp", "Kerugian_Rp", "Net_Profit_Loss_Rp"]].copy()
        df_table.columns = ["Bulan", "Status", "Omzet Terselamatkan", "Keuntungan (Profit)", "Kerugian (Loss)", "Selisih Bersih (Net)"]
        for col in ["Omzet Terselamatkan", "Keuntungan (Profit)", "Kerugian (Loss)", "Selisih Bersih (Net)"]:
            df_table[col] = df_table[col].apply(fmt_rp)
        show_table(df_table)

# --- TAB 3: PERFORMA ADMIN ---
with tab3:
    df_admin = f_tiket.groupby(["Admin Service Proses", "Tier_Dampak"], as_index=False).agg(Jumlah_Tiket=("Nomor Transaksi", "count"))
    top_admins = f_tiket.groupby("Admin Service Proses")["Nomor Transaksi"].count().sort_values(ascending=False).head(15).index
    fig_admin = px.bar(
        df_admin[df_admin["Admin Service Proses"].isin(top_admins)],
        x="Admin Service Proses",
        y="Jumlah_Tiket",
        color="Tier_Dampak",
        barmode="stack",
        color_discrete_map=TIER_COLORS,
        labels={"Jumlah_Tiket": "Jumlah Tiket", "Admin Service Proses": "", "Tier_Dampak": ""},
    )
    fig_admin = base_layout(fig_admin, "Top 15 Admin Berdasarkan Volume Tiket Layanan", height=460, top=95)
    fig_admin.update_layout(legend=dict(orientation="h", yanchor="bottom", y=1.04, xanchor="left", x=0))
    show_chart(fig_admin, "admin_volume")

# --- TAB 4: AUDIT DATA BERSIH & TANGGAL ---
with tab4:
    st.caption("Menampilkan sampel 200 transaksi unik yang telah melalui proses deduplikasi dan penyelarasan tanggal.")
    show_table(f_unik.head(200))