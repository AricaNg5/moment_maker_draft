"""Moment Market - clean analytics dashboard shell (Patch A)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd

from src.data_loader import load_windows
from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing, DEFAULT_BASE_PRICE

st.set_page_config(page_title="Moment Market", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
<style>
html, body, [data-testid="stAppViewContainer"] { background:#F8FAFC; }
[data-testid="stHeader"] { background:transparent; }
.main .block-container { max-width:1360px; padding:20px 28px 40px; }
section[data-testid="stSidebar"] { background:#FFFFFF; border-right:1px solid #E2E8F0; }
h1, h2, h3, h4 { color:#0F172A; font-family:-apple-system,BlinkMacSystemFont,Segoe UI,Roboto,sans-serif; }
[data-baseweb="tab-list"] { border-bottom:1px solid #E2E8F0 !important; gap:2px !important; }
[data-baseweb="tab"] { color:#64748B !important; font-size:13px !important; font-weight:600 !important;
  padding:10px 14px !important; }
[data-baseweb="tab"][aria-selected="true"] { color:#0F172A !important; background:transparent !important;
  border-bottom:2px solid #2563EB !important; }
.mm-card { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:8px; padding:18px 20px; }
.mm-kpi-label { color:#64748B; font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:.04em; }
.mm-kpi-value { color:#0F172A; font-size:26px; font-weight:600; line-height:32px; margin-top:6px; font-variant-numeric:tabular-nums; }
.mm-kpi-sub { color:#64748B; font-size:12px; margin-top:4px; }
.mm-badge { display:inline-block; font-size:11px; font-weight:600; padding:3px 8px; border-radius:999px;
  background:#F1F5F9; color:#334155; border:1px solid #E2E8F0; }
.mm-badge-primary { background:#EFF6FF; color:#1D4ED8; border-color:#DBEAFE; }
.mm-badge-success { background:#ECFDF5; color:#047857; border-color:#D1FAE5; }
.mm-badge-warning { background:#FFFBEB; color:#B45309; border-color:#FEF3C7; }
.mm-badge-danger  { background:#FEF2F2; color:#B91C1C; border-color:#FEE2E2; }
.mm-badge-premium { background:#F5F3FF; color:#6D28D9; border-color:#EDE9FE; }
.mm-section-title { color:#0F172A; font-size:14px; font-weight:600; margin-bottom:10px; }
.mm-muted { color:#64748B; font-size:13px; }
</style>
    """,
    unsafe_allow_html=True,
)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "sample_windows.csv"


def compact_money(v):
    try:
        v = float(v or 0)
    except Exception:
        return "-"
    if abs(v) >= 1_000_000: return f"${v/1_000_000:,.2f}M"
    if abs(v) >= 1_000: return f"${v/1_000:,.1f}K"
    return f"${v:,.0f}"


def kpi_card(label, value, sub=""):
    return (
        f"<div class='mm-card'>"
        f"<div class='mm-kpi-label'>{label}</div>"
        f"<div class='mm-kpi-value'>{value}</div>"
        f"<div class='mm-kpi-sub'>{sub}</div>"
        f"</div>"
    )


def badge(text, tone=""):
    cls = {"primary":"mm-badge-primary","success":"mm-badge-success","warning":"mm-badge-warning",
           "danger":"mm-badge-danger","premium":"mm-badge-premium"}.get(tone, "")
    return f"<span class='mm-badge {cls}'>{text}</span>"


# --- Sidebar controls ---
st.sidebar.markdown("### Data Source")
data_source_mode = st.sidebar.radio(
    "Source",
    ["Sample Data", "Upload CSV", "Local CSV Path"],
    key="data_source_mode",
    label_visibility="collapsed",
)
uploaded_file = None
local_path_text = ""
if data_source_mode == "Upload CSV":
    uploaded_file = st.sidebar.file_uploader("Upload hockey windows CSV", type=["csv"])
elif data_source_mode == "Local CSV Path":
    local_path_text = st.sidebar.text_input(
        "Local CSV path",
        value="data/raw/real_hockey_windows_for_moment_market.csv",
    )

st.sidebar.markdown("### Pricing")
base_price = st.sidebar.number_input(
    "Base Slot Price ($)", value=DEFAULT_BASE_PRICE, step=1000, format="%d"
)
scenario = st.sidebar.selectbox(
    "Scenario",
    ["Balanced", "Aggressive", "Conservative"],
    index=0,
)


def _load_dataframe(mode, uploaded, local_text):
    if mode == "Upload CSV" and uploaded is not None:
        raw = pd.read_csv(uploaded)
        return raw, "Uploaded CSV", uploaded.name
    if mode == "Local CSV Path" and local_text.strip():
        p = Path(local_text.strip())
        if not p.is_absolute():
            p = Path(__file__).resolve().parent.parent / p
        if p.exists():
            return pd.read_csv(str(p)), "Local CSV", str(p)
    return load_windows(str(DATA_PATH)), "Sample Data", str(DATA_PATH)


try:
    raw_df, source_label, source_detail = _load_dataframe(
        data_source_mode, uploaded_file, local_path_text
    )
    df = calculate_hmvi(raw_df)
    df = calculate_pricing(df, base_price=int(base_price))
