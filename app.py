import io
import time
from pathlib import Path
from datetime import datetime

import pandas as pd
import plotly.express as px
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

st.set_page_config(page_title="Smart Service System", page_icon="🔎", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<style>
.main {background:#f6f8fc}
[data-testid="stMetric"] {background:white;padding:14px;border-radius:12px;border:1px solid #e8edf5}
.hero {padding:22px 26px;border-radius:16px;color:white;background:linear-gradient(120deg,#142d4e,#2367a8);margin-bottom:18px}
.hero h1 {margin:0;font-size:29px}.hero p {margin:7px 0 0;opacity:.9}
</style>
""", unsafe_allow_html=True)

DEFAULT_FILE = Path(__file__).with_name("data_project.xlsx")
SLA_COLS = ["SLA 7 Days", "SLA 9 Days", "SLA 16 Days (BA)", "SLA 30 Days (BA)"]
AGING_COLS = ["Aging WO KPI (berjalan)", "Aging SLA (Tidak melihat hold)", "Aging ATP"]

@st.cache_data(ttl=300, show_spinner="Mengambil dataset spreadsheet online...")
def load_online_spreadsheet(url, file_type, sheet_name):
    """Load a public Google Sheets/CSV/XLSX URL. Cache for 5 minutes."""
    import re
    import requests

    clean_url = url.strip()
    # Tangani URL Google Sheets "Publish to web" (/spreadsheets/d/e/2PACX-...)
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
        # Tangani URL standar Google Sheets (/spreadsheets/d/{sheet_id}/...)
        match = re.search(r"docs\.google\.com/spreadsheets/d/([a-zA-Z0-9-_]+)", clean_url)
        if match:
            sheet_id = match.group(1)
            gid_match = re.search(r"(?:[?&#])gid=([0-9]+)", clean_url)
            gid = gid_match.group(1) if gid_match else "0"
            if file_type == "CSV":
                clean_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=csv&gid={gid}"
            else:
                clean_url = f"https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx"

    # Excel Online / OneDrive share links can often be made downloadable by adding download=1.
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
        return {"ram": psutil.virtual_memory().percent, "cpu": psutil.cpu_percent(interval=None),
                "ram_used": psutil.virtual_memory().used / (1024**3),
                "ram_total": psutil.virtual_memory().total / (1024**3)}
    except Exception:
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
    import re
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
    import json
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

    # Cocokkan baris berdasarkan nomor baris sheet (df.index + 2 karena header di baris 1 & index 0-based)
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

def resolve_col(frame, candidates):
    col_map = {c.strip().casefold(): c for c in frame.columns}
    for cand in candidates:
        found = col_map.get(cand.strip().casefold())
        if found:
            return found
    return None

st.sidebar.markdown("## 🔎 Smart Service")
st.sidebar.caption("SLA Aging Monitor & Intelligent Search")
st.sidebar.caption("Data dapat diambil langsung dari spreadsheet online.")
pages = ["Dashboard Utama", "Monitoring SLA & Aging", "Search Engine", "Monitoring Resource", "Evaluasi Search Engine", "Data Explorer"]
page = st.sidebar.radio("Navigasi", pages)
source_mode = st.sidebar.radio(
    "Sumber dataset",
    ["Spreadsheet Online", "File Excel lokal", "Dataset bawaan"],
    help="Pilih Spreadsheet Online untuk mengambil data langsung dari Google Sheets atau URL CSV/XLSX yang dapat diakses."
)
uploaded = None
try:
    if source_mode == "Spreadsheet Online":
        online_url = st.sidebar.text_input(
            "URL spreadsheet online",
            value="https://docs.google.com/spreadsheets/d/e/2PACX-1vQV0VYJimtWJVS1-Bx4CtYiDjSjy9Mz3n4DghPnrOcvwBtatDi3Xn9JGNBZAjf7FSUDFmmxnxlI2-F6/pub?gid=635799447&single=true&output=csv",
            help="Sumber data utama yang diberikan. Google Sheets harus diatur sebagai Viewer untuk siapa saja yang memiliki link, atau dipublikasikan ke web."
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
            st.info("Masukkan URL spreadsheet online pada sidebar, lalu klik **Ambil / Refresh Data Online**.")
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
            st.info("Unggah file Excel melalui sidebar.")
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
    **Periksa hal berikut:**
    - Link spreadsheet benar dan dapat diakses oleh aplikasi.
    - Google Sheets sudah dibagikan sebagai **Viewer – Anyone with the link**, atau dipublikasikan ke web.
    - Pilihan format CSV/XLSX sesuai dengan URL.
    - Untuk Excel Online/OneDrive, gunakan link berbagi yang mengizinkan unduhan.
    """)
    st.stop()

for key, default in [("search_history", []), ("resource_history", []), ("sla_alert_seen", None)]:
    if key not in st.session_state:
        st.session_state[key] = default

# Simpan salinan dataset di session_state agar hasil edit di Search Engine tersimpan selama sesi aktif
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

total_rows, total_cols = df.shape
st.markdown(f"""<div class="hero"><h1>Smart Service System</h1>
<p>Monitoring SLA, Aging, performa Search Engine dan penggunaan sumber daya komputer · Dataset: {source_name}</p></div>""", unsafe_allow_html=True)

# Prepare SLA view from the exact SLA status columns in supplied workbook.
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
        # Keep each SLA breach as its own alert because each SLA has a separate target.
        return out, identity
    return pd.DataFrame(), []

if page == "Dashboard Utama":
    st.subheader("Filter Dashboard")
    # Filter dashboard berdasarkan PIC, nama project, dan periode Target RFS.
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
    st.subheader("Ringkasan Operasional")
    a,b,c,d = st.columns(4)
    a.metric("Total baris sesuai filter", f"{len(dashboard_df):,}")
    b.metric("Jumlah kolom", f"{total_cols:,}")
    c.metric("Pekerjaan aktif", f"{len(dashboard_active_df):,}")
    alerts, ident = build_alerts(dashboard_active_df)
    d.metric("Peringatan SLA", f"{len(alerts):,}", delta="Per baris SLA yang overdue", delta_color="inverse")
    st.markdown("### Status SLA dari dataset")
    if available_sla:
        cols = st.columns(len(available_sla))
        for i, col in enumerate(available_sla):
            count = int(sla_overdue(dashboard_active_df, col).sum())
            cols[i].metric(f"Overdue · {col}", f"{count:,}")
        chart = pd.DataFrame({"SLA": available_sla, "Overdue": [int(sla_overdue(dashboard_active_df,c).sum()) for c in available_sla]})
        st.plotly_chart(px.bar(chart, x="SLA", y="Overdue", text="Overdue", title="Jumlah SLA Overdue pada pekerjaan aktif"), use_container_width=True)
    else:
        st.warning("Kolom SLA 7/9/16/30 hari tidak ditemukan pada dataset.")
    if "Status SF" in dashboard_df:
        counts=dashboard_df["Status SF"].fillna("(Kosong)").astype(str).value_counts().rename_axis("Status").reset_index(name="Jumlah")
        st.plotly_chart(px.pie(counts,names="Status",values="Jumlah",hole=.45,title="Distribusi Status SF"),use_container_width=True)
    st.markdown("### Data terbaru (berdasarkan Last Modified Date)")
    if "Last Modified Date" in dashboard_df:
        recent=dashboard_df.sort_values("Last Modified Date",ascending=False,na_position="last").head(10)
    else: recent=dashboard_df.head(10)
    st.dataframe(recent,use_container_width=True,hide_index=True)

elif page == "Monitoring SLA & Aging":
    st.subheader("Monitoring SLA & Aging")
    st.caption("Aplikasi membaca indikator SLA yang sudah tersedia di spreadsheet: SLA 7 Days, SLA 9 Days, SLA 16 Days (BA), dan SLA 30 Days (BA). Status Overdue tidak dihitung ulang dengan ambang buatan.")
    include_completed=st.checkbox("Sertakan pekerjaan Completed/Cancellation", value=False)
    monitor_df=df.copy() if include_completed else active_df.copy()
    if "Status SF" in monitor_df:
        st.caption(f"Baris dipantau: {len(monitor_df):,} · Completed/Cancellation {'disertakan' if include_completed else 'dikecualikan'}")
    if available_sla:
        kpis=st.columns(len(available_sla))
        for i,col in enumerate(available_sla):
            over=int(sla_overdue(monitor_df,col).sum())
            kpis[i].metric(col, f"{over:,} overdue", delta=f"{len(monitor_df)-over:,} tidak overdue", delta_color="normal")
    alerts, _ = build_alerts(monitor_df)
    if not alerts.empty:
        st.error(f"⚠️ Ditemukan {len(alerts):,} pelanggaran SLA. Tinjau daftar peringatan di bawah.")
        # User-visible notification when alert count changes during this session.
        alert_key=f"{len(alerts)}-{source_name}"
        if st.session_state.sla_alert_seen != alert_key:
            st.toast(f"Peringatan: {len(alerts):,} baris SLA berstatus Overdue", icon="⚠️")
            st.session_state.sla_alert_seen=alert_key
        filter_sla=st.selectbox("Filter jenis SLA", ["Semua"]+available_sla)
        if filter_sla!="Semua":
            alerts=alerts[alerts["SLA Terlanggar"]==filter_sla]
        preferred=[c for c in ["SLA Terlanggar","Opp Number","Opportunity: Opportunity Name","Work Order Number","Account: Account Name","Location Name","PIC Project","Status SF","Aging SLA (Tidak melihat hold)","Aging WO KPI (berjalan)","Target RFS","SLA PAD"] if c in alerts.columns]
        st.dataframe(alerts[preferred],use_container_width=True,hide_index=True)
        st.download_button("⬇️ Unduh daftar peringatan SLA (Excel)",make_download(alerts),"peringatan_sla_overdue.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    else:
        st.success("Tidak ditemukan status Overdue pada kolom SLA yang tersedia untuk filter saat ini.")
    st.markdown("### Ringkasan Aging")
    aging_present=[c for c in AGING_COLS if c in monitor_df.columns]
    if aging_present:
        selected=st.selectbox("Pilih indikator Aging",aging_present)
        values=pd.to_numeric(monitor_df[selected],errors="coerce").dropna()
        if len(values):
            x,y,z=st.columns(3)
            x.metric("Rata-rata aging",f"{values.mean():.1f} hari")
            y.metric("Aging tertinggi",f"{values.max():,.0f} hari")
            y2=int((values>0).sum())
            z.metric("Data dengan aging > 0",f"{y2:,}")
            hist_data=pd.DataFrame({"Aging (hari)": values})
            st.plotly_chart(px.histogram(hist_data,x="Aging (hari)",title=f"Distribusi {selected}",labels={"count":"Jumlah data"}),use_container_width=True)
    st.info("Catatan: status SLA mengikuti kolom status pada spreadsheet. Aging numerik ditampilkan terpisah; aplikasi tidak menganggap nilai aging sebagai batas SLA baru.")

elif page == "Search Engine":
    st.subheader("Search Engine")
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
        st.info(f"Kecepatan pencarian: **{speed}**")

        if after:
            r1, r2, r3 = st.columns(3)
            r1.metric("CPU setelah pencarian", f"{after['cpu']:.1f}%")
            r2.metric("RAM terpakai", f"{after['ram_used']:.2f} GB / {after['ram_total']:.2f} GB")
            r3.metric("Persentase RAM", f"{after['ram']:.1f}%")
        else:
            st.warning("Pengukuran RAM/CPU tidak tersedia. Instal psutil: pip install psutil")

        st.markdown("### Hasil Pencarian (Dapat Diedit)")
        st.caption("Kolom yang dapat diedit: **Reason Progress**, **Target RFS**, dan **Klasifikasi** (Rollback / Project Delay).")

        if not results.empty:
            reason_col = resolve_col(results, ["Reason Progress", "Reason progress"])
            target_rfs_col = resolve_col(results, ["Target RFS", "target rfs"])
            klasifikasi_col = resolve_col(results, ["Klasifikasi", "klasifikasi"])

            # Pastikan tipe data sesuai untuk editor (Date & Text)
            results[reason_col] = results[reason_col].fillna("").astype(str)
            results[target_rfs_col] = pd.to_datetime(results[target_rfs_col], errors="coerce", dayfirst=True).dt.date
            results[klasifikasi_col] = results[klasifikasi_col].fillna("").astype(str)

            # Tampilkan 3 kolom editable di bagian depan agar mudah diakses tanpa scroll jauh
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
                    import json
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

            # Update salinan full dataset sementara untuk tombol unduh semua data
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
        else:
            st.warning("Tidak ada data yang cocok.")
    else:
        st.info("Masukkan kata kunci atau pilih filter PIC Project / Status SF / Status Progress untuk mulai mencari.")

elif page == "Monitoring Resource":
    st.subheader("Monitoring Penggunaan RAM & Prosesor")
    st.caption("Menampilkan snapshot penggunaan RAM dan CPU komputer saat pencarian dilakukan. Nilai CPU/RAM adalah penggunaan seluruh mesin, bukan hanya proses Streamlit.")
    snap=get_resource_snapshot()
    if snap:
        a,b,c=st.columns(3)
        a.metric("Penggunaan CPU saat ini",f"{snap['cpu']:.1f}%")
        b.metric("RAM terpakai",f"{snap['ram_used']:.2f} GB")
        c.metric("RAM total",f"{snap['ram_total']:.2f} GB")
        st.progress(min(snap["ram"]/100,1),text=f"RAM digunakan {snap['ram']:.1f}%")
    else:
        st.warning("psutil belum tersedia. Jalankan: pip install psutil")
    hist=pd.DataFrame(st.session_state.resource_history)
    if hist.empty:
        st.info("Belum ada data penggunaan resource. Lakukan pencarian pada menu Search Engine.")
    else:
        st.markdown("### Resource saat Search Engine digunakan")
        st.dataframe(hist.iloc[::-1],use_container_width=True,hide_index=True)
        chart=hist.reset_index(names="Urutan")
        st.plotly_chart(px.line(chart,x="Urutan",y=["cpu_sesudah_pct","ram_sesudah_pct"],markers=True,
            labels={"value":"Penggunaan (%)","variable":"Resource","Urutan":"Pencarian ke-"},title="CPU dan RAM setelah pencarian"),use_container_width=True)
        st.download_button("⬇️ Unduh log resource (CSV)",hist.to_csv(index=False).encode("utf-8-sig"),"resource_monitor.csv","text/csv")

elif page == "Evaluasi Search Engine":
    st.subheader("Evaluasi Search Engine")
    history=pd.DataFrame(st.session_state.search_history)
    if history.empty: st.info("Belum ada riwayat pencarian pada sesi ini.")
    else:
        a,b,c,d=st.columns(4)
        a.metric("Total pencarian",len(history))
        b.metric("Rata-rata",f"{history.waktu_ms.mean():.3f} ms")
        c.metric("Tercepat",f"{history.waktu_ms.min():.3f} ms")
        d.metric("Terlama",f"{history.waktu_ms.max():.3f} ms")
        chart=history.reset_index(names="Urutan")
        st.plotly_chart(px.line(chart,x="Urutan",y="waktu_ms",markers=True,hover_data=["kata_kunci","hasil_ditemukan"],labels={"waktu_ms":"Waktu (ms)"}),use_container_width=True)
        st.dataframe(history.iloc[::-1],use_container_width=True,hide_index=True)
        st.download_button("⬇️ Unduh riwayat (CSV)",history.to_csv(index=False).encode("utf-8-sig"),"riwayat_pencarian.csv","text/csv")

elif page == "Data Explorer":
    st.subheader("Data Explorer")
    chosen=st.selectbox("Filter berdasarkan kolom",["(Tanpa filter)"]+list(df.columns))
    view=df
    if chosen!="(Tanpa filter)":
        vals=sorted(df[chosen].dropna().astype(str).unique().tolist())
        val=st.selectbox("Pilih nilai",["(Semua nilai)"]+vals)
        if val!="(Semua nilai)": view=view[df[chosen].astype(str)==val]
    limit=st.selectbox("Jumlah baris",["100","500","1000","Semua"])
    if limit!="Semua": view=view.head(int(limit))
    st.write(f"Menampilkan {len(view):,} baris.")
    st.dataframe(view,use_container_width=True,hide_index=True)
    st.download_button("⬇️ Unduh data (Excel)",make_download(view),"data_explorer.xlsx","application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")



st.sidebar.divider()
st.sidebar.markdown("### ☁️ Simpan ke Google Sheets")
st.sidebar.caption("Opsional: gunakan Service Account yang punya akses **Editor** ke spreadsheet.")
gs_target_input = st.sidebar.text_input(
    "URL / ID Spreadsheet Target",
    value="",
    placeholder="https://docs.google.com/spreadsheets/d/ID/edit",
    key="gs_target_input",
)
gs_worksheet_name = st.sidebar.text_input(
    "Nama Worksheet / Tab",
    value="",
    placeholder="Kosongkan = tab pertama",
    key="gs_worksheet_name",
)
gs_sa_file = st.sidebar.file_uploader(
    "File JSON Service Account",
    type=["json"],
    key="gs_sa_file",
)
gs_sa_text = st.sidebar.text_area(
    "Atau tempel isi JSON Service Account",
    value="",
    height=90,
    placeholder='{"type": "service_account", ...}',
    key="gs_sa_text",
)

st.sidebar.divider()
st.sidebar.caption(f"Dataset aktif: {total_rows:,} baris × {total_cols:,} kolom")
