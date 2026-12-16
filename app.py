import io
import json
import re
import time
from datetime import datetime
from pathlib import Path

import pandas as pd
import plotly.express as px
import requests
import streamlit as st

try:
    import gspread
    from google.oauth2.service_account import Credentials
except ImportError:
    gspread = None
    Credentials = None

try:
    import psutil
except ImportError:
    psutil = None

st.set_page_config(
    page_title="Reguler Project iForte · Smart Service",
    page_icon="🔎",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
    --bg-canvas: #f7f8fa;
    --bg-surface: #ffffff;
    --bg-subtle: #f1f3f6;
    --ink-primary: #181b20;
    --ink-secondary: #4b5262;
    --ink-muted: #6b7280;
    --brand-navy: #1b1f27;
    --brand-blue: #d9232e;
    --brand-cyan: #ef4444;
    --border-soft: #e5e7eb;
    --border-accent: #d1d5db;
    --danger-bg: #fef2f2;
    --danger-border: #fecaca;
    --danger-ink: #991b1b;
    --success-bg: #f0fdf4;
    --success-border: #bbf7d0;
    --success-ink: #166534;
    --info-bg: #fff5f5;
    --info-border: #fed7d7;
    --info-ink: #b91c1c;
    --warn-bg: #fffbeb;
    --warn-border: #fde68a;
    --warn-ink: #92400e;
    --shadow-card: 0 4px 18px rgba(24, 27, 32, 0.05);
    --shadow-hero: 0 12px 30px rgba(24, 27, 32, 0.16);
}

html, body, [class*="css"] {
    font-family: 'Plus Jakarta Sans', -apple-system, BlinkMacSystemFont, sans-serif;
    color: var(--ink-primary);
}

.stApp {
    background:
        radial-gradient(circle at 12% 0%, rgba(217, 35, 46, 0.07) 0%, transparent 38%),
        radial-gradient(circle at 92% 8%, rgba(27, 31, 39, 0.05) 0%, transparent 34%),
        var(--bg-canvas);
}

.block-container {
    padding-top: 1.5rem;
    padding-bottom: 3rem;
    max-width: 1420px;
}