except Exception as exc:
    st.error(f"Data pipeline failed: {exc}")
    st.stop()

row_count = len(df)


# --- Header ---
st.markdown(
    f"""
<div style="display:flex;align-items:center;justify-content:space-between;gap:16px;
padding:6px 4px 18px;">
  <div>
    <div style="font-size:22px;font-weight:700;color:#0F172A;letter-spacing:-.01em;">Moment Market</div>
    <div class="mm-muted">Hockey ad pricing intelligence</div>
  </div>
  <div style="display:flex;gap:8px;flex-wrap:wrap;">
    {badge(f"Source · {source_label}", "primary")}
    {badge(f"Rows · {row_count:,}")}
    {badge(f"Scenario · {scenario}")}
    {badge(f"Base · ${int(base_price):,}")}
  </div>
</div>
""",
    unsafe_allow_html=True,
)


# --- Tabs ---
tab_overview, tab_moments, tab_sponsors, tab_model = st.tabs(
    ["Overview", "Moments", "Sponsors", "Model"]
)


# --- Overview ---
with tab_overview:
    flat_rev = float(base_price) * row_count
    mm_rev = float(pd.to_numeric(df["final_price"], errors="coerce").fillna(0).sum())
    money_left = mm_rev - flat_rev
    lift_pct = (money_left / flat_rev * 100) if flat_rev else 0

    sellable_mask = df["tier"].isin(["Premium", "Clutch", "Iconic", "Historic"])
    sellable_n = int(sellable_mask.sum())
    premium_n = int(df["tier"].isin(["Premium", "Clutch"]).sum())
    reserve_n = int(df["tier"].isin(["Iconic", "Historic"]).sum())

    hmvi = pd.to_numeric(df["hmvi_score"], errors="coerce").fillna(0)
    model_conf = float(hmvi.mean())

    k1, k2, k3, k4 = st.columns(4, gap="small")
    k1.markdown(kpi_card("Revenue Opportunity", compact_money(money_left),
                          f"+{lift_pct:.0f}% vs flat baseline"), unsafe_allow_html=True)
    k2.markdown(kpi_card("Sellable Inventory", f"{sellable_n:,}",
                          f"{(sellable_n/row_count*100 if row_count else 0):.0f}% of windows"),
                unsafe_allow_html=True)
    k3.markdown(kpi_card("Premium Windows", f"{premium_n:,}",
                          f"{reserve_n:,} in reserve tier"), unsafe_allow_html=True)
    k4.markdown(kpi_card("Model Confidence", f"{model_conf:.0f}",
                          "avg HMVI score, 0-100"), unsafe_allow_html=True)

    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    left, right = st.columns([1.4, 1], gap="large")
    with left:
        st.markdown("<div class='mm-card'>", unsafe_allow_html=True)
        st.markdown("<div class='mm-section-title'>Revenue Bridge</div>", unsafe_allow_html=True)
        st.markdown("<div class='mm-muted'>Flat baseline stacked with model uplift by tier.</div>",
                    unsafe_allow_html=True)
        st.markdown("<div style='height:60px;background:#F1F5F9;border-radius:6px;margin-top:12px;'></div>",
                    unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        st.markdown("<div class='mm-card'>", unsafe_allow_html=True)
        st.markdown("<div class='mm-section-title'>Top Priced Moments</div>", unsafe_allow_html=True)
        st.markdown("<div class='mm-muted'>Placeholder - table lands in Patch B.</div>",
                    unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

    with right:
        st.markdown("<div class='mm-card'>", unsafe_allow_html=True)
        st.markdown("<div class='mm-section-title'>Inventory Mix</div>", unsafe_allow_html=True)
        st.markdown("<div class='mm-muted'>Placeholder - stacked bar lands in Patch B.</div>",
                    unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        st.markdown("<div class='mm-card'>", unsafe_allow_html=True)
        st.markdown("<div class='mm-section-title'>Package Capacity</div>", unsafe_allow_html=True)
        st.markdown("<div class='mm-muted'>Placeholder.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)

        st.markdown("<div style='height:16px'></div>", unsafe_allow_html=True)

        st.markdown("<div class='mm-card'>", unsafe_allow_html=True)
        st.markdown("<div class='mm-section-title'>Alerts</div>", unsafe_allow_html=True)
        st.markdown("<div class='mm-muted'>No alerts.</div>", unsafe_allow_html=True)
        st.markdown("</div>", unsafe_allow_html=True)


with tab_moments:
    st.markdown("<div class='mm-card'><div class='mm-section-title'>Moments</div>"
                "<div class='mm-muted'>Selected moment view - built in Patch B.</div></div>",
                unsafe_allow_html=True)

with tab_sponsors:
    st.markdown("<div class='mm-card'><div class='mm-section-title'>Sponsors</div>"
                "<div class='mm-muted'>Sponsor delivery and packages - built in Patch C.</div></div>",
                unsafe_allow_html=True)

with tab_model:
    st.markdown("<div class='mm-card'><div class='mm-section-title'>Model Trust Center</div>"
                "<div class='mm-muted'>Accuracy, calibration, methodology, data quality - built in Patch D.</div></div>",
                unsafe_allow_html=True)
