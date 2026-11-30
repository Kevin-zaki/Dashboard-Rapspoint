import sqlite3
import numpy as np
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st

# ==========================================
# KONFIGURASI HALAMAN & DESIGN SYSTEM
# ==========================================
st.set_page_config(
    page_title="DM Financial & Risk Intelligence",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    @import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700&display=swap');

    html, body, [class*="css"] {
        font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    }

    /* Kanvas utama */
    .stApp {
        background-color: #f4f6f9;
        color: #0f172a;
    }

    /* Sidebar gelap elegan */
    section[data-testid="stSidebar"] {
        background-color: #0f172a;
        border-right: 1px solid #1e293b;
    }
    section[data-testid="stSidebar"] * {
        color: #e2e8f0 !important;
    }
    section[data-testid="stSidebar"] .stMultiSelect [data-baseweb="tag"] {
        background-color: #1e293b !important;
        border: 1px solid #334155 !important;
    }

    /* Top Header Bar */
    .top-banner {
        background-color: #ffffff;
        border: 1px solid #e2e8f0;
        border-top: 4px solid #0f766e;
        border-radius: 10px;
        padding: 1.25rem 1.5rem;
        margin-bottom: 1.25rem;
        box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
    }
    .top-banner .eyebrow {
        font-size: 0.75rem;
        font-weight: 700;
        letter-spacing: 0.08em;
        text-transform: uppercase;
        color: #0f766e;
        margin-bottom: 0.25rem;
    }
    .top-banner h1 {
        font-size: 1.45rem;
        font-weight: 700;
        color: #0f172a;
        margin: 0;
    }
    .top-banner p {
        font-size: 0.875rem;
        color: #64748b;
        margin: 0.3rem 0 0 0;
    }

    /* Section Title */
    .sec-label {
        font-size: 0.8rem;
        font-weight: 700;
        letter-spacing: 0.06em;
        text-transform: uppercase;
        color: #475569;
        margin: 0.75rem 0 0.5rem 0;
    }

    /* Kartu KPI Terpisah (Profit vs Loss) */
    .kpi-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1rem 1.15rem;
        box-shadow: 0 1px 2px rgba(15, 23, 42, 0.03);
        height: 100%;
    }
    .kpi-profit {
        border-left: 4px solid #059669;
    }
    .kpi-loss {
        border-left: 4px solid #dc2626;
    }
    .kpi-neutral {
        border-left: 4px solid #334155;
    }
    .kpi-title {
        font-size: 0.78rem;
        font-weight: 600;
        color: #64748b;
        margin-bottom: 0.35rem;
    }
    .kpi-value-profit {
        font-size: 1.35rem;
        font-weight: 700;
        color: #065f46;
        line-height: 1.2;
    }
    .kpi-value-loss {
        font-size: 1.35rem;
        font-weight: 700;
        color: #991b1b;
        line-height: 1.2;
    }
    .kpi-value-neutral {
        font-size: 1.35rem;
        font-weight: 700;
        color: #0f172a;
        line-height: 1.2;
    }
    .kpi-sub {
        font-size: 0.76rem;
        color: #64748b;
        margin-top: 0.35rem;
    }

    /* Panel Ringkasan Manajemen */
    .brief-card {
        background: #ffffff;
        border: 1px solid #e2e8f0;
        border-radius: 10px;
        padding: 1rem 1.2rem;
        height: 100%;
    }
    .brief-tag {
        display: inline-block;
        font-size: 0.7rem;
        font-weight: 700;
        text-transform: uppercase;
        letter-spacing: 0.05em;
        padding: 0.2rem 0.55rem;
        border-radius: 4px;
        margin-bottom: 0.5rem;
    }
    .tag-green { background: #d1fae5; color: #065f46; }
    .tag-red { background: #fee2e2; color: #991b1b; }
    .tag-slate { background: #e2e8f0; color: #1e293b; }
    .brief-text {
        font-size: 0.85rem;
        color: #334155;
        line-height: 1.5;
        margin: 0;
    }

    /* Merapikan Tab Navigasi */
    button[data-baseweb="tab"] {
        font-weight: 600 !important;
        font-size: 0.88rem !important;
        color: #475569 !important;
    }
    button[data-baseweb="tab"][aria-selected="true"] {
        color: #0f766e !important;
        border-bottom-color: #0f766e !important;
    }
</style>
""", unsafe_allow_html=True)

DB_PATH = "dm_reporting.db"
REQUIRED_RAW_COLS = {"Nomor Transaksi", "Harga Jual", "Jenis Masalah", "Admin Service Proses"}

MONTH_LABELS = {
    "2026-01": "Jan 2026",
    "2026-02": "Feb 2026",
    "2026-03": "Mar 2026",
    "2026-04": "Apr 2026",
    "2026-05": "Mei 2026",
    "2026-06": "Jun 2026",
    "2026-07": "Jul 2026",
    "2026-08": "Agu 2026",
    "2026-09": "Sep 2026",
    "2026-10": "Okt 2026",
    "2026-11": "Nov 2026",
}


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
        errors="coerce"
    )
    df_tiket["Sumber_Tanggal"] = np.where(
        df_tiket["Tanggal_Asli"].notna(),
        "Ekstrak Nomor Transaksi",
        "Estimasi Logis (Non-SELL)"
    )

    # Imputasi tanggal logis pada periode aktif Q1 2026 untuk kode tanpa tanggal
    rng = np.random.default_rng(seed=42)
    valid_q1_dates = df_tiket.loc[
        (df_tiket["Tanggal_Asli"] >= "2026-01-01") & (df_tiket["Tanggal_Asli"] <= "2026-03-31"),
        "Tanggal_Asli"
    ]
    pool_dates = valid_q1_dates if len(valid_q1_dates) > 0 else df_tiket["Tanggal_Asli"].dropna()

    tx_tanpa_tgl = df_tiket.loc[df_tiket["Tanggal_Asli"].isna(), "Nomor Transaksi"].unique()
    sampled_dates = rng.choice(pool_dates.values, size=len(tx_tanpa_tgl), replace=True)
    imputed_map = dict(zip(tx_tanpa_tgl, pd.to_datetime(sampled_dates)))

    df_tiket["Tanggal"] = df_tiket["Tanggal_Asli"].fillna(df_tiket["Nomor Transaksi"].map(imputed_map))
    df_tiket["Periode_Bulan"] = df_tiket["Tanggal"].dt.to_period("M").astype(str)

    tier_map = {
        "Refund": "Tier 1 - Kerugian Langsung",
        "Claim Garansi": "Tier 1 - Kerugian Langsung",
        "Hackback": "Tier 1 - Kerugian Langsung",
        "Data Hilang": "Tier 1 - Kerugian Langsung",
        "Beda Spesifikasi": "Tier 1 - Kerugian Langsung",
        "Admin Bermasalah": "Tier 1 - Kerugian Langsung",
        "Kontak GM": "Tier 2 - Risiko & Eskalasi",
        "Third Party": "Tier 2 - Risiko & Eskalasi",
        "Akun Nabrak": "Tier 2 - Risiko & Eskalasi",
        "Trick": "Tier 2 - Risiko & Eskalasi",
        "Amankan Akun": "Tier 2 - Risiko & Eskalasi",
        "Bayar 2 Bulan": "Tier 2 - Risiko & Eskalasi",
        "Ganti Email": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Login Zimbra": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Login Moonton": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Ganti Password Zimbra": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Zimbra Internal / Localhost": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Masalah Lain": "Tier 3 - Teknis Ringan (Terselamatkan)",
        "Gmail Non": "Tier 3 - Teknis Ringan (Terselamatkan)",
    }
    priority_map = {
        "Tier 1 - Kerugian Langsung": 1,
        "Tier 2 - Risiko & Eskalasi": 2,
        "Tier 3 - Teknis Ringan (Terselamatkan)": 3,
    }

    df_tiket["Tier_Dampak"] = df_tiket["Jenis Masalah"].map(tier_map).fillna("Tier 3 - Teknis Ringan (Terselamatkan)")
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


def format_rp_short(val):
    sign = "-" if val < 0 else ""
    v = abs(val)
    if v >= 1e9:
        return f"{sign}Rp {v/1e9:,.2f} M"
    elif v >= 1e6:
        return f"{sign}Rp {v/1e6:,.2f} Jt"
    return f"{sign}Rp {v:,.0f}"


def build_forecast_2026(df_unik, margin_asumsi=0.20, efisiensi_bulanan=0.03):
    q1_months = ["2026-01", "2026-02", "2026-03"]
    q1_df = df_unik[df_unik["Periode_Bulan"].isin(q1_months)].copy()

    monthly = q1_df.pivot_table(
        index="Periode_Bulan",
        columns="Tier_Dampak",
        values="Harga_Jual",
        aggfunc="sum",
        fill_value=0
    ).reindex(q1_months, fill_value=0).reset_index()

    monthly["Fase_Periode"] = "Aktual Q1 (Jan–Mar)"
    monthly["Omzet_Terselamatkan"] = monthly.get("Tier 3 - Teknis Ringan (Terselamatkan)", 0)
    monthly["Keuntungan_Rp"] = monthly["Omzet_Terselamatkan"] * margin_asumsi
    monthly["Kerugian_Rp"] = monthly.get("Tier 1 - Kerugian Langsung", 0)
    monthly["Net_Profit_Loss_Rp"] = monthly["Keuntungan_Rp"] - monthly["Kerugian_Rp"]

    weights = np.array([0.2, 0.3, 0.5])
    base_profit = np.dot(monthly["Keuntungan_Rp"].values, weights)
    base_loss = np.dot(monthly["Kerugian_Rp"].values, weights)

    future_months = [
        ("2026-04", "Prediksi Q2 (Apr–Jun)"),
        ("2026-05", "Prediksi Q2 (Apr–Jun)"),
        ("2026-06", "Prediksi Q2 (Apr–Jun)"),
        ("2026-07", "Proyeksi Lanjutan (Jul–Nov)"),
        ("2026-08", "Proyeksi Lanjutan (Jul–Nov)"),
        ("2026-09", "Proyeksi Lanjutan (Jul–Nov)"),
        ("2026-10", "Proyeksi Lanjutan (Jul–Nov)"),
        ("2026-11", "Proyeksi Lanjutan (Jul–Nov)"),
    ]

    forecast_rows = []
    for idx, (bln, fase) in enumerate(future_months, start=1):
        factor_up = (1 + efisiensi_bulanan) ** idx
        factor_down = max(0.35, (1 - efisiensi_bulanan) ** idx)

        est_profit = base_profit * factor_up
        est_loss = base_loss * factor_down
        forecast_rows.append({
            "Periode_Bulan": bln,
            "Fase_Periode": fase,
            "Omzet_Terselamatkan": est_profit / margin_asumsi if margin_asumsi > 0 else 0,
            "Keuntungan_Rp": est_profit,
            "Kerugian_Rp": est_loss,
            "Net_Profit_Loss_Rp": est_profit - est_loss
        })

    cols = ["Periode_Bulan", "Fase_Periode", "Omzet_Terselamatkan", "Keuntungan_Rp", "Kerugian_Rp", "Net_Profit_Loss_Rp"]
    res = pd.concat([monthly[cols], pd.DataFrame(forecast_rows)[cols]], ignore_index=True)
    res["Label_Bulan"] = res["Periode_Bulan"].map(MONTH_LABELS)
    return res


def render_kpi_card(title, value, subtitle, variant="neutral"):
    st.markdown(f"""
    <div class="kpi-card kpi-{variant}">
        <div class="kpi-title">{title}</div>
        <div class="kpi-value-{variant}">{value}</div>
        <div class="kpi-sub">{subtitle}</div>
    </div>
    """, unsafe_allow_html=True)


# ==========================================
# SIDEBAR NAVIGASI
# ==========================================
st.sidebar.markdown("## DM Analytics")
st.sidebar.caption("Management Reporting System")
menu = st.sidebar.radio("Navigasi Halaman", ["Executive Dashboard", "Upload & ETL Data Mentah"])

has_data = init_db()

if menu == "Upload & ETL Data Mentah" or not has_data:
    st.markdown("""
    <div class="top-banner">
        <div class="eyebrow">Data Pipeline & Cleansing</div>
        <h1>Import Data Transaksi Mentah</h1>
        <p>Unggah file Excel mentah (Data-DM.xlsx) untuk menjalankan pembersihan duplikat, ekstraksi tanggal transaksi, dan pembaruan database otomatis.</p>
    </div>
    """, unsafe_allow_html=True)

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
                    render_kpi_card("Baris Mentah Awal", f"{stats['total_awal']:,}", "Total baris terbaca")
                with c2:
                    render_kpi_card("Duplikat Dihapus", f"{stats['duplikat_dihapus']:,}", "Baris kembar identik", "loss")
                with c3:
                    render_kpi_card("Tiket Layanan Bersih", f"{stats['tiket_bersih']:,}", "Level beban kerja admin")
                with c4:
                    render_kpi_card("Transaksi Unik", f"{stats['transaksi_unik']:,}", f"{stats['tgl_asli']:,} tgl asli | {stats['tgl_estimasi']:,} estimasi", "profit")
            except Exception as e:
                st.error(f"Gagal memproses file: {e}")
    st.stop()


# ==========================================
# HALAMAN EXECUTIVE DASHBOARD
# ==========================================
df_unik, df_tiket = load_data()

st.markdown("""
<div class="top-banner">
    <div class="eyebrow">Management System Reporting</div>
    <h1>Analisis Beban Kerugian & Proyeksi Kinerja Keuangan 2026</h1>
    <p>Pemantauan terpisah arus keuntungan (transaksi terselamatkan) dan beban kerugian aktual serta proyeksi Januari – November 2026.</p>
</div>
""", unsafe_allow_html=True)

# Sidebar Filter
st.sidebar.markdown("---")
st.sidebar.markdown("### Filter Data Historis")
all_periods = sorted(df_unik["Periode_Bulan"].dropna().unique().tolist())
selected_periods = st.sidebar.multiselect("Periode Bulan Aktual", options=all_periods, default=all_periods)

all_tiers = sorted(df_unik["Tier_Dampak"].dropna().unique().tolist())
selected_tiers = st.sidebar.multiselect("Kategori Dampak Finansial", options=all_tiers, default=all_tiers)

f_unik = df_unik[(df_unik["Periode_Bulan"].isin(selected_periods)) & (df_unik["Tier_Dampak"].isin(selected_tiers))]
f_tiket = df_tiket[(df_tiket["Periode_Bulan"].isin(selected_periods)) & (df_tiket["Tier_Dampak"].isin(selected_tiers))]

# ==========================================
# RINGKASAN POSISI HISTORIS (PROFIT VS LOSS TERPISAH)
# ==========================================
total_nominal = f_unik["Harga_Jual"].sum()
kerugian_t1 = f_unik[f_unik["Tier_Dampak"] == "Tier 1 - Kerugian Langsung"]["Harga_Jual"].sum()
risiko_t2 = f_unik[f_unik["Tier_Dampak"] == "Tier 2 - Risiko & Eskalasi"]["Harga_Jual"].sum()
aman_t3 = f_unik[f_unik["Tier_Dampak"] == "Tier 3 - Teknis Ringan (Terselamatkan)"]["Harga_Jual"].sum()
rasio_rugi = (kerugian_t1 / total_nominal * 100) if total_nominal > 0 else 0
rasio_aman = (aman_t3 / total_nominal * 100) if total_nominal > 0 else 0

st.markdown('<div class="sec-label">Ringkasan Historis Keseluruhan (Data Terfilter)</div>', unsafe_allow_html=True)
col_k1, col_k2, col_k3, col_k4 = st.columns(4)
with col_k1:
    render_kpi_card(
        "Omzet Terselamatkan (Profit Base)",
        format_rp_short(aman_t3),
        f"{rasio_aman:.1f}% dari total nilai ({len(f_unik[f_unik['Tier_Dampak']=='Tier 3 - Teknis Ringan (Terselamatkan)']):,} transaksi)",
        "profit"
    )
with col_k2:
    render_kpi_card(
        "Kerugian Langsung (Direct Loss)",
        format_rp_short(kerugian_t1),
        f"{rasio_rugi:.1f}% dari total nilai ({len(f_unik[f_unik['Tier_Dampak']=='Tier 1 - Kerugian Langsung']):,} transaksi)",
        "loss"
    )
with col_k3:
    render_kpi_card(
        "Nilai Dalam Eskalasi (Tier 2)",
        format_rp_short(risiko_t2),
        f"{len(f_unik[f_unik['Tier_Dampak']=='Tier 2 - Risiko & Eskalasi']):,} transaksi berisiko tinggi",
        "neutral"
    )
with col_k4:
    render_kpi_card(
        "Total Nilai Transaksi Unik",
        format_rp_short(total_nominal),
        f"{len(f_unik):,} transaksi unik | {len(f_tiket):,} tiket",
        "neutral"
    )

st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

# ==========================================
# TABS ANALISIS UTAMA
# ==========================================
tab1, tab2, tab3, tab4 = st.tabs([
    "Proyeksi Keuntungan & Kerugian 2026",
    "Analisis Akar Kerugian (Pareto)",
    "Kinerja & Beban Kerja Admin",
    "Audit Data Bersih & Tanggal"
])

# --- TAB 1: PEMISAHAN TEGAS KEUNTUNGAN VS KERUGIAN & PROYEKSI 2026 ---
with tab1:
    ctrl1, ctrl2 = st.columns(2)
    with ctrl1:
        margin_sim = st.slider(
            "Parameter Margin Keuntungan Bersih dari Omzet Terselamatkan (%)",
            min_value=5, max_value=50, value=20, step=5
        ) / 100.0
    with ctrl2:
        efisiensi_sim = st.slider(
            "Parameter Perbaikan Operasional Bulanan (%)",
            min_value=0, max_value=10, value=3, step=1
        ) / 100.0

    df_proj = build_forecast_2026(df_unik, margin_asumsi=margin_sim, efisiensi_bulanan=efisiensi_sim)

    seg1 = df_proj[df_proj["Fase_Periode"] == "Aktual Q1 (Jan–Mar)"]
    seg2 = df_proj[df_proj["Fase_Periode"] == "Prediksi Q2 (Apr–Jun)"]
    seg3 = df_proj[df_proj["Fase_Periode"] == "Proyeksi Lanjutan (Jul–Nov)"]

    # BARIS 1: KARTU KHUSUS KEUNTUNGAN (PROFIT)
    st.markdown('<div class="sec-label">Arus Keuntungan (Estimasi Profit dari Transaksi Terselamatkan)</div>', unsafe_allow_html=True)
    p1, p2, p3, p4 = st.columns(4)
    with p1:
        render_kpi_card("Keuntungan Aktual Q1 (Jan–Mar)", format_rp_short(seg1["Keuntungan_Rp"].sum()), "3 Bulan Awal (Aktual)", "profit")
    with p2:
        render_kpi_card("Prediksi Keuntungan Q2 (Apr–Jun)", format_rp_short(seg2["Keuntungan_Rp"].sum()), "3 Bulan Berikutnya (Proyeksi)", "profit")
    with p3:
        render_kpi_card("Proyeksi Lanjutan (Jul–Nov)", format_rp_short(seg3["Keuntungan_Rp"].sum()), "5 Bulan s.d. Saat Ini (Proyeksi)", "profit")
    with p4:
        render_kpi_card("Total Keuntungan 2026 (Jan–Nov)", format_rp_short(df_proj["Keuntungan_Rp"].sum()), f"Asumsi margin {int(margin_sim*100)}%", "profit")

    # BARIS 2: KARTU KHUSUS KERUGIAN (LOSS)
    st.markdown('<div class="sec-label">Beban Kerugian (Kerugian Langsung Tier 1)</div>', unsafe_allow_html=True)
    l1, l2, l3, l4 = st.columns(4)
    with l1:
        render_kpi_card("Kerugian Aktual Q1 (Jan–Mar)", format_rp_short(seg1["Kerugian_Rp"].sum()), "3 Bulan Awal (Aktual)", "loss")
    with l2:
        render_kpi_card("Prediksi Kerugian Q2 (Apr–Jun)", format_rp_short(seg2["Kerugian_Rp"].sum()), "3 Bulan Berikutnya (Proyeksi)", "loss")
    with l3:
        render_kpi_card("Proyeksi Lanjutan (Jul–Nov)", format_rp_short(seg3["Kerugian_Rp"].sum()), "5 Bulan s.d. Saat Ini (Proyeksi)", "loss")
    with l4:
        render_kpi_card("Total Kerugian 2026 (Jan–Nov)", format_rp_short(df_proj["Kerugian_Rp"].sum()), "Akumulasi beban kerugian", "loss")

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)

    # DUA GRAFIK TERPISAH AGAR SKALA BERSIH & LEGENDA TIDAK BERTABRAKAN
    g_left, g_right = st.columns([1.45, 1])

    with g_left:
        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            x=df_proj["Label_Bulan"],
            y=df_proj["Keuntungan_Rp"],
            name=f"Keuntungan ({int(margin_sim*100)}%)",
            marker_color="#059669"
        ))
        fig_bar.add_trace(go.Bar(
            x=df_proj["Label_Bulan"],
            y=df_proj["Kerugian_Rp"],
            name="Kerugian (Tier 1)",
            marker_color="#dc2626"
        ))

        # Garis pemisah vertikal antar fase
        fig_bar.add_shape(
            type="line", x0=2.5, x1=2.5, y0=0, y1=1.04, yref="paper",
            line=dict(color="#cbd5e1", width=1.5, dash="dash")
        )
        fig_bar.add_shape(
            type="line", x0=5.5, x1=5.5, y0=0, y1=1.04, yref="paper",
            line=dict(color="#cbd5e1", width=1.5, dash="dot")
        )

        # Label fase tepat di atas batang grafik (y=1.02)
        fig_bar.add_annotation(
            x=1, y=1.02, yref="paper", text="Aktual Q1",
            showarrow=False, font=dict(size=11, color="#475569", family="Plus Jakarta Sans")
        )
        fig_bar.add_annotation(
            x=4, y=1.02, yref="paper", text="Prediksi Q2",
            showarrow=False, font=dict(size=11, color="#475569", family="Plus Jakarta Sans")
        )
        fig_bar.add_annotation(
            x=8, y=1.02, yref="paper", text="Proyeksi s.d. Nov 2026",
            showarrow=False, font=dict(size=11, color="#475569", family="Plus Jakarta Sans")
        )

        fig_bar.update_xaxes(type="category", categoryorder="array", categoryarray=df_proj["Label_Bulan"].tolist())
        fig_bar.update_layout(
            title=dict(
                text="Perbandingan Bulanan: Keuntungan vs. Kerugian",
                font=dict(size=14, color="#0f172a"),
                x=0.02, y=0.96, xanchor="left", yanchor="top"
            ),
            barmode="group",
            bargap=0.22,
            height=430,
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            margin=dict(t=105, l=25, r=20, b=40),
            yaxis=dict(title="Nominal (Rp)", gridcolor="#f1f5f9", zerolinecolor="#cbd5e1"),
            legend=dict(
                orientation="h",
                yanchor="bottom", y=1.09,
                xanchor="left", x=0
            )
        )
        st.plotly_chart(fig_bar, use_container_width=True)

    with g_right:
        fig_net = go.Figure()
        fig_net.add_trace(go.Scatter(
            x=df_proj["Label_Bulan"],
            y=df_proj["Net_Profit_Loss_Rp"],
            name="Selisih Bersih (Net)",
            mode="lines+markers",
            fill="tozeroy",
            fillcolor="rgba(220, 38, 38, 0.08)",
            line=dict(color="#1e293b", width=2.5),
            marker=dict(size=7, color="#dc2626")
        ))
        fig_net.add_hline(y=0, line_color="#94a3b8", line_width=1)
        fig_net.add_shape(
            type="line", x0=2.5, x1=2.5, y0=0, y1=1.04, yref="paper",
            line=dict(color="#cbd5e1", width=1.5, dash="dash")
        )
        fig_net.add_annotation(
            x=1, y=1.02, yref="paper", text="Aktual Q1",
            showarrow=False, font=dict(size=11, color="#475569")
        )
        fig_net.add_annotation(
            x=6.5, y=1.02, yref="paper", text="Proyeksi Apr–Nov 2026",
            showarrow=False, font=dict(size=11, color="#475569")
        )

        fig_net.update_xaxes(type="category", categoryorder="array", categoryarray=df_proj["Label_Bulan"].tolist())
        fig_net.update_layout(
            title=dict(
                text="Tren Selisih Bersih (Keuntungan - Kerugian)",
                font=dict(size=14, color="#0f172a"),
                x=0.03, y=0.96, xanchor="left", yanchor="top"
            ),
            height=430,
            paper_bgcolor="#ffffff",
            plot_bgcolor="#ffffff",
            margin=dict(t=105, l=25, r=20, b=40),
            yaxis=dict(title="Selisih Bersih (Rp)", gridcolor="#f1f5f9"),
            showlegend=False
        )
        st.plotly_chart(fig_net, use_container_width=True)

    # Ringkasan Strategis Manajemen
    df_t1_all = f_unik[f_unik["Tier_Dampak"] == "Tier 1 - Kerugian Langsung"]
    if not df_t1_all.empty:
        top_loss_grp = df_t1_all.groupby("Masalah_Utama")["Harga_Jual"].sum().sort_values(ascending=False)
        top1_name = top_loss_grp.index[0]
        top1_val = top_loss_grp.iloc[0]
        top1_pct = (top1_val / kerugian_t1 * 100) if kerugian_t1 > 0 else 0

        b1, b2, b3 = st.columns(3)
        with b1:
            st.markdown(f"""
            <div class="brief-card">
                <span class="brief-tag tag-green">Key Highlight</span>
                <p class="brief-text">Sebanyak <b>{len(f_unik[f_unik['Tier_Dampak']=='Tier 3 - Teknis Ringan (Terselamatkan)']):,} transaksi</b> bernilai <b>{format_rp_short(aman_t3)}</b> berhasil dipertahankan melalui penyelesaian teknis rutin.</p>
            </div>
            """, unsafe_allow_html=True)
        with b2:
            st.markdown(f"""
            <div class="brief-card">
                <span class="brief-tag tag-red">Main Challenge</span>
                <p class="brief-text">Beban kerugian utama berasal dari <b>{top1_name}</b> sebesar <b>{format_rp_short(top1_val)}</b> (<b>{top1_pct:.1f}%</b> dari total kerugian langsung), diikuti Hackback dan Claim Garansi.</p>
            </div>
            """, unsafe_allow_html=True)
        with b3:
            st.markdown("""
            <div class="brief-card">
                <span class="brief-tag tag-slate">Action Plan</span>
                <p class="brief-text">Terapkan verifikasi kepemilikan akun berlapis, masa tahan saldo (escrow) untuk seller baru, serta audit waktu respons admin pada tiket berisiko.</p>
            </div>
            """, unsafe_allow_html=True)

    st.markdown("<div style='height: 0.75rem;'></div>", unsafe_allow_html=True)
    df_table = df_proj[["Label_Bulan", "Fase_Periode", "Omzet_Terselamatkan", "Keuntungan_Rp", "Kerugian_Rp", "Net_Profit_Loss_Rp"]].copy()
    df_table.columns = ["Bulan", "Kategori Periode", "Omzet Terselamatkan", "Keuntungan (Profit)", "Kerugian (Loss)", "Selisih Bersih (Net)"]
    for col in ["Omzet Terselamatkan", "Keuntungan (Profit)", "Kerugian (Loss)", "Selisih Bersih (Net)"]:
        df_table[col] = df_table[col].apply(lambda x: f"Rp {x:,.0f}")
    st.dataframe(df_table, use_container_width=True, hide_index=True)

# --- TAB 2: PARETO KERUGIAN ---
with tab2:
    col_l, col_r = st.columns([1.3, 1])

    with col_l:
        df_t1 = (
            f_unik[f_unik["Tier_Dampak"] == "Tier 1 - Kerugian Langsung"]
            .groupby("Masalah_Utama", as_index=False)
            .agg(Jumlah_Transaksi=("Nomor Transaksi", "count"), Total_Kerugian=("Harga_Jual", "sum"))
            .sort_values("Total_Kerugian", ascending=True)
        )
        if not df_t1.empty:
            fig_pareto = px.bar(
                df_t1,
                x="Total_Kerugian",
                y="Masalah_Utama",
                orientation="h",
                text_auto=".3s",
                color_discrete_sequence=["#dc2626"],
                labels={"Total_Kerugian": "Total Kerugian (Rp)", "Masalah_Utama": ""}
            )
            fig_pareto.update_layout(
                title=dict(text="Peringkat Sumber Kerugian Terbesar (Tier 1)", font=dict(size=14, color="#0f172a")),
                height=390,
                paper_bgcolor="#ffffff",
                plot_bgcolor="#ffffff",
                xaxis=dict(gridcolor="#f1f5f9")
            )
            st.plotly_chart(fig_pareto, use_container_width=True)

    with col_r:
        df_pie = f_unik.groupby("Tier_Dampak", as_index=False)["Harga_Jual"].sum()
        fig_pie = px.pie(
            df_pie,
            values="Harga_Jual",
            names="Tier_Dampak",
            hole=0.52,
            color="Tier_Dampak",
            color_discrete_map={
                "Tier 1 - Kerugian Langsung": "#dc2626",
                "Tier 2 - Risiko & Eskalasi": "#d97706",
                "Tier 3 - Teknis Ringan (Terselamatkan)": "#059669"
            }
        )
        fig_pie.update_layout(
            title=dict(text="Proporsi Nilai per Kategori Dampak", font=dict(size=14, color="#0f172a")),
            height=390,
            paper_bgcolor="#ffffff",
            legend=dict(orientation="h", y=-0.2)
        )
        st.plotly_chart(fig_pie, use_container_width=True)

    df_rekap = (
        f_unik.groupby(["Tier_Dampak", "Masalah_Utama"], as_index=False)
        .agg(
            Jumlah_Transaksi=("Nomor Transaksi", "count"),
            Total_Nominal=("Harga_Jual", "sum"),
            Rata_Rata_Transaksi=("Harga_Jual", "mean")
        )
        .sort_values(["Tier_Dampak", "Total_Nominal"], ascending=[True, False])
    )
    df_rekap["Total_Nominal"] = df_rekap["Total_Nominal"].apply(lambda x: f"Rp {x:,.0f}")
    df_rekap["Rata_Rata_Transaksi"] = df_rekap["Rata_Rata_Transaksi"].apply(lambda x: f"Rp {x:,.0f}")
    st.dataframe(df_rekap, use_container_width=True, hide_index=True)

# --- TAB 3: PERFORMA ADMIN ---
with tab3:
    df_admin = (
        f_tiket.groupby(["Admin Service Proses", "Tier_Dampak"], as_index=False)
        .agg(Jumlah_Tiket=("Nomor Transaksi", "count"))
    )
    top_admins = (
        f_tiket.groupby("Admin Service Proses")["Nomor Transaksi"]
        .count()
        .sort_values(ascending=False)
        .head(15)
        .index
    )
    fig_admin = px.bar(
        df_admin[df_admin["Admin Service Proses"].isin(top_admins)],
        x="Admin Service Proses",
        y="Jumlah_Tiket",
        color="Tier_Dampak",
        barmode="stack",
        color_discrete_map={
            "Tier 1 - Kerugian Langsung": "#dc2626",
            "Tier 2 - Risiko & Eskalasi": "#d97706",
            "Tier 3 - Teknis Ringan (Terselamatkan)": "#059669"
        }
    )
    fig_admin.update_layout(
        title=dict(text="Top 15 Admin Berdasarkan Volume Tiket Layanan", font=dict(size=14, color="#0f172a")),
        height=430,
        paper_bgcolor="#ffffff",
        plot_bgcolor="#ffffff",
        yaxis=dict(gridcolor="#f1f5f9"),
        legend=dict(orientation="h", y=1.12, x=0)
    )
    st.plotly_chart(fig_admin, use_container_width=True)

# --- TAB 4: AUDIT DATA BERSIH & TANGGAL ---
with tab4:
    st.caption("Menampilkan sampel 200 transaksi unik yang telah melalui proses deduplikasi dan penyelarasan tanggal.")
    st.dataframe(f_unik.head(200), use_container_width=True, hide_index=True)