/* Sidebar styling */
[data-testid="stSidebar"] {
    background: linear-gradient(180deg, #161920 0%, #1f242e 58%, #291c22 100%);
    border-right: 1px solid rgba(255, 255, 255, 0.08);
}

[data-testid="stSidebar"] * {
    color: #e2e8f0;
}

[data-testid="stSidebar"] .stCaption {
    color: #94a3b8 !important;
}

[data-testid="stSidebar"] hr {
    border-color: rgba(255, 255, 255, 0.12);
}

[data-testid="stSidebar"] [data-baseweb="input"] > div,
[data-testid="stSidebar"] [data-baseweb="select"] > div,
[data-testid="stSidebar"] textarea {
    background-color: rgba(255, 255, 255, 0.08) !important;
    border-color: rgba(255, 255, 255, 0.16) !important;
    color: #ffffff !important;
    border-radius: 10px !important;
}

[data-testid="stSidebar"] input,
[data-testid="stSidebar"] textarea {
    color: #ffffff !important;
}

.sidebar-brand {
    background: rgba(255, 255, 255, 0.06);
    border: 1px solid rgba(255, 255, 255, 0.12);
    border-radius: 14px;
    padding: 14px 16px;
    margin-bottom: 14px;
}

.sidebar-brand-title {
    font-size: 1.08rem;
    font-weight: 800;
    letter-spacing: -0.01em;
    color: #ffffff !important;
    margin: 0;
}

.sidebar-brand-sub {
    font-size: 0.78rem;
    color: #fca5a5 !important;
    margin-top: 3px;
    line-height: 1.35;
}

/* Hero Banner */
.hero {
    position: relative;
    overflow: hidden;
    padding: 24px 28px;
    border-radius: 18px;
    color: #ffffff;
    background: linear-gradient(125deg, #171a21 0%, #262932 55%, #b91c1c 100%);
    box-shadow: var(--shadow-hero);
    margin-bottom: 20px;
    border: 1px solid rgba(255, 255, 255, 0.14);
}

.hero-badge {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    background: rgba(255, 255, 255, 0.14);
    border: 1px solid rgba(255, 255, 255, 0.22);
    padding: 4px 11px;
    border-radius: 999px;
    font-size: 0.73rem;
    font-weight: 600;
    letter-spacing: 0.03em;
    text-transform: uppercase;
    margin-bottom: 10px;
}

.hero h1 {
    margin: 0;
    font-size: 1.75rem;
    font-weight: 800;
    letter-spacing: -0.02em;
    color: #ffffff;
}

.hero p {
    margin: 8px 0 0;
    font-size: 0.92rem;
    color: rgba(241, 245, 249, 0.92);
    line-height: 1.45;
}

/* Section Headers */
.section-header {
    display: flex;
    align-items: center;
    justify-content: space-between;
    margin: 18px 0 10px;
}

.section-title {
    font-size: 1.08rem;
    font-weight: 700;
    color: var(--ink-primary);
    letter-spacing: -0.01em;
    margin: 0;
}

.section-pill {
    font-size: 0.74rem;
    font-weight: 600;
    color: var(--brand-blue);
    background: var(--info-bg);
    border: 1px solid var(--info-border);
    padding: 3px 10px;
    border-radius: 999px;
}

/* Filter & Panel Cards */
.panel-card {
    background: var(--bg-surface);
    border: 1px solid var(--border-soft);
    border-radius: 16px;
    padding: 18px 20px;
    box-shadow: var(--shadow-card);
    margin-bottom: 16px;
}

/* Metric Cards */
[data-testid="stMetric"] {
    background: var(--bg-surface);
    padding: 16px 18px;
    border-radius: 14px;
    border: 1px solid var(--border-soft);
    box-shadow: var(--shadow-card);
    transition: transform 0.15s ease, border-color 0.15s ease;
}

[data-testid="stMetric"]:hover {
    transform: translateY(-1px);
    border-color: var(--border-accent);
}

[data-testid="stMetricLabel"] {
    font-size: 0.78rem !important;
    font-weight: 600 !important;
    color: var(--ink-muted) !important;
    text-transform: uppercase;
    letter-spacing: 0.03em;
}

[data-testid="stMetricValue"] {
    font-size: 1.55rem !important;
    font-weight: 800 !important;
    color: var(--ink-primary) !important;
    letter-spacing: -0.02em;
}

/* Buttons & Download Buttons */
.stButton > button,
.stDownloadButton > button {
    border-radius: 10px !important;
    font-weight: 600 !important;
    font-size: 0.86rem !important;
    padding: 0.5rem 0.9rem !important;
    border: 1px solid var(--border-accent) !important;
    background: var(--bg-surface) !important;
    color: var(--ink-primary) !important;
    box-shadow: 0 2px 6px rgba(15, 39, 71, 0.05);
    transition: all 0.15s ease;
}

.stButton > button:hover,
.stDownloadButton > button:hover {
    border-color: var(--brand-blue) !important;
    color: var(--brand-blue) !important;
    background: #f8fbff !important;
}

.stButton > button[kind="primary"] {
    background: linear-gradient(135deg, #b91c1c 0%, #d9232e 100%) !important;
    color: #ffffff !important;
    border: none !important;
}

/* Dataframe & Editor Container */
[data-testid="stDataFrame"],
[data-testid="stDataEditor"] {
    border: 1px solid var(--border-soft);
    border-radius: 14px;
    overflow: hidden;
    background: var(--bg-surface);
    box-shadow: var(--shadow-card);
}

/* Alert Banners */
.status-banner {
    padding: 13px 16px;
    border-radius: 12px;
    font-size: 0.88rem;
    font-weight: 500;
    margin: 10px 0 14px;
    border: 1px solid;
}

.status-danger {
    background: var(--danger-bg);
    border-color: var(--danger-border);
    color: var(--danger-ink);
}

.status-success {
    background: var(--success-bg);
    border-color: var(--success-border);
    color: var(--success-ink);
}

.status-info {
    background: var(--info-bg);
    border-color: var(--info-border);
    color: var(--info-ink);
}

.status-warn {
    background: var(--warn-bg);
    border-color: var(--warn-border);
    color: var(--warn-ink);
}
</style>
""", unsafe_allow_html=True)

DEFAULT_FILE = Path(__file__).with_name("data_project.xlsx")
SLA_COLS = ["SLA 7 Days", "SLA 9 Days", "SLA 16 Days (BA)", "SLA 30 Days (BA)"]
AGING_COLS = ["Aging WO KPI (berjalan)", "Aging SLA (Tidak melihat hold)", "Aging ATP"]

PLOTLY_TEMPLATE = "plotly_white"
CHART_COLORS = ["#d9232e", "#1f242e", "#ef4444", "#4b5563", "#9ca3af"]


def style_fig(fig, height=360):
    fig.update_layout(
        template=PLOTLY_TEMPLATE,
        height=height,
        margin=dict(l=16, r=16, t=46, b=16),
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Plus Jakarta Sans, sans-serif", color="#0f2038", size=12),
        title_font=dict(size=14, color="#0f2038", weight=700),
    )
    return fig


def section_heading(title: str, pill: str = ""):
    pill_html = f'<span class="section-pill">{pill}</span>' if pill else ""
    st.markdown(
        f'<div class="section-header"><h3 class="section-title">{title}</h3>{pill_html}</div>',
        unsafe_allow_html=True,
    )


@st.cache_data(ttl=300, show_spinner="Mengambil dataset spreadsheet online...")
def load_online_spreadsheet(url, file_type, sheet_name):
    """Load a public Google Sheets/CSV/XLSX URL. Cache for 5 minutes."""
    clean_url = url.strip()

    if "/spreadsheets/d/e/" in clean_url:
        if "/pubhtml" in clean_url:
            clean_url = clean_url.replace("/pubhtml", "/pub")
        if "output=" not in clean_url:
            sep = "&" if "?" in clean_url else "?"
            clean_url += f"{sep}output={'csv' if file_type == 'CSV' else 'xlsx'}"
        elif file_type == "CSV":
            clean_url = re.sub(r"output=[^&]+", "output=csv", clean_url)
        else:
            clean_url = re.sub(r"output=[^&]+", "output=xlsx", clean_url)
    else:
        match = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", clean_url)
        if match:
            sheet_id = match.group(1)
            gid_match = re.search(r"(?:[?&#])gid=([0-9]+)", clean_url)
            gid = gid_match.group(1) if gid_match else "0"
            if file_type == "CSV":
                clean_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
            else:
                clean_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"

    if "1drv.ms" in clean_url or "sharepoint.com" in clean_url:
        clean_url += ("&" if "?" in clean_url else "?") + "download=1"

    response = requests.get(clean_url, timeout=60, headers={"User-Agent": "Mozilla/5.0"})
    response.raise_for_status()
    content = response.content
    if not content:
        raise ValueError("Spreadsheet online tidak mengembalikan data.")

    if file_type == "CSV":
        try:
            frame = pd.read_csv(io.BytesIO(content))
        except UnicodeDecodeError:
            frame = pd.read_csv(io.BytesIO(content), encoding="latin-1")
    else:
        frame = pd.read_excel(io.BytesIO(content), sheet_name=sheet_name if sheet_name else 0)

    if isinstance(frame, dict):
        frame = next(iter(frame.values()))
    frame.columns = [str(c) for c in frame.columns]
    searchable = frame.fillna("").astype(str).apply(lambda col: col.str.casefold())
    return frame, searchable


@st.cache_data(show_spinner="Membaca dataset Excel...")
def load_excel(source_bytes):
    frame = pd.read_excel(io.BytesIO(source_bytes))
    frame.columns = [str(c) for c in frame.columns]
    searchable = frame.fillna("").astype(str).apply(lambda col: col.str.casefold())
    return frame, searchable


def make_download(frame):
    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        frame.to_excel(writer, index=False, sheet_name="Data")
    return output.getvalue()


def norm(series):
    return series.fillna("").astype(str).str.strip().str.casefold()


def sla_overdue(frame, col):
    return norm(frame[col]).isin(["overdue", "over due", "late", "breach"])


def get_resource_snapshot():
    if psutil is None:
        return None
    try:
        return {
            "ram": psutil.virtual_memory().percent,
            "cpu": psutil.cpu_percent(interval=None),
            "ram_used": psutil.virtual_memory().used / (1024**3),
            "ram_total": psutil.virtual_memory().total / (1024**3),
        }
    except Exception:
        return None


def resolve_col(frame, candidates):
    col_map = {c.strip().casefold(): c for c in frame.columns}
    for cand in candidates:
        found = col_map.get(cand.strip().casefold())
        if found:
            return found
    return None


def assign_edited_column(frame, idx, col_name, values):
    val_list = values.tolist() if hasattr(values, "tolist") else list(values)
    if col_name not in frame.columns:
        current_list = [None] * len(frame)
    else:
        current_list = [None if pd.isna(x) else x for x in frame[col_name].tolist()]

    positions = frame.index.get_indexer(idx)
    for pos, new_val in zip(positions, val_list):
        if pos != -1:
            current_list[pos] = None if (isinstance(new_val, float) and pd.isna(new_val)) else new_val

    frame[col_name] = pd.Series(current_list, index=frame.index, dtype="object")


def extract_spreadsheet_id(url: str):
    if not url:
        return None
    m = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", url.strip())
    if not m:
        return None
    sid = m.group(1)
    if sid == "e":
        return None
    return sid


def get_gspread_client(service_account_json_str: str):
    if gspread is None or Credentials is None:
        raise RuntimeError("Library gspread dan google-auth belum terinstal. Jalankan: pip install gspread google-auth")
    info = json.loads(service_account_json_str)
    scopes = [
        "https://www.googleapis.com/auth/spreadsheets",
        "https://www.googleapis.com/auth/drive",
    ]
    creds = Credentials.from_service_account_info(info, scopes=scopes)
    return gspread.authorize(creds)


def push_edits_to_google_sheets(
    service_account_json_str: str,
    spreadsheet_id_or_url: str,
    worksheet_name: str,
    edited_frame: pd.DataFrame,
    editable_cols: list,
):
    sid = extract_spreadsheet_id(spreadsheet_id_or_url) or spreadsheet_id_or_url.strip()
    if not sid:
        raise ValueError("Spreadsheet ID atau URL Google Sheets tidak valid (pastikan bukan link /d/e/ Publish to web).")

    client = get_gspread_client(service_account_json_str)
    sh = client.open_by_key(sid)
    ws = sh.worksheet(worksheet_name.strip()) if worksheet_name.strip() else sh.get_worksheet(0)

    headers = ws.row_values(1)
    if not headers:
        raise ValueError("Worksheet kosong atau tidak memiliki baris header.")

    header_map = {str(h).strip().casefold(): idx + 1 for idx, h in enumerate(headers)}
    target_col_indices = {}
    for col in editable_cols:
        col_idx = header_map.get(str(col).strip().casefold())
        if not col_idx:
            for h_name, h_idx in header_map.items():
                if str(col).strip().casefold() in h_name:
                    col_idx = h_idx
                    break
        if col_idx:
            target_col_indices[col] = col_idx

    if not target_col_indices:
        raise ValueError(f"Kolom {editable_cols} tidak ditemukan di baris header worksheet '{ws.title}'.")

    updated_cells = 0
    for df_idx, row in edited_frame.iterrows():
        sheet_row = int(df_idx) + 2
        if sheet_row < 2:
            continue
        for col, col_idx in target_col_indices.items():
            val = row[col]
            if pd.isna(val):
                cell_val = ""
            elif hasattr(val, "strftime"):
                cell_val = val.strftime("%Y-%m-%d")
            else:
                cell_val = str(val)
            ws.update_cell(sheet_row, col_idx, cell_val)
            updated_cells += 1

    return ws.title, updated_cells


# Sidebar
st.sidebar.markdown("""
<div class="sidebar-brand">
    <div class="sidebar-brand-title">🔎 Smart Service</div>
    <div class="sidebar-brand-sub">PT iForte Solusi Infotek · SLA & Search</div>
</div>
""", unsafe_allow_html=True)

pages = [
    "Dashboard Utama",
    "Monitoring SLA & Aging",
    "Search Engine",
    "Monitoring Resource",
    "Evaluasi Search Engine",
    "Data Explorer",
]
page = st.sidebar.radio("Navigasi Modul", pages)

st.sidebar.divider()
st.sidebar.markdown("**Sumber Dataset**")
source_mode = st.sidebar.radio(
    "Pilih sumber",
    ["Spreadsheet Online", "File Excel lokal", "Dataset bawaan"],
    label_visibility="collapsed",
)

uploaded = None
try:
    if source_mode == "Spreadsheet Online":
        online_url = st.sidebar.text_input(
            "URL spreadsheet online",
            value="https://docs.google.com/spreadsheets/d/e/2PACX-1vQV0VYJimtWJVS1-Bx4CtYiDjSjy9Mz3n4DghPnrOcvwBtatDi3Xn9JGNBZAjf7FSUDFmmxnxlI2-F6/pub?gid=635799447&single=true&output=csv",
            help="Google Sheets harus dibagikan sebagai Viewer atau dipublikasikan ke web.",
        )
        online_type = st.sidebar.selectbox("Format spreadsheet", ["CSV", "Excel (XLSX)"])
        sheet_name = ""
        if online_type == "Excel (XLSX)":
            sheet_name = st.sidebar.text_input("Nama sheet (opsional)", placeholder="Kosongkan untuk sheet pertama")
        if st.sidebar.button("🔄 Ambil / Refresh Data Online", use_container_width=True):
            load_online_spreadsheet.clear()
            st.session_state.pop("edited_df", None)
            st.session_state.pop("edited_source_sig", None)
        if not online_url.strip():
            st.markdown('<div class="status-banner status-info">Masukkan URL spreadsheet online pada sidebar, lalu klik <strong>Ambil / Refresh Data Online</strong>.</div>', unsafe_allow_html=True)
            if DEFAULT_FILE.exists():
                st.caption("Dataset bawaan tersedia sebagai pratinjau sementara.")
                raw = DEFAULT_FILE.read_bytes()
                source_name = DEFAULT_FILE.name + " (fallback lokal)"
                df, search_frame = load_excel(raw)
            else:
                st.stop()
        else:
            df, search_frame = load_online_spreadsheet(online_url, "CSV" if online_type == "CSV" else "XLSX", sheet_name)
            source_name = "Spreadsheet Online"
    elif source_mode == "File Excel lokal":
        uploaded = st.sidebar.file_uploader("Unggah dataset Excel", type=["xlsx", "xls"])
        if uploaded is None:
            st.markdown('<div class="status-banner status-info">Unggah file Excel melalui sidebar untuk memulai analisis.</div>', unsafe_allow_html=True)
            st.stop()
        raw = uploaded.getvalue()
        source_name = uploaded.name
        df, search_frame = load_excel(raw)
    else:
        if not DEFAULT_FILE.exists():
            st.error("data_project.xlsx tidak ditemukan di folder aplikasi.")
            st.stop()
        raw, source_name = DEFAULT_FILE.read_bytes(), DEFAULT_FILE.name
        df, search_frame = load_excel(raw)
except Exception as exc:
    st.error(f"Gagal mengambil atau membaca spreadsheet: {exc}")
    st.markdown("""
    <div class="status-banner status-warn">
        <strong>Periksa hal berikut:</strong><br>
        • Link spreadsheet benar dan dapat diakses oleh aplikasi.<br>
        • Google Sheets sudah dibagikan sebagai <strong>Viewer – Anyone with the link</strong>, atau dipublikasikan ke web.<br>
        • Pilihan format CSV/XLSX sesuai dengan URL.
    </div>
    """, unsafe_allow_html=True)
    st.stop()

for key, default in [("search_history", []), ("resource_history", []), ("sla_alert_seen", None)]:
    if key not in st.session_state:
        st.session_state[key] = default

source_sig = f"{source_mode}:{source_name}:{df.shape}"
if st.session_state.get("edited_source_sig") != source_sig or "edited_df" not in st.session_state:
    working_df = df.copy()
    if resolve_col(working_df, ["Reason Progress", "Reason progress"]) is None:
        working_df["Reason Progress"] = ""
    if resolve_col(working_df, ["Target RFS", "target rfs"]) is None:
        working_df["Target RFS"] = pd.NaT
    if resolve_col(working_df, ["Klasifikasi", "klasifikasi"]) is None:
        working_df["Klasifikasi"] = ""
    st.session_state.edited_df = working_df
    st.session_state.edited_source_sig = source_sig

df = st.session_state.edited_df
search_frame = df.fillna("").astype(str).apply(lambda col: col.str.casefold())

with st.sidebar.expander("☁️ Konfigurasi Tulis Google Sheets", expanded=False):
    st.caption("Opsional: gunakan Service Account berakses **Editor**.")
    st.text_input(
        "URL / ID Spreadsheet Target",
        value="",
        placeholder="https://docs.google.com/spreadsheets/d/ID/edit",
        key="gs_target_input",
    )
    st.text_input(
        "Nama Worksheet / Tab",
        value="",
        placeholder="Kosongkan = tab pertama",
        key="gs_worksheet_name",
    )
    st.file_uploader(
        "File JSON Service Account",
        type=["json"],
        key="gs_sa_file",
    )
    st.text_area(
        "Atau tempel isi JSON Service Account",
        value="",
        height=80,
        placeholder='{"type": "service_account", ...}',
        key="gs_sa_text",
    )

total_rows, total_cols = df.shape

st.markdown(f"""
<div class="hero">
    <div class="hero-badge">✦ Connectivity for Better Life · iForte</div>
    <h1>Reguler Project iForte · Smart Service System</h1>
    <p>Monitoring SLA, Aging, performa Search Engine & penggunaan sumber daya · Sumber: <strong>{source_name}</strong> ({total_rows:,} baris × {total_cols:,} kolom)</p>
</div>
""", unsafe_allow_html=True)

available_sla = [c for c in SLA_COLS if c in df.columns]
status_col = "Status SF" if "Status SF" in df.columns else None
active_mask = pd.Series(True, index=df.index)
if status_col:
    active_mask &= ~norm(df[status_col]).isin(["completed", "cancelled", "canceled"])
if "Opportunity: Stage" in df.columns:
    active_mask &= ~norm(df["Opportunity: Stage"]).isin(["cancellation", "cancelled", "canceled"])
active_df = df.loc[active_mask].copy()


def build_alerts(frame):
    rows = []
    for col in available_sla:
        overdue = sla_overdue(frame, col)
        subset = frame.loc[overdue].copy()
        if not subset.empty:
            subset["SLA Terlanggar"] = col
            subset["Status SLA"] = subset[col]
            rows.append(subset)
    if rows:
        out = pd.concat(rows, ignore_index=True)
        identity = [c for c in ["Opp Number", "Work Order Number", "Account: Account Name", "Location Name"] if c in out.columns]
        return out, identity
    return pd.DataFrame(), []


if page == "Dashboard Utama":
    section_heading("Filter Dashboard", "Interaktif")
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    dashboard_df = df.copy()
    date_col = "Target RFS" if "Target RFS" in dashboard_df.columns else ("Created Date" if "Created Date" in dashboard_df.columns else None)
    if date_col:
        dashboard_df["_DashboardDate"] = pd.to_datetime(dashboard_df[date_col], errors="coerce", dayfirst=True)
    else:
        dashboard_df["_DashboardDate"] = pd.NaT

    f1, f2, f3, f4, f5 = st.columns(5)
    pic_col = "PIC Project" if "PIC Project" in dashboard_df.columns else None
    project_col = "Opportunity: Opportunity Name" if "Opportunity: Opportunity Name" in dashboard_df.columns else ("Project Type" if "Project Type" in dashboard_df.columns else None)

    def filter_options(frame, col):
        if not col:
            return ["Semua"]
        vals = frame[col].dropna().astype(str).str.strip()
        vals = sorted(v for v in vals.unique().tolist() if v and v.casefold() not in ["nan", "none"])
        return ["Semua"] + vals

    selected_pic = f1.selectbox("PIC Project", filter_options(dashboard_df, pic_col), key="dash_pic")
    selected_project = f2.selectbox("Project", filter_options(dashboard_df, project_col), key="dash_project")
    years = sorted(dashboard_df["_DashboardDate"].dropna().dt.year.unique().tolist())
    selected_year = f3.selectbox("Tahun", ["Semua"] + [str(int(y)) for y in years], key="dash_year")
    months = list(range(1, 13))
    month_names = ["Januari", "Februari", "Maret", "April", "Mei", "Juni", "Juli", "Agustus", "September", "Oktober", "November", "Desember"]
    month_options = ["Semua"] + [f"{m:02d} - {month_names[m-1]}" for m in months]
    selected_month = f4.selectbox("Bulan", month_options, key="dash_month")
    selected_quarter = f5.selectbox("Quartal", ["Semua", "Q1", "Q2", "Q3", "Q4"], key="dash_quarter")
    st.markdown("</div>", unsafe_allow_html=True)

    if selected_pic != "Semua" and pic_col:
        dashboard_df = dashboard_df[dashboard_df[pic_col].fillna("").astype(str).str.strip() == selected_pic]
    if selected_project != "Semua" and project_col:
        dashboard_df = dashboard_df[dashboard_df[project_col].fillna("").astype(str).str.strip() == selected_project]
    if selected_year != "Semua":
        dashboard_df = dashboard_df[dashboard_df["_DashboardDate"].dt.year == int(selected_year)]
    if selected_month != "Semua":
        dashboard_df = dashboard_df[dashboard_df["_DashboardDate"].dt.month == int(selected_month[:2])]
    if selected_quarter != "Semua":
        quarter_num = int(selected_quarter[1])
        dashboard_df = dashboard_df[dashboard_df["_DashboardDate"].dt.quarter == quarter_num]

    dashboard_active_df = dashboard_df.copy()
    if status_col:
        dashboard_active_df = dashboard_active_df[~norm(dashboard_active_df[status_col]).isin(["completed", "cancelled", "canceled"])]
    if "Opportunity: Stage" in dashboard_active_df.columns:
        dashboard_active_df = dashboard_active_df[~norm(dashboard_active_df["Opportunity: Stage"]).isin(["cancellation", "cancelled", "canceled"])]

    date_basis = date_col if date_col else "tanggal tidak tersedia"
    st.caption(f"Periode berdasarkan: {date_basis} · Data sesuai filter: {len(dashboard_df):,} baris · Pekerjaan aktif: {len(dashboard_active_df):,} baris")

    section_heading("Ringkasan Operasional", "KPI Utama")
    a, b, c, d = st.columns(4)
    a.metric("Total baris sesuai filter", f"{len(dashboard_df):,}")
    b.metric("Jumlah kolom", f"{total_cols:,}")
    c.metric("Pekerjaan aktif", f"{len(dashboard_active_df):,}")
    alerts, ident = build_alerts(dashboard_active_df)
    d.metric("Peringatan SLA", f"{len(alerts):,}", delta="Overdue aktif", delta_color="inverse")

    section_heading("Analitik SLA & Status SF", "Visualisasi")
    if available_sla:
        cols = st.columns(len(available_sla))
        for i, col in enumerate(available_sla):
            count = int(sla_overdue(dashboard_active_df, col).sum())
            cols[i].metric(f"Overdue · {col}", f"{count:,}")

    ch1, ch2 = st.columns([1.25, 1])
    with ch1:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        if available_sla:
            chart = pd.DataFrame({"SLA": available_sla, "Overdue": [int(sla_overdue(dashboard_active_df, c).sum()) for c in available_sla]})
            fig_bar = px.bar(
                chart,
                x="SLA",
                y="Overdue",
                text="Overdue",
                title="Jumlah SLA Overdue pada Pekerjaan Aktif",
                color="SLA",
                color_discrete_sequence=CHART_COLORS,
            )
            fig_bar.update_traces(textposition="outside")
            fig_bar.update_layout(showlegend=False)
            st.plotly_chart(style_fig(fig_bar, height=340), use_container_width=True)
        else:
            st.warning("Kolom SLA 7/9/16/30 hari tidak ditemukan pada dataset.")
        st.markdown("</div>", unsafe_allow_html=True)

    with ch2:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        if "Status SF" in dashboard_df:
            counts = dashboard_df["Status SF"].fillna("(Kosong)").astype(str).value_counts().rename_axis("Status").reset_index(name="Jumlah")
            fig_pie = px.pie(
                counts,
                names="Status",
                values="Jumlah",
                hole=0.48,
                title="Distribusi Status SF",
                color_discrete_sequence=CHART_COLORS,
            )
            st.plotly_chart(style_fig(fig_pie, height=340), use_container_width=True)
        else:
            st.info("Kolom Status SF tidak tersedia pada dataset.")
        st.markdown("</div>", unsafe_allow_html=True)

    section_heading("Data Terbaru", "10 Baris Terakhir")
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    if "Last Modified Date" in dashboard_df:
        recent = dashboard_df.sort_values("Last Modified Date", ascending=False, na_position="last").head(10)
    else:
        recent = dashboard_df.head(10)
    st.dataframe(recent, use_container_width=True, hide_index=True)
    st.markdown("</div>", unsafe_allow_html=True)

elif page == "Monitoring SLA & Aging":
    section_heading("Monitoring SLA & Aging", "Real-Time Indicator")
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.caption("Indikator SLA dibaca langsung dari spreadsheet (SLA 7 Days, SLA 9 Days, SLA 16 Days (BA), dan SLA 30 Days (BA)).")
    include_completed = st.checkbox("Sertakan pekerjaan Completed/Cancellation", value=False)
    monitor_df = df.copy() if include_completed else active_df.copy()
    if "Status SF" in monitor_df:
        st.caption(f"Baris dipantau: {len(monitor_df):,} · Completed/Cancellation {'disertakan' if include_completed else 'dikecualikan'}")
    st.markdown("</div>", unsafe_allow_html=True)

    if available_sla:
        kpis = st.columns(len(available_sla))
        for i, col in enumerate(available_sla):
            over = int(sla_overdue(monitor_df, col).sum())
            kpis[i].metric(col, f"{over:,} overdue", delta=f"{len(monitor_df)-over:,} aman", delta_color="normal")

    alerts, _ = build_alerts(monitor_df)
    if not alerts.empty:
        st.markdown(f'<div class="status-banner status-danger">⚠️ Ditemukan <strong>{len(alerts):,}</strong> pelanggaran SLA. Tinjau daftar peringatan di bawah.</div>', unsafe_allow_html=True)
        alert_key = f"{len(alerts)}-{source_name}"
        if st.session_state.sla_alert_seen != alert_key:
            st.toast(f"Peringatan: {len(alerts):,} baris SLA berstatus Overdue", icon="⚠️")
            st.session_state.sla_alert_seen = alert_key

        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        filter_sla = st.selectbox("Filter jenis SLA", ["Semua"] + available_sla)
        if filter_sla != "Semua":
            alerts = alerts[alerts["SLA Terlanggar"] == filter_sla]
        preferred = [c for c in ["SLA Terlanggar", "Opp Number", "Opportunity: Opportunity Name", "Work Order Number", "Account: Account Name", "Location Name", "PIC Project", "Status SF", "Aging SLA (Tidak melihat hold)", "Aging WO KPI (berjalan)", "Target RFS", "SLA PAD"] if c in alerts.columns]
        st.dataframe(alerts[preferred], use_container_width=True, hide_index=True)
        st.download_button("⬇️ Unduh daftar peringatan SLA (Excel)", make_download(alerts), "peringatan_sla_overdue.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-banner status-success">✅ Tidak ditemukan status Overdue pada kolom SLA yang tersedia untuk filter saat ini.</div>', unsafe_allow_html=True)

    section_heading("Ringkasan Aging", "Distribusi Numerik")
    aging_present = [c for c in AGING_COLS if c in monitor_df.columns]
    if aging_present:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        selected = st.selectbox("Pilih indikator Aging", aging_present)
        values = pd.to_numeric(monitor_df[selected], errors="coerce").dropna()
        if len(values):
            x, y, z = st.columns(3)
            x.metric("Rata-rata aging", f"{values.mean():.1f} hari")
            y.metric("Aging tertinggi", f"{values.max():,.0f} hari")
            y2 = int((values > 0).sum())
            z.metric("Data dengan aging > 0", f"{y2:,}")
            hist_data = pd.DataFrame({"Aging (hari)": values})
            fig_hist = px.histogram(
                hist_data,
                x="Aging (hari)",
                title=f"Distribusi {selected}",
                labels={"count": "Jumlah data"},
                color_discrete_sequence=["#d9232e"],
            )
            st.plotly_chart(style_fig(fig_hist, height=340), use_container_width=True)
        st.markdown("</div>", unsafe_allow_html=True)

elif page == "Search Engine":
    section_heading("Search Engine", "Pencarian & Edit Data")
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    st.caption("Pencarian substring tanpa membedakan huruf besar/kecil dan filter multi-pilihan pada dataset aktif.")

    def unique_filter_values(frame, col):
        if not col or col not in frame.columns:
            return []
        vals = frame[col].dropna().astype(str).str.strip()
        vals = sorted(v for v in vals.unique().tolist() if v and v.casefold() not in ["nan", "none"])
        return vals

    pic_search_col = resolve_col(df, ["PIC Project", "Pic Project"])
    sf_search_col = resolve_col(df, ["Status SF", "status sf"])
    progress_search_col = resolve_col(df, ["Status Progress", "status progress"])

    query = st.text_input(
        "Masukkan kata kunci",
        placeholder="Contoh: Opp-136293, Completed, nama account, work order...",
    )

    f1, f2, f3 = st.columns(3)
    selected_pic_se = f1.multiselect(
        "PIC Project",
        unique_filter_values(df, pic_search_col),
        default=[],
        placeholder="Kosongkan = Semua PIC Project",
        key="se_pic",
    )
    selected_sf_se = f2.multiselect(
        "Status SF",
        unique_filter_values(df, sf_search_col),
        default=[],
        placeholder="Kosongkan = Semua Status SF",
        key="se_status_sf",
    )
    selected_progress_se = f3.multiselect(
        "Status Progress",
        unique_filter_values(df, progress_search_col),
        default=[],
        placeholder="Kosongkan = Semua Status Progress",
        key="se_status_progress",
    )

    scope = st.radio("Cakupan pencarian", ["Seluruh kolom", "Pilih kolom"], horizontal=True)
    selected_cols = (
        st.multiselect(
            "Kolom pencarian",
            list(df.columns),
            default=list(df.columns[: min(8, len(df.columns))]),
        )
        if scope == "Pilih kolom"
        else list(df.columns)
    )
    st.markdown("</div>", unsafe_allow_html=True)

    has_query = bool(query.strip())
    has_filters = bool(selected_pic_se or selected_sf_se or selected_progress_se)

    if has_query or has_filters:
        before = get_resource_snapshot()
        started = time.perf_counter()

        mask = pd.Series(True, index=df.index)

        if selected_pic_se and pic_search_col:
            mask &= df[pic_search_col].fillna("").astype(str).str.strip().isin(selected_pic_se)

        if selected_sf_se and sf_search_col:
            mask &= df[sf_search_col].fillna("").astype(str).str.strip().isin(selected_sf_se)

        if selected_progress_se and progress_search_col:
            mask &= df[progress_search_col].fillna("").astype(str).str.strip().isin(selected_progress_se)

        if has_query:
            term = query.strip().casefold()
            if selected_cols:
                text_matched = (
                    search_frame[selected_cols]
                    .apply(lambda col: col.str.contains(term, regex=False, na=False))
                    .any(axis=1)
                )
                mask &= text_matched
            else:
                mask &= False

        results = df.loc[mask].copy()
        elapsed = (time.perf_counter() - started) * 1000
        after = get_resource_snapshot()

        ringkasan_filter = []
        if selected_pic_se:
            ringkasan_filter.append(f"PIC={', '.join(selected_pic_se)}")
        if selected_sf_se:
            ringkasan_filter.append(f"SF={', '.join(selected_sf_se)}")
        if selected_progress_se:
            ringkasan_filter.append(f"Progress={', '.join(selected_progress_se)}")

        label_riwayat = query.strip() if has_query else f"[Filter: {', '.join(ringkasan_filter)}]"
        if has_query and ringkasan_filter:
            label_riwayat = f"{query.strip()} ({', '.join(ringkasan_filter)})"

        if before and after:
            resource = {
                "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                "kata_kunci": label_riwayat,
                "cpu_sebelum_pct": before["cpu"],
                "cpu_sesudah_pct": after["cpu"],
                "ram_sebelum_pct": before["ram"],
                "ram_sesudah_pct": after["ram"],
                "ram_digunakan_gb": after["ram_used"],
                "ram_total_gb": after["ram_total"],
            }
            st.session_state.resource_history.append(resource)

        st.session_state.search_history.append({
            "waktu": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
            "kata_kunci": label_riwayat,
            "waktu_ms": elapsed,
            "data_diperiksa": len(df),
            "hasil_ditemukan": len(results),
            "kolom": len(selected_cols) if has_query else len(df.columns),
        })

        speed = (
            "Sangat cepat"
            if elapsed < 100
            else "Cepat"
            if elapsed < 500
            else "Cukup lama"
            if elapsed <= 1500
            else "Lambat"
        )
        a, b, c, d = st.columns(4)
        a.metric("Waktu pencarian", f"{elapsed:.3f} ms")
        b.metric("Waktu (detik)", f"{elapsed/1000:.6f}")
        c.metric("Baris diperiksa", f"{len(df):,}")
        d.metric("Hasil ditemukan", f"{len(results):,}")
        st.markdown(f'<div class="status-banner status-info">⚡ Kecepatan pencarian: <strong>{speed}</strong></div>', unsafe_allow_html=True)

        if after:
            r1, r2, r3 = st.columns(3)
            r1.metric("CPU setelah pencarian", f"{after['cpu']:.1f}%")
            r2.metric("RAM terpakai", f"{after['ram_used']:.2f} GB / {after['ram_total']:.2f} GB")
            r3.metric("Persentase RAM", f"{after['ram']:.1f}%")

        section_heading("Hasil Pencarian", "Dapat Diedit")
        if not results.empty:
            st.markdown('<div class="panel-card">', unsafe_allow_html=True)
            st.caption("Kolom yang dapat diedit: **Reason Progress**, **Target RFS**, dan **Klasifikasi** (Rollback / Project Delay).")

            reason_col = resolve_col(results, ["Reason Progress", "Reason progress"])
            target_rfs_col = resolve_col(results, ["Target RFS", "target rfs"])
            klasifikasi_col = resolve_col(results, ["Klasifikasi", "klasifikasi"])

            results[reason_col] = results[reason_col].fillna("").astype(str)
            results[target_rfs_col] = pd.to_datetime(results[target_rfs_col], errors="coerce", dayfirst=True).dt.date
            results[klasifikasi_col] = results[klasifikasi_col].fillna("").astype(str)

            editable_cols = [reason_col, target_rfs_col, klasifikasi_col]
            other_cols = [c for c in results.columns if c not in editable_cols]
            ordered_results = results[editable_cols + other_cols]

            column_config = {
                reason_col: st.column_config.TextColumn(
                    "Reason Progress",
                    help="Isi alasan atau catatan progres pekerjaan",
                    width="medium",
                ),
                target_rfs_col: st.column_config.DateColumn(
                    "Target RFS",
                    help="Pilih tanggal Target RFS",
                    format="DD/MM/YYYY",
                ),
                klasifikasi_col: st.column_config.SelectboxColumn(
                    "Klasifikasi",
                    help="Pilih klasifikasi kendala (Rollback / Project Delay)",
                    options=["", "Rollback", "Project Delay"],
                    required=False,
                ),
            }

            edited_results = st.data_editor(
                ordered_results,
                column_config=column_config,
                disabled=other_cols,
                use_container_width=True,
                hide_index=True,
                key="search_results_editor",
            )

            st.markdown("<div style='height:10px'></div>", unsafe_allow_html=True)
            col_save, col_gs, col_dl1, col_dl2 = st.columns([1.1, 1.3, 1.3, 1.3])
            if col_save.button("💾 Simpan ke Sesi", use_container_width=True):
                for col_name in editable_cols:
                    assign_edited_column(st.session_state.edited_df, edited_results.index, col_name, edited_results[col_name])
                st.success("Perubahan pada Reason Progress, Target RFS, dan Klasifikasi berhasil disimpan ke sesi.")

            if col_gs.button("☁️ Simpan ke Google Sheets", use_container_width=True):
                for col_name in editable_cols:
                    assign_edited_column(st.session_state.edited_df, edited_results.index, col_name, edited_results[col_name])
                sa_json_payload = ""
                uploaded_sa = st.session_state.get("gs_sa_file")
                pasted_sa = st.session_state.get("gs_sa_text", "")
                if uploaded_sa is not None:
                    sa_json_payload = uploaded_sa.getvalue().decode("utf-8")
                elif str(pasted_sa).strip():
                    sa_json_payload = str(pasted_sa).strip()
                elif "gcp_service_account" in st.secrets:
                    sa_json_payload = json.dumps(dict(st.secrets["gcp_service_account"]))

                typed_target = str(st.session_state.get("gs_target_input", "")).strip()
                target_ref = typed_target or (online_url if source_mode == "Spreadsheet Online" else "")
                ws_name_val = str(st.session_state.get("gs_worksheet_name", ""))
                try:
                    if not sa_json_payload:
                        raise ValueError("Unggah file JSON Service Account, tempel JSON-nya di sidebar, atau atur st.secrets['gcp_service_account'].")
                    sheet_title, cell_count = push_edits_to_google_sheets(
                        service_account_json_str=sa_json_payload,
                        spreadsheet_id_or_url=target_ref,
                        worksheet_name=ws_name_val,
                        edited_frame=edited_results,
                        editable_cols=editable_cols,
                    )
                    load_online_spreadsheet.clear()
                    st.success(f"Berhasil menyimpan {cell_count} pembaruan sel ke tab '{sheet_title}' di Google Sheets.")
                except Exception as gs_err:
                    st.error(f"Gagal menyimpan ke Google Sheets: {gs_err}")

            col_dl1.download_button(
                "⬇️ Unduh hasil (Excel)",
                make_download(edited_results),
                "hasil_pencarian_edited.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )

            full_export_df = st.session_state.edited_df.copy()
            for col_name in editable_cols:
                assign_edited_column(full_export_df, edited_results.index, col_name, edited_results[col_name])
            col_dl2.download_button(
                "⬇️ Unduh semua (Excel)",
                make_download(full_export_df),
                "dataset_project_updated.xlsx",
                "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                use_container_width=True,
            )
            st.markdown("</div>", unsafe_allow_html=True)
        else:
            st.markdown('<div class="status-banner status-warn">Tidak ada data yang cocok dengan kata kunci atau filter yang dipilih.</div>', unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-banner status-info">Masukkan kata kunci atau pilih filter PIC Project / Status SF / Status Progress untuk mulai mencari.</div>', unsafe_allow_html=True)

elif page == "Monitoring Resource":
    section_heading("Monitoring Penggunaan RAM & Prosesor", "Sistem")
    snap = get_resource_snapshot()
    if snap:
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        a, b, c = st.columns(3)
        a.metric("Penggunaan CPU saat ini", f"{snap['cpu']:.1f}%")
        b.metric("RAM terpakai", f"{snap['ram_used']:.2f} GB")
        c.metric("RAM total", f"{snap['ram_total']:.2f} GB")
        st.progress(min(snap["ram"] / 100, 1), text=f"RAM digunakan {snap['ram']:.1f}%")
        st.markdown("</div>", unsafe_allow_html=True)
    else:
        st.markdown('<div class="status-banner status-warn">psutil belum tersedia. Jalankan: <code>pip install psutil</code></div>', unsafe_allow_html=True)

    hist = pd.DataFrame(st.session_state.resource_history)
    if hist.empty:
        st.markdown('<div class="status-banner status-info">Belum ada data penggunaan resource. Lakukan pencarian pada menu Search Engine.</div>', unsafe_allow_html=True)
    else:
        section_heading("Riwayat Resource Saat Pencarian", "Log")
        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        chart = hist.reset_index(names="Urutan")
        fig_res = px.line(
            chart,
            x="Urutan",
            y=["cpu_sesudah_pct", "ram_sesudah_pct"],
            markers=True,
            labels={"value": "Penggunaan (%)", "variable": "Resource", "Urutan": "Pencarian ke-"},
            title="CPU dan RAM Setelah Pencarian",
            color_discrete_sequence=["#d9232e", "#1f242e"],
        )
        st.plotly_chart(style_fig(fig_res, height=330), use_container_width=True)
        st.dataframe(hist.iloc[::-1], use_container_width=True, hide_index=True)
        st.download_button("⬇️ Unduh log resource (CSV)", hist.to_csv(index=False).encode("utf-8-sig"), "resource_monitor.csv", "text/csv")
        st.markdown("</div>", unsafe_allow_html=True)

elif page == "Evaluasi Search Engine":
    section_heading("Evaluasi Search Engine", "Performa")
    history = pd.DataFrame(st.session_state.search_history)
    if history.empty:
        st.markdown('<div class="status-banner status-info">Belum ada riwayat pencarian pada sesi ini.</div>', unsafe_allow_html=True)
    else:
        a, b, c, d = st.columns(4)
        a.metric("Total pencarian", len(history))
        b.metric("Rata-rata", f"{history.waktu_ms.mean():.3f} ms")
        c.metric("Tercepat", f"{history.waktu_ms.min():.3f} ms")
        d.metric("Terlama", f"{history.waktu_ms.max():.3f} ms")

        st.markdown('<div class="panel-card">', unsafe_allow_html=True)
        chart = history.reset_index(names="Urutan")
        fig_eval = px.line(
            chart,
            x="Urutan",
            y="waktu_ms",
            markers=True,
            hover_data=["kata_kunci", "hasil_ditemukan"],
            labels={"waktu_ms": "Waktu (ms)"},
            title="Latensi Pencarian per Eksekusi",
            color_discrete_sequence=["#d9232e"],
        )
        st.plotly_chart(style_fig(fig_eval, height=340), use_container_width=True)
        st.dataframe(history.iloc[::-1], use_container_width=True, hide_index=True)
        st.download_button("⬇️ Unduh riwayat (CSV)", history.to_csv(index=False).encode("utf-8-sig"), "riwayat_pencarian.csv", "text/csv")
        st.markdown("</div>", unsafe_allow_html=True)

elif page == "Data Explorer":
    section_heading("Data Explorer", "Eksplorasi Tabel")
    st.markdown('<div class="panel-card">', unsafe_allow_html=True)
    f_col1, f_col2 = st.columns([2, 1])
    chosen = f_col1.selectbox("Filter berdasarkan kolom", ["(Tanpa filter)"] + list(df.columns))
    limit = f_col2.selectbox("Jumlah baris", ["100", "500", "1000", "Semua"])
    view = df
    if chosen != "(Tanpa filter)":
        vals = sorted(df[chosen].dropna().astype(str).unique().tolist())
        val = st.selectbox("Pilih nilai", ["(Semua nilai)"] + vals)
        if val != "(Semua nilai)":
            view = view[df[chosen].astype(str) == val]
    if limit != "Semua":
        view = view.head(int(limit))
    st.caption(f"Menampilkan {len(view):,} dari {len(df):,} baris.")
    st.dataframe(view, use_container_width=True, hide_index=True)
    st.download_button("⬇️ Unduh data (Excel)", make_download(view), "data_explorer.xlsx", "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    st.markdown("</div>", unsafe_allow_html=True)

st.sidebar.divider()
st.sidebar.caption(f"Dataset aktif: {total_rows:,} baris × {total_cols:,} kolom")

