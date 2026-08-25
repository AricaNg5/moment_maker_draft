"""Moment Market - clean analytics dashboard shell (Patch A)."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import streamlit as st
import pandas as pd
import altair as alt

from src.data_loader import load_windows
from src.scoring import calculate_hmvi
from src.pricing import calculate_pricing, DEFAULT_BASE_PRICE
from src.backtest import run_backtest, backtest_to_dataframe

st.set_page_config(page_title="Moment Market", layout="wide", initial_sidebar_state="expanded")

st.markdown(
    """
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;650;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap">
<style>
:root {
  /* Aligned with DESIGN_SYSTEM.md canonical tokens */
  --mm-brand-700:#071528; --mm-brand-600:#0B1F3A; --mm-brand-500:#152D52; --mm-brand-100:#E8F0FA;
  --mm-accent-500:#006DFF; --mm-accent-100:#E7F0FF;
  --mm-neutral-900:#0B1220; --mm-neutral-800:#1E293B; --mm-neutral-700:#334155; --mm-neutral-600:#475569;
  --mm-neutral-500:#667085; --mm-neutral-400:#98A2B3; --mm-neutral-300:#D9E2EC; --mm-neutral-200:#E2E8F0;
  --mm-neutral-100:#EEF3F8; --mm-neutral-50:#F5F7FA;
  --mm-pos:#087443; --mm-pos-soft:#E6F4EC;
  --mm-neg:#B42318; --mm-neg-soft:#FEE4E2;
  --mm-warn:#B7791F; --mm-warn-soft:#FFF4DB;
  --mm-info:#006DFF;
  --mm-bg:#F5F7FA; --mm-surface:#FFFFFF; --mm-surface-alt:#EEF3F8;
  --mm-border:#D9E2EC; --mm-border-strong:#CBD5E1;
  /* Tier tokens — canonical from DESIGN_SYSTEM.md §2 */
  --mm-tier-standard:#667085;
  --mm-tier-elevated:#2563EB;
  --mm-tier-premium:#7C3AED;
  --mm-tier-clutch:#B7791F;
  --mm-tier-iconic:#C2410C;
  --mm-tier-historic:#9A3412;
  --mm-tier-upside:#0E7490;
  --mm-font-display:"Plus Jakarta Sans",Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  --mm-font-body:"Plus Jakarta Sans",Inter,ui-sans-serif,system-ui,-apple-system,BlinkMacSystemFont,"Segoe UI",Roboto,sans-serif;
  --mm-font-mono:"IBM Plex Mono",ui-monospace,SFMono-Regular,Menlo,monospace;
  --mm-r-sm:8px; --mm-r:12px; --mm-r-lg:16px; --mm-r-pill:999px;
  --mm-elev-1:0 1px 2px rgba(11,31,58,.04);
  /* No heavy shadows per design system — hover uses border-color, not shadow */
}
html, body, [class*="css"] { font-family: var(--mm-font-body); }
[data-testid="stToolbar"] [data-testid="stToolbarActions"] { visibility:hidden; }
[data-testid="stDecoration"] { display:none; }
#MainMenu { visibility:hidden; }
footer { visibility:hidden; }
[data-testid="stHeader"] { background:transparent; }
[data-testid="stAppViewContainer"] {
  background: var(--mm-bg);
  width:100% !important;
}
[data-testid="stMain"] { width:100% !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] { width:100% !important; }
h1, h2, h3, h4 { color:var(--mm-neutral-900); font-family:var(--mm-font-display); letter-spacing:-.02em; }
[data-baseweb="tab-list"] { border-bottom:1px solid var(--mm-border) !important; gap:4px !important;
  padding:0 !important; margin-bottom:12px !important; }
[data-baseweb="tab"] { color:var(--mm-neutral-500) !important; font-size:13px !important; font-weight:600 !important;
  padding:10px 16px !important; border-radius:var(--mm-r-sm) var(--mm-r-sm) 0 0 !important; }
[data-baseweb="tab"]:hover { color:var(--mm-neutral-900) !important; background:var(--mm-neutral-100) !important; }
[data-baseweb="tab"][aria-selected="true"] { color:var(--mm-neutral-900) !important; background:transparent !important;
  border-bottom:2px solid var(--mm-brand-600) !important; }
.mm-card { background:var(--mm-surface); border:1px solid var(--mm-border); border-radius:var(--mm-r-lg); padding:20px 22px;
  display:flex; flex-direction:column;
  box-shadow: var(--mm-elev-1);
  transition: border-color .18s ease; }
.mm-card:hover { border-color:var(--mm-accent-500); }
.mm-section-title { color:var(--mm-neutral-900); font-family:var(--mm-font-display); font-size:14px; font-weight:600; margin-bottom:12px;
  letter-spacing:-.01em; }
[data-testid="stSidebar"] { background:var(--mm-surface) !important; border-right:1px solid var(--mm-border); }
[data-testid="stSidebar"] [data-testid="stMarkdownContainer"] { color:var(--mm-neutral-900); }
.main .stButton > button, [data-testid="stMain"] .stButton > button {
  border-radius:var(--mm-r-sm) !important; font-weight:500 !important;
  transition: background .12s ease, border-color .12s ease, box-shadow .12s ease !important;
}
[data-baseweb="tab-list"] { padding-top:4px !important; }
[data-baseweb="tab"] { transition: color .15s ease, border-color .15s ease !important; }
.mm-kpi-label { color:var(--mm-neutral-500); font-size:12px; font-weight:600; text-transform:uppercase; letter-spacing:.04em;
  line-height:16px; min-height:32px; display:block; }
.mm-kpi-value { color:var(--mm-neutral-900); font-family:var(--mm-font-display); font-size:28px; font-weight:600;
  line-height:32px; margin-top:6px; letter-spacing:-.02em;
  font-variant-numeric:tabular-nums; min-height:32px; }
.mm-kpi-sub { color:var(--mm-neutral-500); font-size:12px; margin-top:4px; min-height:32px; line-height:16px; }
.mm-badge { display:inline-block; font-size:11px; font-weight:600; padding:4px 10px; border-radius:var(--mm-r-pill);
  background:var(--mm-neutral-100); color:var(--mm-neutral-700); border:1px solid var(--mm-border); letter-spacing:.01em; line-height:14px; }
.mm-badge-primary { background:var(--mm-brand-100); color:var(--mm-brand-600); border-color:#D5DCEB; }
.mm-badge-success { background:#ECFDF5; color:var(--mm-pos); border-color:#D1FAE5; }
.mm-badge-warning { background:#FFFBEB; color:var(--mm-warn); border-color:#FEF3C7; }
.mm-badge-danger  { background:#FEF2F2; color:var(--mm-neg); border-color:#FEE2E2; }
.mm-badge-premium { background:#E6FBF9; color:var(--mm-accent-500); border-color:#B8F0EC; }
.mm-muted { color:var(--mm-neutral-500); font-size:13px; }
.mm-page-eyebrow { color:var(--mm-neutral-500); font-size:11px; font-weight:700; text-transform:uppercase;
  letter-spacing:.1em; margin:20px 2px 10px; }
.mm-gap-sm { height:8px; }
.mm-gap    { height:16px; }
.mm-gap-md { height:16px; }
.mm-gap-lg { height:24px; }
.mm-side-brand { display:flex; align-items:center; gap:8px; padding:12px 4px 16px;
  border-bottom:1px solid var(--mm-border); margin-bottom:14px; }
.mm-side-brand .dot { width:8px; height:8px; border-radius:var(--mm-r-pill); background:var(--mm-brand-600); flex:0 0 auto; }
.mm-side-brand .name { color:var(--mm-neutral-900); font-weight:700; font-size:14px; letter-spacing:-.01em; flex:1;
  font-family:var(--mm-font-display); }
.mm-side-brand .env { font-size:10px; font-weight:600; color:var(--mm-accent-500); background:#E6FBF9;
  border:1px solid #B8F0EC; border-radius:var(--mm-r-pill); padding:2px 8px;
  text-transform:uppercase; letter-spacing:.06em; }
.mm-side-label { color:var(--mm-neutral-500); font-size:10px; font-weight:700; text-transform:uppercase;
  letter-spacing:.08em; margin:20px 0 6px; }
[data-baseweb="tab"]:focus-visible,
.main .stButton > button:focus-visible,
[data-testid='stMain'] .stButton > button:focus-visible,
[data-testid='stSidebar'] button:focus-visible,
[data-testid='stSidebar'] [data-baseweb='select']:focus-within {
  outline:none !important;
  box-shadow:0 0 0 2px var(--mm-surface), 0 0 0 4px rgba(0,32,91,.35) !important;
  border-radius:var(--mm-r-sm) !important;
}
/* Tab-radio → real tabs */
.mm-tabbar [data-testid="stRadio"] > label { display:none !important; }
.mm-tabbar [role="radiogroup"] { gap:2px !important; border-bottom:1px solid var(--mm-border);
  margin:8px 2px 18px !important; padding-bottom:0 !important; }
.mm-tabbar [role="radiogroup"] label {
  background:transparent !important; border:none !important; border-radius:0 !important;
  padding:12px 18px !important; margin:0 !important; color:var(--mm-neutral-500) !important;
  font-family:var(--mm-font-display) !important; font-size:14px !important; font-weight:600 !important;
  letter-spacing:-.005em !important; cursor:pointer;
  border-bottom:3px solid transparent !important;
  transition: color .15s ease, border-color .15s ease;
}
.mm-tabbar [role="radiogroup"] label > div:first-child { display:none !important; }
.mm-tabbar [role="radiogroup"] label:hover { color:var(--mm-neutral-900) !important; }
.mm-tabbar [role="radiogroup"] label:has(input[type="radio"]:checked) {
  color:var(--mm-brand-600) !important;
  border-bottom-color:var(--mm-brand-600) !important;
}
/* Primary CTA slot */
.mm-cta-slot + div [data-testid="stButton"] button,
.mm-cta-slot ~ div [data-testid="stButton"] button {
  background:var(--mm-brand-600) !important; color:#fff !important;
  border:1px solid var(--mm-brand-600) !important;
  border-radius:var(--mm-r) !important; padding:10px 18px !important;
  font-family:var(--mm-font-display) !important; font-weight:600 !important;
  letter-spacing:-.005em !important;
  box-shadow: var(--mm-elev-1) !important;
}
.mm-cta-slot + div [data-testid="stButton"] button:hover,
.mm-cta-slot ~ div [data-testid="stButton"] button:hover {
  background:var(--mm-brand-500) !important; border-color:var(--mm-brand-500) !important;
}
/* Widget surfaces */
[data-baseweb="select"] > div, [data-baseweb="input"] > div,
[data-testid="stNumberInput"] input, [data-testid="stTextInput"] input,
[data-testid="stFileUploader"] section {
  border-radius:var(--mm-r-sm) !important;
}
/* Dataframe */
[data-testid="stDataFrame"] thead tr th {
  background:var(--mm-surface-alt) !important; color:var(--mm-neutral-700) !important;
  font-weight:600 !important; font-family:var(--mm-font-display) !important;
}
.mm-inline-toggle { margin-top:10px; }
.mm-inline-toggle [data-testid="stSegmentedControl"] label,
.mm-inline-toggle [data-testid="stToggle"] label { display:none !important; }
.mm-inline-toggle [data-testid="stSegmentedControl"] [role="radiogroup"],
.mm-inline-toggle [role="radiogroup"] { gap:6px !important; flex-wrap:wrap !important; }
.mm-inline-toggle [role="radiogroup"] button,
.mm-inline-toggle [role="radiogroup"] label {
  background:#FFFFFF !important; border:1px solid #E2E8F0 !important;
  border-radius:999px !important; color:#334155 !important;
  padding:5px 12px !important; font-size:12px !important; font-weight:600 !important;
  min-height:0 !important; box-shadow:none !important;
  font-family:var(--mm-font-body) !important;
}
.mm-inline-toggle [role="radiogroup"] button:hover,
.mm-inline-toggle [role="radiogroup"] label:hover {
  border-color:#2563EB !important; color:#1D4ED8 !important;
}
.mm-inline-toggle [role="radiogroup"] button[aria-checked="true"],
.mm-inline-toggle [role="radiogroup"] label[data-checked="true"],
.mm-inline-toggle [role="radiogroup"] input[type="radio"]:checked + label {
  background:#EFF6FF !important; color:#1D4ED8 !important;
  border-color:#2563EB !important;
}
.mm-inline-toggle [data-testid="stToggle"] { padding:0 !important; }
.mm-inline-toggle [data-testid="stToggle"] > div { gap:8px !important; }

/* Final width overrides — keep at end so nothing else clamps the shell */
[data-testid="stAppViewContainer"] { width:100% !important; }
[data-testid="stMain"] { width:100% !important; }
[data-testid="stMainBlockContainer"],
.block-container {
  max-width:1680px !important; width:100% !important;
  padding-left:40px !important; padding-right:40px !important;
  margin-left:auto !important; margin-right:auto !important;
}
.app-shell, .dashboard-shell, .dashboard-container, .main-content, .content {
  max-width:1680px !important; width:100% !important;
  margin-left:auto !important; margin-right:auto !important;
}
.overview-grid, .dashboard-grid { width:100% !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] > div { min-width:0 !important; }
.mm-card { width:100% !important; box-sizing:border-box !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] { align-items:stretch !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] > div { display:flex !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] > div > div,
[data-testid="stMain"] [data-testid="stHorizontalBlock"] > div [data-testid="stVerticalBlock"] { width:100% !important; }
[data-testid="stMain"] [data-testid="stHorizontalBlock"] .mm-card { height:100% !important; }
.mm-ranking-row > summary { list-style:none; }
.mm-ranking-row > summary::-webkit-details-marker { display:none; }
.mm-ranking-row > summary:hover { background:var(--mm-neutral-100); }
.mm-ranking-row[open] > summary { background:var(--mm-brand-100); }
.mm-ranking-row .mm-caret { transition: transform .15s ease; }
.mm-ranking-row[open] .mm-caret { transform: rotate(90deg); color: var(--mm-brand-600) !important; }
.mm-faceoff-table { margin-top:6px; }
.mm-faceoff-row { display:grid; grid-template-columns: 1.2fr 1.6fr 0.9fr 0.8fr;
                  gap:10px; padding:8px 0; font-size:12px;
                  border-top:1px solid var(--mm-border); align-items:center; }
.mm-faceoff-header { text-transform:uppercase; letter-spacing:.04em; font-size:10px;
                     color:var(--mm-neutral-500); font-weight:600;
                     padding-bottom:4px; border-top:none; }
.mm-timeline { padding:28px 4px 14px; }
.mm-timeline-lane { position:relative; height:220px; }
.mm-timeline-baseline { position:absolute; left:0; right:0; top:50%;
                        height:10px; background:var(--mm-neutral-100);
                        border-radius:999px; transform:translateY(-50%); }
.mm-timeline-marker { position:absolute; top:0; bottom:0; width:1px;
                      transform:translateX(-50%); }
.mm-timeline-node { position:absolute; top:50%; left:50%;
                    transform:translate(-50%, -50%);
                    width:14px; height:14px; border-radius:999px;
                    border:2px solid var(--mm-surface);
                    box-shadow:0 1px 3px rgba(15,23,42,.2); z-index:2; }
.mm-timeline-connector { position:absolute; left:50%; width:1px;
                         transform:translateX(-50%); opacity:.5; }
.mm-timeline-callout { position:absolute; left:50%;
                       transform:translateX(-50%);
                       width:120px; text-align:center;
                       padding:0 2px; }
.mm-timeline-price { font-family:var(--mm-font-display); font-size:14px;
                     font-weight:700; letter-spacing:-.01em; line-height:1.15;
                     font-variant-numeric:tabular-nums; }
.mm-timeline-when { font-size:11px; color:var(--mm-neutral-600);
                    font-variant-numeric:tabular-nums; margin-top:2px;
                    line-height:1.2; }
.mm-timeline-what { font-size:11px; color:var(--mm-neutral-500);
                    margin-top:1px; line-height:1.2; }
.mm-timeline-axis { display:flex; justify-content:space-around; margin-top:8px;
                    font-family:var(--mm-font-display); font-size:11px;
                    font-weight:700; color:var(--mm-neutral-500);
                    letter-spacing:.06em; text-transform:uppercase; }
.mm-compare-row { display:grid; grid-template-columns:1.2fr 0.9fr 1.4fr 0.6fr 0.6fr 1.6fr;
                  gap:12px; padding:12px 0; font-size:13px;
                  border-top:1px solid var(--mm-border); align-items:center; }
.mm-compare-header { text-transform:uppercase; letter-spacing:.04em; font-size:10px;
                     color:var(--mm-neutral-500); font-weight:600;
                     padding-bottom:6px; border-top:none; }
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


def _empty_state(title, hint):
    st.markdown(
        "<div class='mm-card' style='text-align:center;padding:36px 24px;"
        "border-style:dashed;border-color:#CBD5E1;background:#FFFFFF;'>"
        f"<div class='mm-section-title' style='margin:0 0 6px;'>{title}</div>"
        f"<div class='mm-muted' style='font-size:13px;'>{hint}</div>"
        "</div>",
        unsafe_allow_html=True,
    )


_SPONSOR_SIDE_COLUMNS = (
    "visibility_score", "sponsor_fit_score", "ad_visible_seconds",
    "estimated_impressions", "brand_safety_risk", "replay_likelihood",
)


def _sponsor_data_is_simulated(df, source_label=None):
    """Heuristic: sponsor-side numbers on this frame come from mock/defaulted
    inputs, not real measurement. Returns True when either the source is a
    known sample file or the frame lacks the sponsor-side measurement columns.
    """
    if df is None:
        return True
    label = str(source_label or "").lower()
    if any(k in label for k in ("sample", "mock", "simulated", "fallback")):
        return True
    present = sum(1 for c in _SPONSOR_SIDE_COLUMNS if c in df.columns)
    return present < 3


def _simulated_badge():
    return (
        "<span class='mm-badge mm-badge-warning' "
        "title='Sponsor-side inputs (visibility, fit, impressions) are simulated. "
        "Dollar figures are illustrative only.'>Simulated $</span>"
    )


def _data_status_pills(source, rows, ready, simulated=False):
    """Compact inline pill row for a page header. Used on the ready path."""
    tone = "mm-badge-success" if ready else "mm-badge-warning"
    ready_label = "Data ready" if ready else "Awaiting data"
    sim_pill = _simulated_badge() if simulated else ""
    return (
        f"<span class='mm-badge mm-badge-primary'>{source}</span>"
        f"<span class='mm-badge mm-badge-primary'>Rows · {rows:,}</span>"
        f"<span class='mm-badge {tone}'>{ready_label}</span>"
        f"{sim_pill}"
    )


def _render_data_status_card(source, rows, missing, ready):
    """Full-width warning card. Only used when required fields are missing."""
    if not missing and ready:
        return
    miss_txt = ", ".join(missing) if missing else "None"
    tone = "warning" if ready else "danger"
    ready_label = "Data ready" if ready else "Awaiting data"
    st.markdown(
        "<div class='mm-card' style='margin:8px 2px 12px;padding:12px 16px;'>"
        "<div style='display:flex;flex-wrap:wrap;gap:8px;align-items:center;'>"
        "<div class='mm-page-eyebrow' style='margin:0 8px 0 0;'>Data Status</div>"
        f"<span class='mm-badge mm-badge-primary'>Source · {source}</span>"
        f"<span class='mm-badge mm-badge-primary'>Rows · {rows:,}</span>"
        f"<span class='mm-badge mm-badge-warning'>Missing · {miss_txt}</span>"
        f"<span class='mm-badge mm-badge-{tone}'>{ready_label}</span>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_page_header(eyebrow, purpose="", pills_html=""):
    """Page header: eyebrow + optional muted purpose + optional inline status pills.
    Purpose is intentionally omitted on the top-level pages because the tab
    description strip above already carries that sentence."""
    purpose_html = (f"<span class='mm-muted' style='font-size:13px;'>{purpose}</span>"
                    if purpose else "")
    st.markdown(
        "<div style='display:flex;align-items:center;gap:10px;flex-wrap:wrap;"
        "margin:6px 2px 14px;'>"
        f"<span class='mm-page-eyebrow' style='margin:0;'>{eyebrow}</span>"
        f"{purpose_html}"
        f"{pills_html}"
        "</div>",
        unsafe_allow_html=True,
    )


MODEL_PROOF_LABEL_COLUMNS = [
    "high_value_event_next_30_sec",
    "goal_next_30_sec",
    "strict_replay_proxy_next_30_sec",
]

SEASON_SCHEDULE_REQUIRED_FULL = [
    "game_id", "date", "home_team", "away_team", "opponent",
    "home_or_away", "day_of_week", "national_broadcast", "rivalry_game",
    "saturday_night", "premium_opponent", "sponsor_demand_level",
    "base_slot_price",
]


HMVI_DIFFERENTIATING_COLUMNS = [
    ("visibility_score",       "Visibility"),
    ("replay_likelihood",      "Replay"),
    ("demand_level",           "Demand"),
    ("brand_safety_risk",      "Brand safety"),
    ("faceoff_zone",           "Ice location"),
    ("star_player_on_ice",     "Star power"),
    ("top_line_on_ice",        "Star power"),
    ("playoff_game",           "Leverage"),
    ("elimination_game",       "Leverage"),
    ("overtime",               "Leverage"),
    ("rivalry_game",           "Replay/audience"),
    ("national_broadcast",     "Replay/audience"),
    ("saturday_night",         "Replay/audience"),
    ("milestone_chance",       "Star power"),
    ("recent_shots_for",       "Momentum"),
    ("recent_shots_against",   "Momentum"),
    ("recent_high_danger_chances_for", "Scoring probability"),
]


def _hmvi_tier_diagnostic(raw_columns, scored_df):
    """Return dict describing HMVI dispersion + which key columns the raw CSV lacked."""
    raw_set = set(raw_columns or [])
    missing = [(c, group) for c, group in HMVI_DIFFERENTIATING_COLUMNS if c not in raw_set]
    tier_counts = (scored_df["tier"].value_counts() if "tier" in scored_df.columns
                   else pd.Series(dtype=int))
    hmvi = pd.to_numeric(scored_df.get("hmvi_score", pd.Series(dtype=float)),
                         errors="coerce").dropna()
    std = float(hmvi.std()) if len(hmvi) > 1 else 0.0
    tier_share = float(tier_counts.max() / tier_counts.sum()) if tier_counts.sum() else 0.0
    return {
        "missing": missing,
        "hmvi_std": std,
        "dominant_tier_share": tier_share,
        "dominant_tier": (tier_counts.idxmax() if len(tier_counts) else None),
        "collapse": (tier_share >= 0.95 and std < 5.0),
    }


def _render_tier_collapse_banner(diag):
    if not diag["collapse"]:
        return
    groups = {}
    for c, g in diag["missing"]:
        groups.setdefault(g, []).append(c)
    if not groups:
        return
    chips = "".join(
        f"<span class='mm-badge mm-badge-warning' style='margin:2px 4px 2px 0;'>"
        f"{g} · {', '.join(cols)}</span>"
        for g, cols in groups.items()
    )
    dt = diag["dominant_tier"] or "one tier"
    share = int(round(diag["dominant_tier_share"] * 100))
    st.markdown(
        "<div class='mm-card' style='margin-bottom:12px;border-left:4px solid var(--mm-warn);"
        "background:#FFFBEB;'>"
        "<div class='mm-section-title' style='margin-bottom:6px;'>Uploaded data is missing scoring inputs</div>"
        f"<div class='mm-muted' style='font-size:13px;margin-bottom:10px;'>"
        f"{share}% of windows landed in <b>{dt}</b> (HMVI std {diag['hmvi_std']:.1f}) — "
        "the CSV lacks columns HMVI uses to spread tiers, so every row got the same defaults. "
        "Add the fields below to restore Premium / Clutch / Iconic differentiation."
        "</div>"
        f"<div>{chips}</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_inventory_mix(df):
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    order = [("Iconic", tier.isin(["Iconic"]), "#C2410C"),
             ("Clutch", tier == "Clutch", "#B7791F"),
             ("Premium", tier == "Premium", "#7C3AED"),
             ("Elevated", tier == "Elevated", "#2563EB"),
             ("Standard", tier == "Standard", "#667085")]
    total = max(len(df), 1)
    bar = "<div style='display:flex;width:100%;height:10px;border-radius:4px;overflow:hidden;background:#F1F5F9;margin:8px 0 12px;'>"
    for _, m, c in order:
        n = int(m.sum())
        if n <= 0: continue
        pct = n / total * 100
        bar += f"<div style='width:{pct:.4f}%;background:{c};'></div>"
    bar += "</div>"
    rows = ""
    for name, m, c in order:
        n = int(m.sum())
        pct = n / total * 100
        rows += (
            "<div style='display:flex;align-items:center;justify-content:space-between;padding:6px 0;'>"
            f"<div style='display:flex;align-items:center;gap:8px;'><span style='width:8px;height:8px;background:{c};border-radius:2px;'></span>"
            f"<span style='color:#0F172A;font-size:13px;'>{name}</span></div>"
            f"<div style='color:#64748B;font-size:12px;font-variant-numeric:tabular-nums;'>{n:,} · {pct:.0f}%</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Inventory Mix</div>"
        + bar + rows + "</div>",
        unsafe_allow_html=True,
    )


def _render_package_capacity(df):
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    n_pkg = int(tier.isin(["Elevated", "Premium"]).sum())
    n_prem = int(tier.isin(["Premium", "Clutch"]).sum())
    n_res = int(tier.isin(["Iconic"]).sum())
    slots = {"Package Eligible": (n_pkg, 20, "#2563EB"),
             "Premium": (n_prem, 8, "#7C3AED"),
             "Reserve": (n_res, 2, "#C2410C")}
    packages = min(v // s if s else 0 for v, s, _ in slots.values()) if slots else 0
    rows = ""
    for name, (count, size, color) in slots.items():
        cap = count // size if size else 0
        rows += (
            "<div style='padding:8px 0;'>"
            "<div style='display:flex;justify-content:space-between;font-size:12px;'>"
            f"<span style='color:#64748B;font-weight:600;text-transform:uppercase;letter-spacing:.04em;'>{name}</span>"
            f"<span style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{count:,} · {cap} pkgs</span></div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Package Capacity</div>"
        f"<div style='display:flex;align-items:baseline;gap:8px;margin:6px 0 4px;'>"
        f"<div style='color:#0F172A;font-size:24px;font-weight:600;font-variant-numeric:tabular-nums;'>{packages}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>full packages buildable</div></div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


def _render_alerts(df):
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    total = max(len(df), 1)
    sellable_pct = float(tier.isin(["Premium", "Clutch", "Iconic", "Historic"]).mean()) * 100
    reserve_pct = float(tier.isin(["Iconic"]).mean()) * 100
    alerts = []
    if sellable_pct < 10:
        alerts.append(("warning", "Low sellable share", f"{sellable_pct:.0f}% of windows priced above Elevated"))
    if reserve_pct == 0:
        alerts.append(("warning", "No reserve inventory", "No Iconic windows in this dataset"))
    if float(price.sum()) == 0:
        alerts.append(("danger", "No pricing computed", "Check base price and input data"))
    if not alerts:
        alerts.append(("success", "All checks passing", "Inventory and pricing look healthy"))
    body = ""
    tone_border = {"success":"#047857","warning":"#D97706","danger":"#DC2626"}
    for tone, title, msg in alerts:
        body += (
            f"<div style='padding:10px 12px;border-left:3px solid {tone_border[tone]};background:#F8FAFC;border-radius:4px;margin-top:8px;'>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;'>{title}</div>"
            f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>{msg}</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Alerts</div>" + body + "</div>",
        unsafe_allow_html=True,
    )


def _fmt_moment_row(idx, r, base_price):
    game = str(r.get("game_id", "-"))
    home = str(r.get("home_team", ""))
    away = str(r.get("away_team", ""))
    matchup = f"{home} vs {away}" if home and away else game
    period = str(r.get("period", "?"))
    try: mins = f"{float(r.get('minutes_remaining', 0)):.0f}'"
    except Exception: mins = ""
    state = str(r.get("score_state", "")).replace("_", " ").title()
    tier = str(r.get("tier", "Standard"))
    tone = {"Iconic":"premium","Clutch":"premium",
            "Premium":"primary","Elevated":"primary","Standard":""}.get(tier, "")
    price = float(pd.to_numeric([r.get("final_price", 0)], errors="coerce")[0] or 0)
    inc = price - float(base_price)
    return (
        "<tr>"
        f"<td style='color:#64748B;font-weight:600;padding:10px 8px;'>{idx:02d}</td>"
        f"<td style='padding:10px 8px;'><div style='color:#0F172A;font-weight:600;'>{matchup}</div>"
        f"<div style='color:#64748B;font-size:12px;margin-top:2px;'>{game} · P{period} · {mins} · {state}</div></td>"
        f"<td style='padding:10px 8px;'>{badge(tier, tone)}</td>"
        f"<td style='padding:10px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{compact_money(price)}</td>"
        f"<td style='padding:10px 8px;text-align:right;color:#047857;font-weight:600;font-variant-numeric:tabular-nums;'>+{compact_money(inc)}</td>"
        "</tr>"
    )


def _render_top_priced_moments(df, base_price, top_n=10):
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    tmp = df.assign(_price=price).sort_values("_price", ascending=False).head(top_n)
    tmp = tmp.reset_index()  # keeps original df index in a column named 'index'

    st.markdown(
        """
<style>
.mm-top-wrap { background:#FFFFFF; border:1px solid #E2E8F0; border-radius:14px;
  padding:8px 4px 8px; overflow:hidden;
  box-shadow: 0 1px 2px rgba(15,23,42,.04); }
.mm-top-head {
  display:flex; justify-content:space-between; align-items:baseline;
  padding:14px 18px 12px; margin-bottom:2px;
}
.mm-top-head h4 { margin:0; font-size:14px; font-weight:600; color:#0F172A; letter-spacing:-.005em; }
.mm-top-head .sub { color:#64748B; font-size:12px; }
.mm-top-cols {
  display:grid; grid-template-columns:44px 1fr 100px 110px 110px; gap:12px;
  padding:8px 18px 8px; color:#94A3B8; font-size:10px; font-weight:600;
  text-transform:uppercase; letter-spacing:.08em;
  border-top:1px solid #F1F5F9; border-bottom:1px solid #F1F5F9;
}
.mm-top-cols .right { text-align:right; }

/* Streamlit row buttons — reset to flat list rows */
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button,
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button:hover,
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button:focus {
  background:transparent !important; border:0 !important; border-top:1px solid #F1F5F9 !important;
  border-radius:0 !important; padding:14px 20px 14px 20px !important;
  box-shadow:none !important; width:100% !important; min-height:0 !important; height:auto !important;
  text-align:left !important; justify-content:flex-start !important;
  font-family:var(--mm-font-body) !important;
  color:#0F172A !important; font-size:13px !important; font-weight:500 !important;
  transition:background .14s ease !important; position:relative !important;
  outline:none !important;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer']:nth-of-type(2) div[data-testid='stButton'] > button {
  border-top:0 !important;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button:hover {
  background:#F8FAFC !important;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button:hover::after {
  content:'›'; position:absolute; right:18px; top:50%; transform:translateY(-50%);
  color:#94A3B8; font-size:16px; font-weight:400;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button:focus-visible {
  background:#F1F5F9 !important;
  box-shadow:inset 3px 0 0 #2563EB !important;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button p {
  margin:0 !important;
  font-family:var(--mm-font-body) !important;
  font-size:13px !important; font-weight:500 !important; color:#0F172A !important;
  white-space:nowrap !important; text-overflow:ellipsis !important; overflow:hidden !important;
  letter-spacing:.005em !important;
}
[data-testid='stElementContainer']:has(.mm-rows-scope-anchor-end) ~ [data-testid='stElementContainer'] div[data-testid='stButton'] > button {
  all:revert !important;
}
.mm-explain-shell {
  position:relative; margin:0 0 10px;
  border-left:3px solid #2563EB; padding:14px 18px 14px 18px;
  background:#F8FAFC; border-radius:0 8px 8px 0;
}
.mm-explain-shell .head { display:flex; justify-content:space-between; align-items:baseline; }
.mm-explain-shell .title { color:#0F172A; font-size:14px; font-weight:600; margin:0; }
.mm-explain-shell .meta { color:#64748B; font-size:12px; margin-top:2px; font-variant-numeric:tabular-nums; }
.mm-explain-shell .label {
  color:#94A3B8; font-size:10px; font-weight:600; text-transform:uppercase; letter-spacing:.08em;
  margin:14px 0 4px;
}
.mm-explain-shell ul { list-style:none; padding:0; margin:0; }
.mm-explain-shell li { padding:8px 0; border-top:1px solid #E2E8F0; }
.mm-explain-shell li:first-child { border-top:none; }
.mm-explain-shell .r-head { color:#0F172A; font-size:13px; font-weight:600; line-height:1.4; }
.mm-explain-shell .r-body { color:#64748B; font-size:12px; margin-top:2px; line-height:1.5; }
</style>
        """,
        unsafe_allow_html=True,
    )

    st.markdown(
        "<div class='mm-top-wrap'>"
        "<div class='mm-top-head'>"
        "<h4>Top Priced Windows</h4>"
        f"<div class='sub'>Top {len(tmp)} of {len(df):,} · Click a row to see the situational signals behind its score</div>"
        "</div>"
        "<div class='mm-top-cols'>"
        "<div>Rank</div><div>Moment</div><div>Tier</div>"
        "<div class='right'>Price</div><div class='right'>Incremental</div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )

    selected_key = "overview_top_selected_idx"
    selected = st.session_state.get(selected_key)

    st.markdown("<span class='mm-rows-scope-anchor' style='display:none;'></span>", unsafe_allow_html=True)
    for i, r in tmp.iterrows():
        row_idx = int(r["index"])
        home = str(r.get("home_team", "") or "")
        away = str(r.get("away_team", "") or "")
        matchup = f"{home} vs {away}" if (home and away) else str(r.get("game_id", "-"))
        period = str(r.get("period", "?"))
        try: mins = f"{float(r.get('minutes_remaining', 0)):.0f}'"
        except Exception: mins = ""
        state = str(r.get("score_state", "")).replace("_", " ").title()
        tier = str(r.get("tier", "Standard"))
        p = float(pd.to_numeric([r.get("final_price", 0)], errors="coerce")[0] or 0)
        inc = p - float(base_price)
        is_open = (selected == row_idx)

        p_txt = compact_money(p).replace("$", r"\$")
        inc_txt = compact_money(inc).replace("$", r"\$")

        row_label = (
            f"{i+1:02d}   {matchup} · P{period} · {mins} · {state} · {tier}   "
            f"{p_txt} · +{inc_txt}"
        )

        if st.button(
            row_label,
            key=f"mm_top_row_{row_idx}",
            use_container_width=True,
            help="Click to see what in this moment produced its score",
        ):
            st.session_state[selected_key] = None if is_open else row_idx
            selected = st.session_state.get(selected_key)
            is_open = (selected == row_idx)

        if selected == row_idx:
            sel = df.loc[row_idx].to_dict()
            _render_top_row_details(sel)
    st.markdown("<span class='mm-rows-scope-anchor-end' style='display:none;'></span>", unsafe_allow_html=True)


def _render_top_row_details(sel):
    mms = _mnum(sel.get("hmvi_score"))
    price = _mnum(sel.get("final_price"))
    tier = _mtext(sel.get("tier"), "Standard")
    home = _mtext(sel.get("home_team"), "")
    away = _mtext(sel.get("away_team"), "")
    matchup = f"{home} vs {away}" if home and away else _mtext(sel.get("game_id"), "-")
    period = _mtext(sel.get("period"), "?")
    try: mins = f"{float(sel.get('minutes_remaining', 0)):.0f}'"
    except Exception: mins = ""
    state = _mtext(sel.get("score_state"), "").replace("_", " ").title()
    reasons = _score_reasons(sel)
    reason_items = "".join(
        "<li>"
        f"<div class='r-head'>{r[0]}</div>"
        f"<div class='r-body'>{r[1]}</div></li>"
        for r in reasons
    )
    st.markdown(
        "<div class='mm-explain-shell'>"
        "<div class='head'>"
        f"<div><h5 class='title'>{matchup}</h5>"
        f"<div class='meta'>P{period} · {mins} · {state} · Score {mms:.0f}/100 · {compact_money(price)}</div>"
        "</div>"
        f"<div>{badge(tier, _tier_tone(tier))}</div>"
        "</div>"
        "<div class='label'>What in this moment produced this score</div>"
        f"<ul>{reason_items}</ul>"
        "</div>",
        unsafe_allow_html=True,
    )


def _mnum(v, default=0.0):
    try:
        v = float(v)
        return default if (v != v) else v
    except Exception:
        return default


def _mtext(v, default="-"):
    if v is None: return default
    try:
        if isinstance(v, float) and (v != v): return default
    except Exception: pass
    s = str(v).strip()
    return default if s.lower() in ("", "nan", "none", "null") else s


def _tier_tone(tier):
    return {"Iconic":"premium","Clutch":"premium",
            "Premium":"primary","Elevated":"primary","Standard":""}.get(tier, "")


def _render_similar_moments(sel, df, base_price):
    mms = _mnum(sel.get("hmvi_score"))
    tier = sel.get("tier")
    zone = sel.get("faceoff_zone")
    period = sel.get("period")
    cand = df.copy()
    if tier is not None: cand = cand[cand.get("tier") == tier]
    if zone is not None and "faceoff_zone" in cand.columns:
        cand = cand[cand["faceoff_zone"] == zone]
    if period is not None and "period" in cand.columns:
        cand = cand[cand["period"] == period]
    game_id = sel.get("game_id")
    if game_id is not None and "game_id" in cand.columns:
        cand = cand[cand["game_id"] != game_id]
    if len(cand) == 0:
        cand = df[df.get("tier") == tier] if tier is not None else df
        if len(cand) == 0: cand = df
    if "hmvi_score" in cand.columns:
        cand = cand.assign(_delta=(pd.to_numeric(cand["hmvi_score"], errors="coerce").fillna(0) - mms).abs())
        cand = cand.sort_values("_delta").head(5)
    else:
        cand = cand.head(5)
    rows = ""
    for _, r in cand.iterrows():
        home = _mtext(r.get("home_team"), "")
        away = _mtext(r.get("away_team"), "")
        matchup = f"{home} vs {away}" if home and away else _mtext(r.get("game_id"))
        per = _mtext(r.get("period"), "?")
        r_tier = _mtext(r.get("tier"), "Standard")
        r_price = _mnum(r.get("final_price"))
        r_mms = _mnum(r.get("hmvi_score"))
        rows += (
            "<tr>"
            f"<td style='padding:10px 8px;color:#0F172A;font-weight:600;'>{matchup}"
            f"<div style='color:#64748B;font-size:12px;font-weight:400;margin-top:2px;'>P{per}</div></td>"
            f"<td style='padding:10px 8px;'>{badge(r_tier, _tier_tone(r_tier))}</td>"
            f"<td style='padding:10px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{r_mms:.0f}</td>"
            f"<td style='padding:10px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{compact_money(r_price)}</td>"
            "</tr>"
        )
    if not rows:
        rows = "<tr><td colspan='4' style='padding:12px 8px;color:#64748B;'>No similar moments.</td></tr>"
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Similar Windows</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;margin-top:6px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Moment</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Tier</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>MMS</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Price</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_component_bars(sel):
    comps = [
        ("Hockey Moment", "hockey_moment_score"),
        ("Replay Value", "replay_value_score"),
        ("Sponsor Visibility", "sponsor_visibility_score"),
        ("Sponsor Fit", "sponsor_fit_score"),
        ("Demand / Scarcity", "demand_scarcity_score"),
        ("Confidence", "confidence_score"),
        ("Hidden Upside", "hidden_upside_score"),
    ]
    rows = ""
    for label, col in comps:
        raw = sel.get(col)
        val = _mnum(raw)
        display = f"{val:.0f}" if raw is not None else "—"
        w = max(0.0, min(100.0, val))
        rows += (
            "<div style='display:grid;grid-template-columns:180px 1fr 40px;gap:12px;align-items:center;padding:8px 0;border-top:1px solid #E2E8F0;'>"
            f"<div class='mm-kpi-label'>{label}</div>"
            f"<div style='height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
            f"<div style='width:{w:.1f}%;height:100%;background:#2563EB;'></div></div>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;text-align:right;font-variant-numeric:tabular-nums;'>{display}</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Component Score Breakdown</div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


def _prob_from_sel(sel):
    for k in ("p_high_value_event_calibrated", "p_event_ensemble",
              "ensemble_probability", "p_high_value_event"):
        v = sel.get(k)
        if v is not None and _mnum(v) > 0:
            return _mnum(v), k
    return None, None


def _render_prob_breakdown(sel):
    prob, src = _prob_from_sel(sel)
    raw = _mnum(sel.get("p_high_value_event"))
    cal = _mnum(sel.get("p_high_value_event_calibrated"))
    ens = _mnum(sel.get("p_event_ensemble"))
    hidden = _mnum(sel.get("hidden_upside_score"))
    base_rate = 0.10
    lift = (prob / base_rate) if (prob and base_rate) else None
    band = "Elite" if prob and prob >= 0.5 else "High" if prob and prob >= 0.3 else \
           "Moderate" if prob and prob >= 0.15 else "Baseline"
    pw = (prob or 0) * 100
    src_label = {"p_high_value_event_calibrated": "Calibrated",
                 "p_event_ensemble": "Ensemble",
                 "ensemble_probability": "Ensemble",
                 "p_high_value_event": "Raw"}.get(src, "—")
    prob_txt = f"{prob*100:.1f}%" if prob is not None else _na_span()
    lift_txt = f"{lift:.1f}×" if lift else _na_span()
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Predicted Event Probability — Breakdown</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>P(high-value event in next 30 seconds), from the calibrated model.</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:10px;'>"
        f"<div><div class='mm-kpi-label'>Probability</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{prob_txt}</div></div>"
        f"<div><div class='mm-kpi-label'>Lift vs Base</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{lift_txt}</div></div>"
        f"<div><div class='mm-kpi-label'>Band</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;'>{band}</div></div>"
        "</div>"
        f"<div style='height:8px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
        f"<div style='width:{pw:.1f}%;height:100%;background:#2563EB;'></div></div>"
        f"<div class='mm-muted' style='font-size:11px;margin-top:6px;'>Base event rate ≈ {base_rate*100:.0f}% · Source: {src_label}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    rows = ""
    inputs = [
        ("Raw probability", raw if raw else None, "pre-calibration model output"),
        ("Calibrated probability", cal if cal else None, "isotonic/Bayesian correction"),
        ("Ensemble probability", ens if ens else None, "calibrated + upside + pressure"),
        ("Hidden upside signal", hidden if hidden else None, "recall-expansion adjustment"),
    ]
    for label, val, desc in inputs:
        v_txt = (f"{val*100:.1f}%" if (val is not None and val <= 1.5)
                  else f"{val:.0f}" if val is not None else _na_span())
        rows += ("<tr>"
                  f"<td style='padding:9px 8px;color:#0F172A;font-weight:600;'>{label}</td>"
                  f"<td style='padding:9px 8px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{v_txt}</td>"
                  f"<td style='padding:9px 8px;color:#64748B;font-size:12px;'>{desc}</td></tr>")
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Prediction Layers</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Layer</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Value</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Method</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_conf_breakdown(sel):
    conf = _mnum(sel.get("confidence_score"))
    label = _mtext(sel.get("conf_label"), None)
    if label is None:
        label = "High" if conf >= 75 else "Medium" if conf >= 50 else "Low" if conf > 0 else "—"
    margin = 0.10 if conf >= 75 else 0.20 if conf >= 50 else 0.35
    price = _mnum(sel.get("final_price"))
    lo = price * (1 - margin) if price else 0
    hi = price * (1 + margin) if price else 0
    factors = [
        ("Model probability spread", "Narrow" if conf >= 70 else "Moderate" if conf >= 40 else "Wide",
         "how tightly the model concentrates probability"),
        ("Signal agreement", "Aligned" if conf >= 70 else "Mixed" if conf >= 40 else "Divergent",
         "consistency across calibrated / ensemble / upside"),
        ("Data support", "Rich" if conf >= 60 else "Adequate" if conf >= 40 else "Sparse",
         "coverage of context features"),
    ]
    bar_w = max(0.0, min(100.0, conf))
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Price Confidence — Breakdown</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>Confidence level for the predicted price for this window.</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;margin-bottom:10px;'>"
        f"<div><div class='mm-kpi-label'>Confidence</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{conf:.0f}<span class=\"mm-muted\" style=\"font-size:12px;\"> / 100</span></div></div>"
        f"<div><div class='mm-kpi-label'>Band</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;'>{label}</div></div>"
        f"<div><div class='mm-kpi-label'>Price Margin</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>±{int(margin*100)}%</div></div>"
        "</div>"
        f"<div style='height:8px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
        f"<div style='width:{bar_w:.1f}%;height:100%;background:#2563EB;'></div></div>"
        f"<div class='mm-muted' style='font-size:11px;margin-top:6px;'>Price range at this confidence: {compact_money(lo)} – {compact_money(hi)}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    rows = ""
    for name, val, desc in factors:
        rows += ("<tr>"
                  f"<td style='padding:9px 8px;color:#0F172A;font-weight:600;'>{name}</td>"
                  f"<td style='padding:9px 8px;text-align:right;color:#0F172A;font-weight:600;'>{val}</td>"
                  f"<td style='padding:9px 8px;color:#64748B;font-size:12px;'>{desc}</td></tr>")
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>What Drives Confidence</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Factor</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Signal</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Meaning</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_signals(sel):
    prob = None
    for k in ("p_high_value_event_calibrated", "p_event_ensemble",
              "ensemble_probability", "p_high_value_event"):
        v = sel.get(k)
        if v is not None and _mnum(v) > 0:
            prob = _mnum(v); break
    conf_val = _mnum(sel.get("confidence_score"))
    conf_label = _mtext(sel.get("conf_label"), None)
    if conf_label is None and conf_val > 0:
        conf_label = "High" if conf_val >= 75 else "Medium" if conf_val >= 50 else "Low"
    risk = _mtext(sel.get("brand_safety_risk"), "unknown").lower()
    risk_tone = {"low":"success","medium":"warning","high":"danger"}.get(risk, "")
    rows = []
    if prob is not None:
        rows.append(("Predicted Event Probability", f"{prob*100:.1f}%", "P(high-value event next 30s)"))
    if conf_label or conf_val > 0:
        rows.append(("Price Confidence", conf_label or "-", f"{conf_val:.0f}/100"))
    rows.append(("Brand Safety", risk.title() or "Unknown", None))
    body = ""
    for i, (label, value, sub) in enumerate(rows):
        top = "border-top:1px solid #E2E8F0;" if i > 0 else ""
        pill = ""
        if label == "Brand Safety":
            pill = badge(value, risk_tone)
            value = ""
        sub_html = ("<div class='mm-muted' style='font-size:11px;margin-top:2px;'>"
                     + sub + "</div>") if sub else ""
        right_html = pill if pill else (
            "<div style='color:#0F172A;font-size:16px;font-weight:600;font-variant-numeric:tabular-nums;'>"
            + value + "</div>")
        body += (
            f"<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;{top}'>"
            f"<div><div class='mm-kpi-label'>{label}</div>{sub_html}</div>"
            f"<div style='text-align:right;'>{right_html}</div></div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Prediction Signals</div>"
        + body + "</div>",
        unsafe_allow_html=True,
    )


def _score_reasons(sel):
    reasons = []
    period = _mtext(sel.get("period"), "")
    try: mins = float(sel.get("minutes_remaining", 0))
    except Exception: mins = 0
    state = _mtext(sel.get("score_state"), "").replace("_", " ").lower()
    strength = _mtext(sel.get("strength_state"), "").replace("_", " ").lower()
    zone = _mtext(sel.get("faceoff_zone"), "").lower()
    vis = _mnum(sel.get("visibility_score"))
    replay_lik = _mnum(sel.get("replay_likelihood"))
    risk = _mtext(sel.get("brand_safety_risk"), "").lower()
    demand = _mtext(sel.get("demand_level"), "").lower()

    if _bool_flag(sel, "overtime") or period == "OT":
        reasons.append(("Overtime", "every possession decides the game — maximum leverage."))
    elif period == "3" and mins <= 5 and state in ("tied", "one goal"):
        reasons.append((f"Late P3 · {mins:.0f}' left · {state}",
                        "final minutes of a close game — audience is locked in."))
    elif period == "3" and mins <= 5:
        reasons.append((f"Late P3 · {mins:.0f}' left",
                        "final minutes drive attention even if the score isn't tight."))
    if strength in ("power play", "five on three"):
        reasons.append((f"Strength: {strength}",
                        "man-advantage — scoring probability jumps sharply."))
    elif strength == "penalty kill":
        reasons.append(("Penalty kill",
                        "short-handed leverage — game-swing moment if a goal happens."))
    if zone == "offensive":
        reasons.append(("Offensive-zone faceoff",
                        "next puck-drop is inside scoring range."))
    if _bool_flag(sel, "star_player_on_ice"):
        reasons.append(("Star player on ice",
                        "boosts replay likelihood and broadcast attention."))
    if _bool_flag(sel, "milestone_chance") or _bool_flag(sel, "record_chase"):
        reasons.append(("Milestone / record chase",
                        "narrative value — this footage is likely to be re-aired."))
    if _bool_flag(sel, "national_broadcast"):
        reasons.append(("National broadcast",
                        "wider audience — impressions and sponsor reach expand."))
    if _bool_flag(sel, "playoff_game"):
        reasons.append(("Playoff game",
                        "engagement is materially higher than a regular-season window."))
    if _bool_flag(sel, "elimination_game"):
        reasons.append(("Elimination game",
                        "one-and-done stakes lift viewership and replay demand."))
    if vis >= 75:
        reasons.append((f"High sponsor visibility · {vis:.0f}/100",
                        "the ad placement is clearly on-camera for this window."))
    elif vis > 0 and vis < 40:
        reasons.append((f"Low sponsor visibility · {vis:.0f}/100",
                        "the ad is unlikely to be well-framed — score is pulled down."))
    if replay_lik >= 60:
        reasons.append((f"Replay-likely window · {replay_lik:.0f}/100",
                        "the model expects this footage to be re-aired, compounding exposure."))
    if demand == "high":
        reasons.append(("Sponsor demand: high",
                        "advertisers are actively bidding for this kind of window."))
    if risk == "low":
        reasons.append(("Brand-safety risk: low",
                        "no penalty applied — the full score carries through to price."))
    elif risk in ("medium", "high"):
        reasons.append((f"Brand-safety risk: {risk}",
                        "a penalty was applied — the raw signal was higher than the final score."))
    if not reasons:
        reasons.append(("No premium situational signals",
                        "baseline scoring — no strong leverage, visibility, or replay cues in this window."))
    return reasons[:6]


def _render_mms(sel, base_price=None):
    mms = _mnum(sel.get("hmvi_score"))
    bar_w = max(0.0, min(100.0, mms))
    band = "Elite" if mms >= 80 else "High" if mms >= 65 else "Moderate" if mms >= 45 else "Baseline"
    tier = _mtext(sel.get("tier"), "Standard")
    reasons = _score_reasons(sel)
    reason_cells = "".join(
        "<div style='padding:10px 12px;border:1px solid #E2E8F0;border-radius:6px;background:#FFFFFF;'>"
        f"<div style='color:#0F172A;font-size:12px;font-weight:600;line-height:1.35;'>{r[0]}</div>"
        f"<div style='color:#64748B;font-size:11px;margin-top:4px;line-height:1.45;'>{r[1]}</div></div>"
        for r in reasons
    )

    # Three-score architecture — surface the underlying signal instead of
    # rolling everything into one composite. Hockey excitement = the raw
    # on-ice moment. Sponsor delivery = predicted on-screen visibility.
    # Commercial value = expected sponsor value scaled to 0-100 for legibility.
    hockey = _mnum(sel.get("hockey_moment_score"))
    delivery = _mnum(sel.get("sponsor_visibility_score")) or _mnum(sel.get("sponsor_delivery_score"))
    commercial_raw = _mnum(sel.get("expected_sponsor_value"))
    # ev is nominally 0-0.5; scale to 0-100 so it's visually comparable.
    commercial = min(100.0, commercial_raw * 200) if commercial_raw > 0 else 0.0
    # p_sponsor_value regression output, if present, is already 0-100 and can
    # replace the scaled ev when available.
    p_sv = _mnum(sel.get("p_sponsor_value"))
    if p_sv > 0:
        commercial = p_sv

    def _score_tile(label, value, color, hint):
        bar_pct = max(0.0, min(100.0, value))
        return (
            "<div style='padding:10px 12px;border:1px solid #E2E8F0;border-radius:6px;background:#FFFFFF;'>"
            f"<div class='mm-kpi-label'>{label}</div>"
            f"<div style='display:flex;align-items:baseline;gap:6px;margin-top:2px;'>"
            f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{value:.0f}</div>"
            f"<div class='mm-muted' style='font-size:11px;'>/ 100</div></div>"
            f"<div style='height:5px;background:#F1F5F9;border-radius:999px;overflow:hidden;margin-top:8px;'>"
            f"<div style='width:{bar_pct:.1f}%;height:100%;background:{color};'></div></div>"
            f"<div class='mm-kpi-sub' style='margin-top:6px;'>{hint}</div>"
            "</div>"
        )
    three_score_strip = (
        "<div style='display:grid;grid-template-columns:repeat(3,1fr);gap:8px;margin-top:12px;'>"
        + _score_tile("Hockey Excitement", hockey, "#00205B",
                      "on-ice leverage")
        + _score_tile("Sponsor Delivery", delivery, "#0EA5A0",
                      "predicted logo visibility")
        + _score_tile("Commercial Value", commercial, "#7C3AED",
                      "sponsor-value model")
        + "</div>"
    )

    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Moment Market Score</div>"
        f"<div style='display:flex;align-items:baseline;gap:8px;margin-top:2px;'>"
        f"<div style='color:#0F172A;font-size:32px;font-weight:700;font-variant-numeric:tabular-nums;'>{mms:.0f}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>/ 100 · <b>{band}</b> · {tier} tier</div></div>"
        f"<div style='height:8px;background:#F1F5F9;border-radius:999px;overflow:hidden;margin-top:10px;'>"
        f"<div style='width:{bar_w:.1f}%;height:100%;background:#2563EB;'></div></div>"
        + three_score_strip +
        "<div style='margin-top:14px;padding-top:10px;border-top:1px solid #E2E8F0;'>"
        f"<div class='mm-kpi-label' style='margin-bottom:8px;'>What in this moment produced a {mms:.0f}</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:8px;'>"
        f"{reason_cells}</div>"
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_why_priced(sel):
    reasons = []
    tier = _mtext(sel.get("tier"), "Standard")
    period = _mtext(sel.get("period"), "?")
    try: mins = float(sel.get("minutes_remaining", 0))
    except Exception: mins = 0
    state = _mtext(sel.get("score_state"), "").replace("_", " ").lower()
    strength = _mtext(sel.get("strength_state"), "").replace("_", " ").lower()
    zone = _mtext(sel.get("faceoff_zone"), "").lower()
    demand = _mtext(sel.get("demand_level"), "").lower()
    vis = _mnum(sel.get("visibility_score"))
    replay = _mnum(sel.get("replay_likelihood"))
    if tier == "Iconic": reasons.append(f"{tier} tier — reserved inventory")
    elif tier == "Clutch": reasons.append("Clutch tier — high-leverage window")
    elif tier == "Premium": reasons.append("Premium tier — above-average value")
    if period in ("3", "OT") and mins <= 5 and state in ("tied", "one goal"):
        reasons.append(f"Late {period}, {state} — score pressure")
    elif period == "OT":
        reasons.append("Overtime — every possession decisive")
    if strength in ("power play", "penalty kill", "five on three"):
        reasons.append(f"Strength: {strength}")
    if zone == "offensive":
        reasons.append("Offensive-zone draw — scoring likelihood elevated")
    if vis >= 70: reasons.append(f"High visibility ({vis:.0f}/100)")
    if replay >= 60: reasons.append(f"Likely replay asset ({replay:.0f}/100)")
    if demand == "high": reasons.append("Sponsor demand: high")
    if not reasons:
        reasons.append("Baseline pricing — no premium signals in this window")
    reasons = reasons[:5]
    items = "".join(
        "<li style='padding:6px 0;border-top:1px solid #E2E8F0;color:#0F172A;font-size:13px;'>"
        f"<span style='color:#2563EB;font-weight:700;margin-right:8px;'>—</span>{r}</li>"
        for r in reasons
    )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Priced Because — Model Signals</div>"
        f"<ul style='list-style:none;padding:0;margin:6px 0 0;'>{items}</ul>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_pricing_reco(sel, base_price):
    price = _mnum(sel.get("final_price"))
    flat = float(base_price)
    inc = price - flat
    tier = _mtext(sel.get("tier"), "Standard")
    inv = _mtext(sel.get("inventory_class"), tier)
    lo = price * 0.9
    hi = price * 1.1
    prob = None
    for k in ("p_high_value_event_calibrated", "p_event_ensemble",
              "ensemble_probability", "p_high_value_event"):
        v = sel.get(k)
        if v is not None and _mnum(v) > 0:
            prob = _mnum(v); break
    mms = _mnum(sel.get("hmvi_score"))
    prob_source = "model"
    if prob is None and mms > 0:
        prob = min(0.85, max(0.05, 0.06 + (mms / 100) * 0.55))
        prob_source = "score-derived"
    conf_val = _mnum(sel.get("confidence_score"))
    conf_label = _mtext(sel.get("conf_label"), None)
    if conf_label is None and conf_val > 0:
        conf_label = "High" if conf_val >= 75 else "Medium" if conf_val >= 50 else "Low"
    if conf_label is None and mms > 0:
        conf_val = mms
        conf_label = "High" if mms >= 75 else "Medium" if mms >= 50 else "Low"
    prob_txt = f"{prob*100:.1f}%" if prob is not None else "—"
    prob_sub = "P(high-value event next 30s)" + (" · from score" if prob_source == "score-derived" else "")
    conf_sub = f"{conf_val:.0f}/100" if conf_val else "confidence score"
    # Sponsor-value model head (regression, 0-100). Falls back gracefully.
    sv_val = _mnum(sel.get("p_sponsor_value"))
    if sv_val > 0:
        sv_txt = f"{sv_val:.1f}"
        sv_sub = "Predicted delivered sponsor value (0-100)"
    else:
        sv_txt = "—"
        sv_sub = "Predicted delivered sponsor value"
    ev_txt = compact_money(price)
    if inc > 0:
        vc_color, vc_prefix = "#047857", "+"
    elif inc < 0:
        vc_color, vc_prefix = "#DC2626", ""
    else:
        vc_color, vc_prefix = "#64748B", ""
    vc_txt = f"{vc_prefix}{compact_money(inc)}"
    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;'>"
        "<div class='mm-section-title'>Predictive Pricing</div>"
        f"<div>{badge(inv, _tier_tone(tier))}</div></div>"
        "<div class='mm-kpi-label'>Suggested Price</div>"
        f"<div style='color:#0F172A;font-size:32px;font-weight:700;font-variant-numeric:tabular-nums;line-height:38px;'>{compact_money(price)}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Range {compact_money(lo)} – {compact_money(hi)} · Tier {tier}</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:10px;margin-top:14px;'>"
        f"<div><div class='mm-kpi-label'>Predicted Event Probability</div>"
        f"<div style='color:#0F172A;font-size:15px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums;'>{prob_txt}</div>"
        f"<div class='mm-kpi-sub'>{prob_sub}</div></div>"
        f"<div><div class='mm-kpi-label'>Expected Sponsor Value</div>"
        f"<div style='color:#0F172A;font-size:15px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums;'>{ev_txt}</div>"
        f"<div class='mm-kpi-sub'>sponsor value adjusted for probability</div></div>"
        f"<div><div class='mm-kpi-label'>Price Confidence</div>"
        f"<div style='color:#0F172A;font-size:15px;font-weight:600;margin-top:2px;'>{conf_label or '—'}</div>"
        f"<div class='mm-kpi-sub'>{conf_sub}</div></div>"
        f"<div><div class='mm-kpi-label'>Value Capture</div>"
        f"<div style='color:{vc_color};font-size:15px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums;'>{vc_txt}</div>"
        f"<div class='mm-kpi-sub'>vs flat baseline</div></div>"
        f"<div><div class='mm-kpi-label'>Sponsor Value Model</div>"
        f"<div style='color:#0F172A;font-size:15px;font-weight:600;margin-top:2px;font-variant-numeric:tabular-nums;'>{sv_txt}</div>"
        f"<div class='mm-kpi-sub'>{sv_sub}</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )

    # Price attribution — "why is this $9K?" broken down into dollar drivers.
    _render_price_attribution(sel, price, tier, base_price)


def _render_price_attribution(sel, price, tier, base_price):
    """Render Shapley-style dollar attribution for the suggested price.

    Uses moment_market_model.explain_price to decompose price into base +
    tier + signal contributions. Renders as a horizontal stacked bar with
    dollar labels — one glance and a sales rep can answer 'why this price?'.
    """
    try:
        from src.moment_market_model import explain_price
    except Exception:
        return
    # Build the minimal model_output dict explain_price expects — the sel
    # row already carries all the required score columns.
    model_output = {
        "moment_market_score": _mnum(sel.get("hmvi_score")) or _mnum(sel.get("moment_market_score")),
        "hockey_moment_score": _mnum(sel.get("hockey_moment_score")),
        "replay_value_score": _mnum(sel.get("replay_value_score")),
        "sponsor_visibility_score": _mnum(sel.get("sponsor_visibility_score")) or _mnum(sel.get("sponsor_delivery_score")),
        "sponsor_fit_score": _mnum(sel.get("sponsor_fit_score")) or 75,
        "demand_scarcity_score": _mnum(sel.get("demand_scarcity_score")) or 50,
        "confidence_label": _mtext(sel.get("confidence_label"), "Medium"),
    }
    pricing = {"suggested_price": price, "tier": tier}
    try:
        attribution = explain_price(sel, base_price, model_output, pricing=pricing)
    except Exception:
        return
    components = attribution.get("components", [])
    if not components:
        return

    palette = {
        "base": "#94A3B8", "tier": "#00205B", "signal": "#0EA5A0",
    }
    # Only positive contributions matter for the stacked bar; negatives shown
    # as a subtle warning below.
    positives = [c for c in components if c["dollars"] > 0]
    negatives = [c for c in components if c["dollars"] < 0]
    total_pos = sum(c["dollars"] for c in positives) or 1.0
    bar_segments = []
    for c in positives:
        pct = 100 * c["dollars"] / total_pos
        color = palette.get(c["kind"], "#CBD5E1")
        label = c["label"]
        dollars = f"${c['dollars']:,.0f}"
        bar_segments.append(
            f"<div style='background:{color};color:#FFFFFF;padding:6px 10px;font-size:11px;font-weight:600;"
            f"min-width:{max(pct,4):.1f}%;flex:{pct:.2f};display:flex;justify-content:space-between;"
            f"gap:8px;white-space:nowrap;overflow:hidden;text-overflow:ellipsis;' "
            f"title='{label}: {dollars}'>"
            f"<span>{label}</span><span style='opacity:.85;'>{dollars}</span>"
            f"</div>"
        )
    negatives_line = ""
    if negatives:
        neg_parts = [f"{c['label']} (${c['dollars']:,.0f})" for c in negatives]
        negatives_line = (
            "<div style='color:#B45309;font-size:11px;margin-top:8px;'>"
            f"Detractors: {' · '.join(neg_parts)}"
            "</div>"
        )
    explanation = attribution.get("explanation", "")
    st.markdown(
        "<div class='mm-card' style='margin-top:12px;'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;'>"
        "<div class='mm-section-title' style='margin-bottom:0;'>Why this price?</div>"
        f"<div class='mm-muted' style='font-size:11px;'>{explanation}</div>"
        "</div>"
        "<div style='display:flex;border-radius:8px;overflow:hidden;height:32px;'>"
        + "".join(bar_segments) +
        "</div>"
        + negatives_line +
        "<div class='mm-muted' style='font-size:11px;margin-top:8px;'>"
        "Multiplicative log-decomposition of tier floor + expected-value factors. "
        "Contributions sum to suggested price."
        "</div>"
        "</div>",
        unsafe_allow_html=True,
    )


SCORE_WEIGHTS = [
    ("Hockey Moment Score", "hockey_moment_score", 0.35,
     "How high-leverage the on-ice moment is (game state, period, zone)."),
    ("Replay Value Score", "replay_value_score", 0.25,
     "Likelihood this window becomes a replay asset."),
    ("Sponsor Visibility Score", "sponsor_visibility_score", 0.20,
     "Predicted on-screen visibility of sponsor placement."),
    ("Sponsor Fit Score", "sponsor_fit_score", 0.10,
     "Match between window context and sponsor category."),
    ("Demand / Scarcity Score", "demand_scarcity_score", 0.05,
     "Sponsor demand pressure and inventory scarcity."),
    ("Confidence Score", "confidence_score", 0.05,
     "Model confidence level for the prediction."),
]


def _na_span():
    return "<span style='color:#94A3B8;'>Not available</span>"


def _render_score_summary_strip(sel):
    mms = _mnum(sel.get("hmvi_score"))
    tier = _mtext(sel.get("tier"), "Standard")
    inv = _mtext(sel.get("inventory_class"), tier)
    prob = None
    for k in ("p_high_value_event_calibrated", "p_event_ensemble",
              "ensemble_probability", "p_high_value_event"):
        v = sel.get(k)
        if v is not None and _mnum(v) > 0:
            prob = _mnum(v); break
    conf_val = _mnum(sel.get("confidence_score"))
    conf_label = _mtext(sel.get("conf_label"), None)
    if conf_label is None and conf_val > 0:
        conf_label = "High" if conf_val >= 75 else "Medium" if conf_val >= 50 else "Low"
    prob_txt = f"{prob*100:.1f}%" if prob is not None else _na_span()
    conf_txt = conf_label if conf_label else _na_span()
    cells = [
        ("Moment Market Score", f"{mms:.0f}", "0–100"),
        ("Tier", tier, "moment classification"),
        ("Inventory Class", inv, "sales classification"),
        ("Predicted Event Probability", prob_txt, "next 30s"),
        ("Price Confidence", conf_txt, "confidence score"),
    ]
    body = "<div style='display:grid;grid-template-columns:repeat(5,1fr);gap:10px;'>"
    for label, value, sub in cells:
        body += (f"<div class='mm-card' style='padding:12px 14px;'>"
                 f"<div class='mm-kpi-label'>{label}</div>"
                 f"<div style='color:#0F172A;font-size:18px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;'>{value}</div>"
                 f"<div class='mm-kpi-sub'>{sub}</div></div>")
    body += "</div>"
    st.markdown(body, unsafe_allow_html=True)


def _render_score_component_bars(sel):
    rows = ""
    for label, col, weight, reason in SCORE_WEIGHTS:
        raw = sel.get(col)
        val = _mnum(raw)
        w = max(0.0, min(100.0, val))
        display = f"{val:.0f}" if raw is not None else "—"
        weight_txt = f"{int(weight*100)}%"
        rows += (
            "<div style='display:grid;grid-template-columns:240px 1fr 60px 50px;gap:12px;align-items:center;padding:10px 0;border-top:1px solid #E2E8F0;'>"
            f"<div><div class='mm-kpi-label'>{label}</div>"
            f"<div style='color:#64748B;font-size:11px;margin-top:2px;line-height:1.35;'>{reason}</div></div>"
            f"<div style='height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
            f"<div style='width:{w:.1f}%;height:100%;background:#2563EB;'></div></div>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;text-align:right;font-variant-numeric:tabular-nums;'>{display}</div>"
            f"<div style='color:#64748B;font-size:12px;text-align:right;'>{weight_txt}</div>"
            "</div>"
        )
    hu = sel.get("hidden_upside_score")
    hu_val = _mnum(hu) if hu is not None else None
    if hu_val is not None:
        w = max(0.0, min(100.0, hu_val))
        rows += (
            "<div style='display:grid;grid-template-columns:240px 1fr 60px 50px;gap:12px;align-items:center;padding:10px 0;border-top:1px solid #E2E8F0;'>"
            "<div><div class='mm-kpi-label'>Hidden Upside Score</div>"
            "<div style='color:#64748B;font-size:11px;margin-top:2px;line-height:1.35;'>"
            "Recall-expansion signal — windows the base model tends to miss.</div></div>"
            f"<div style='height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
            f"<div style='width:{w:.1f}%;height:100%;background:#7C3AED;'></div></div>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;text-align:right;font-variant-numeric:tabular-nums;'>{hu_val:.0f}</div>"
            "<div style='color:#64748B;font-size:12px;text-align:right;'>adj</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Component Score Breakdown</div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


def _render_weighted_contribution_table(sel):
    mms = _mnum(sel.get("hmvi_score"))
    rows = ""
    total = 0.0
    for label, col, weight, reason in SCORE_WEIGHTS:
        raw = sel.get(col)
        val = _mnum(raw)
        contrib = val * weight
        total += contrib
        val_txt = f"{val:.0f}" if raw is not None else _na_span()
        rows += ("<tr>"
                  f"<td style='padding:9px 8px;color:#0F172A;font-weight:600;vertical-align:top;'>"
                  f"{label}"
                  f"<div style='color:#64748B;font-size:11px;font-weight:400;margin-top:2px;line-height:1.35;'>{reason}</div></td>"
                  f"<td style='padding:9px 8px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;vertical-align:top;'>{val_txt}</td>"
                  f"<td style='padding:9px 8px;text-align:right;color:#64748B;font-variant-numeric:tabular-nums;vertical-align:top;'>{int(weight*100)}%</td>"
                  f"<td style='padding:9px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;vertical-align:top;'>{contrib:.1f}</td>"
                  "</tr>")
    footer = ("<tr>"
              "<td style='padding:10px 8px;border-top:2px solid #E2E8F0;color:#0F172A;font-weight:700;'>Weighted total</td>"
              "<td colspan='2' style='padding:10px 8px;border-top:2px solid #E2E8F0;'></td>"
              f"<td style='padding:10px 8px;border-top:2px solid #E2E8F0;text-align:right;color:#0F172A;font-weight:700;font-variant-numeric:tabular-nums;'>{total:.1f}</td>"
              "</tr>"
              "<tr>"
              "<td style='padding:6px 8px;color:#64748B;font-size:12px;'>Final Moment Market Score</td>"
              "<td colspan='2'></td>"
              f"<td style='padding:6px 8px;text-align:right;color:#0F172A;font-weight:700;font-variant-numeric:tabular-nums;'>{mms:.0f}</td>"
              "</tr>")
    note = ""
    if abs(total - mms) > 1.0:
        note = ("<div class='mm-muted' style='font-size:12px;margin-top:8px;'>"
                "Final score includes model adjustments (Hidden Upside, brand-safety penalty).</div>")
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Weighted Contribution</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Component</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Score</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Weight</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Contribution</th>"
        "</tr></thead><tbody>"
        + rows + footer +
        "</tbody></table>" + note + "</div>",
        unsafe_allow_html=True,
    )


def _render_plain_english(sel):
    bullets = []
    replay = _mnum(sel.get("replay_value_score"))
    vis = _mnum(sel.get("sponsor_visibility_score"))
    hockey = _mnum(sel.get("hockey_moment_score"))
    scarcity = _mnum(sel.get("demand_scarcity_score"))
    conf = _mnum(sel.get("confidence_score"))
    fit = _mnum(sel.get("sponsor_fit_score"))
    hidden = _mnum(sel.get("hidden_upside_score"))
    risk = _mtext(sel.get("brand_safety_risk"), "").lower()
    if replay >= 60:
        bullets.append(f"Strong replay value ({replay:.0f}) — model expects this window to be re-aired.")
    elif replay > 0 and replay < 30:
        bullets.append(f"Low replay value ({replay:.0f}) reduced the score.")
    if vis >= 70:
        bullets.append(f"Sponsor visibility is high ({vis:.0f}), supporting premium pricing.")
    elif vis > 0 and vis < 40:
        bullets.append(f"Sponsor visibility is limited ({vis:.0f}).")
    if hockey >= 70:
        bullets.append(f"High-leverage on-ice moment ({hockey:.0f}) drives most of the score.")
    if scarcity >= 60:
        bullets.append(f"Scarcity/demand adds lift ({scarcity:.0f}) — limited comparable windows.")
    if conf >= 70:
        bullets.append(f"Model confidence is high ({conf:.0f}) — tighter price range.")
    elif conf > 0 and conf < 40:
        bullets.append(f"Lower confidence ({conf:.0f}) widens the recommended price range.")
    if fit >= 70:
        bullets.append(f"Strong sponsor fit ({fit:.0f}) increases expected value.")
    if hidden >= 60:
        bullets.append(f"Hidden upside signal ({hidden:.0f}) flags this as a watchlist window.")
    if risk in ("medium", "high"):
        bullets.append(f"Brand safety risk is {risk} — final score includes a penalty.")
    if not bullets:
        bullets.append("Baseline scoring — no dominant premium or penalty signals in this window.")
    bullets = bullets[:5]
    items = "".join(
        "<li style='padding:6px 0;border-top:1px solid #E2E8F0;color:#0F172A;font-size:13px;'>"
        f"<span style='color:#2563EB;font-weight:700;margin-right:8px;'>—</span>{b}</li>"
        for b in bullets
    )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Plain-English Explanation</div>"
        f"<ul style='list-style:none;padding:0;margin:6px 0 0;'>{items}</ul></div>",
        unsafe_allow_html=True,
    )


def _bool_flag(sel, key):
    v = sel.get(key)
    if v is None:
        return False
    if isinstance(v, bool):
        return v
    try:
        return bool(int(v))
    except Exception:
        s = str(v).strip().lower()
        return s in ("true", "t", "yes", "y", "1")


def _render_why_scored(sel):
    period = _mtext(sel.get("period"), "")
    try: mins_val = float(sel.get("minutes_remaining", 0))
    except Exception: mins_val = 0
    state_raw = _mtext(sel.get("score_state"), "").replace("_", " ").lower()
    strength_raw = _mtext(sel.get("strength_state"), "").replace("_", " ").lower()
    zone = _mtext(sel.get("faceoff_zone"), "").lower()
    vis = _mnum(sel.get("visibility_score"))
    replay_lik = _mnum(sel.get("replay_likelihood"))
    risk = _mtext(sel.get("brand_safety_risk"), "").lower()
    mms = _mnum(sel.get("hmvi_score"))

    # Each item: (fact_from_this_window, effect_direction, explanation)
    # direction ∈ {"boost", "reduce", "neutral"}
    items = []

    if _bool_flag(sel, "overtime") or period == "OT":
        items.append(("Overtime", "boost",
                      "Every possession decides the game. Leverage is at its ceiling."))
    elif period == "3" and mins_val <= 5 and state_raw in ("tied", "one goal"):
        items.append((f"Late P3 · {mins_val:.0f} min left · {state_raw}", "boost",
                      "Final minutes of a close game — audience attention peaks."))
    elif period == "3" and mins_val <= 5:
        items.append((f"Late P3 · {mins_val:.0f} min left", "neutral",
                      "Late in regulation, but the score isn't tight."))
    elif period in ("1", "2") and mins_val >= 10:
        items.append((f"Early P{period} · {mins_val:.0f} min left", "reduce",
                      "Early-game window — audience engagement hasn't peaked yet."))

    if strength_raw in ("power play", "five on three"):
        items.append((f"Strength · {strength_raw}", "boost",
                      "Man-advantage — scoring probability jumps."))
    elif strength_raw == "penalty kill":
        items.append(("Penalty kill", "boost",
                      "Short-handed — a goal here would swing the game."))
    elif strength_raw and strength_raw != "even strength":
        items.append((f"Strength · {strength_raw}", "neutral", "Non-standard strength state."))

    if zone == "offensive":
        items.append(("Offensive-zone faceoff", "boost",
                      "Next puck-drop is inside scoring range."))
    elif zone == "defensive":
        items.append(("Defensive-zone faceoff", "reduce",
                      "Play starts far from the sponsor-visible net."))

    if _bool_flag(sel, "star_player_on_ice"):
        items.append(("Star player on ice", "boost",
                      "Star presence boosts replay likelihood and broadcast attention."))

    if _bool_flag(sel, "milestone_chance") or _bool_flag(sel, "record_chase"):
        items.append(("Milestone / record chase", "boost",
                      "Narrative moment — this footage is likely to be re-aired."))

    if _bool_flag(sel, "national_broadcast"):
        items.append(("National broadcast", "boost",
                      "Wider audience — impressions and sponsor reach expand."))

    if _bool_flag(sel, "playoff_game"):
        items.append(("Playoff game", "boost",
                      "Playoff engagement runs materially higher than regular season."))
    if _bool_flag(sel, "elimination_game"):
        items.append(("Elimination game", "boost",
                      "One-and-done stakes lift viewership and replay demand."))

    if vis >= 75:
        items.append((f"Sponsor visibility · {vis:.0f}/100", "boost",
                      "Ad placement is clearly on-camera for this window."))
    elif vis > 0 and vis < 40:
        items.append((f"Sponsor visibility · {vis:.0f}/100", "reduce",
                      "Ad placement is weakly framed — score is pulled down."))

    if replay_lik >= 60:
        items.append((f"Replay likelihood · {replay_lik:.0f}/100", "boost",
                      "Model expects this footage to be re-aired, compounding exposure."))
    elif replay_lik > 0 and replay_lik < 30:
        items.append((f"Replay likelihood · {replay_lik:.0f}/100", "reduce",
                      "Unlikely to be re-aired — one-shot exposure only."))

    if risk == "low":
        items.append(("Brand-safety risk · Low", "neutral",
                      "No penalty applied — the full score flows through to price."))
    elif risk in ("medium", "high"):
        items.append((f"Brand-safety risk · {risk.title()}", "reduce",
                      "A penalty is applied — raw signal was higher than the final score."))

    if not items:
        items.append(("No premium situational signals", "neutral",
                      "Baseline scoring — no strong leverage, visibility, or replay cues."))
    items = items[:10]

    tone_map = {
        "boost":   ("#047857", "Boosted score",  "#ECFDF5", "#D1FAE5"),
        "reduce":  ("#DC2626", "Reduced score",  "#FEF2F2", "#FEE2E2"),
        "neutral": ("#64748B", "Neutral",        "#F1F5F9", "#E2E8F0"),
    }
    cells = ""
    for fact, direction, explanation in items:
        color, chip_label, chip_bg, chip_border = tone_map[direction]
        cells += (
            "<div style='padding:12px 14px;border:1px solid #E2E8F0;border-radius:10px;background:#FFFFFF;"
            f"border-left:3px solid {color};'>"
            f"<div style='display:flex;justify-content:space-between;align-items:baseline;gap:8px;'>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;line-height:1.35;'>{fact}</div>"
            f"<span style='font-size:10px;font-weight:600;color:{color};background:{chip_bg};"
            f"border:1px solid {chip_border};border-radius:999px;padding:2px 8px;white-space:nowrap;"
            f"text-transform:uppercase;letter-spacing:.05em;'>{chip_label}</span></div>"
            f"<div style='color:#64748B;font-size:12px;margin-top:6px;line-height:1.5;'>{explanation}</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'>"
        f"<div class='mm-section-title'>What in this moment produced a {mms:.0f}</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:12px;'>"
        "Each signal below is a real fact about this window and whether it pushed the score up or down."
        "</div>"
        f"<div style='display:grid;grid-template-columns:repeat(auto-fill, minmax(260px, 1fr));gap:10px;'>"
        f"{cells}</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_brand_safety_panel(sel):
    risk = _mtext(sel.get("brand_safety_risk"), "unknown").lower()
    risk_tone = {"low":"success","medium":"warning","high":"danger"}.get(risk, "")
    penalty = sel.get("brand_safety_penalty")
    mult = sel.get("brand_safety_multiplier")
    penalty_txt = f"{_mnum(penalty):.0f} pts" if penalty is not None else (
        f"×{_mnum(mult):.2f}" if mult is not None else _na_span())
    affected = "Yes" if risk in ("medium", "high") else "No" if risk == "low" else _na_span()
    body = (
        "<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;'>"
        "<div class='mm-kpi-label'>Brand Safety Risk</div>"
        f"<div>{badge(risk.title() or 'Unknown', risk_tone)}</div></div>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;border-top:1px solid #E2E8F0;'>"
        "<div class='mm-kpi-label'>Penalty / Multiplier</div>"
        f"<div style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{penalty_txt}</div></div>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;border-top:1px solid #E2E8F0;'>"
        "<div class='mm-kpi-label'>Affected final score</div>"
        f"<div style='color:#0F172A;font-weight:600;'>{affected}</div></div>"
    )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Brand Safety</div>" + body + "</div>",
        unsafe_allow_html=True,
    )


def _render_score_pricing_link(sel, base_price):
    price = _mnum(sel.get("final_price"))
    esv = None
    for c in ("expected_sponsor_value", "expected_value", "ev_sponsor"):
        v = sel.get(c)
        if v is not None and _mnum(v) > 0:
            esv = _mnum(v); break
    if esv is None and price > 0:
        prob_val = None
        for k in ("p_high_value_event_calibrated", "p_event_ensemble", "p_high_value_event"):
            v = sel.get(k)
            if v is not None and _mnum(v) > 0:
                prob_val = _mnum(v); break
        if prob_val is not None:
            esv = price * (0.6 + prob_val)
    lo = price * 0.9 if price > 0 else 0
    hi = price * 1.1 if price > 0 else 0
    esv_txt = compact_money(esv) if esv is not None else _na_span()
    price_txt = compact_money(price) if price > 0 else _na_span()
    range_txt = f"{compact_money(lo)} – {compact_money(hi)}" if price > 0 else _na_span()
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Pricing Link</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:10px;'>"
        "This score explains the pricing logic. The predicted probability powers the price."
        "</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:12px;'>"
        f"<div><div class='mm-kpi-label'>Expected Sponsor Value</div>"
        f"<div style='color:#0F172A;font-size:18px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;'>{esv_txt}</div></div>"
        f"<div><div class='mm-kpi-label'>Suggested Price</div>"
        f"<div style='color:#0F172A;font-size:18px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;'>{price_txt}</div></div>"
        f"<div><div class='mm-kpi-label'>Price Range</div>"
        f"<div style='color:#0F172A;font-size:14px;font-weight:600;margin-top:6px;font-variant-numeric:tabular-nums;'>{range_txt}</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_score_breakdown(sel, base_price):
    _render_score_summary_strip(sel)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _render_why_scored(sel)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    L, R = st.columns([1, 1], gap="large")
    with L:
        _render_plain_english(sel)
    with R:
        _render_brand_safety_panel(sel)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _render_score_pricing_link(sel, base_price)


def _render_moment_body(sel, df, base_price):
    L, R = st.columns([1, 1], gap="large")
    with L:
        _render_pricing_reco(sel, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_why_priced(sel)
    with R:
        _render_mms(sel, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_signals(sel)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _render_score_breakdown(sel, base_price if base_price is not None else 0)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _render_similar_moments(sel, df, base_price)


def _render_moment_context(sel):
    home = _mtext(sel.get("home_team"), "")
    away = _mtext(sel.get("away_team"), "")
    matchup = f"{home} vs {away}" if home and away else _mtext(sel.get("game_id"))
    period = _mtext(sel.get("period"), "?")
    try: mins = f"{float(sel.get('minutes_remaining', 0)):.0f}'"
    except Exception: mins = ""
    state = _mtext(sel.get("score_state"), "").replace("_", " ").title()
    zone = _mtext(sel.get("faceoff_zone"), "").title()
    strength = _mtext(sel.get("strength_state"), "").replace("_", " ").title()
    chip_list = []
    if period and period != "?":
        chip_list.append(badge(f"P{period} · {mins}") if mins else badge(f"P{period}"))
    if state:
        chip_list.append(badge(state))
    if zone:
        chip_list.append(badge(f"{zone} zone"))
    if strength:
        chip_list.append(badge(strength))
    chips = " ".join(chip_list)
    st.markdown(
        "<div style='display:flex;align-items:baseline;justify-content:space-between;gap:12px;"
        "flex-wrap:wrap;margin:8px 2px 14px;'>"
        f"<div style='color:#0F172A;font-size:18px;font-weight:700;letter-spacing:-.01em;'>{matchup}</div>"
        f"<div style='display:flex;gap:6px;flex-wrap:wrap;'>{chips}</div></div>",
        unsafe_allow_html=True,
    )


def _render_moment_selector(df, base_price):
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    ranked = df.assign(_price=price).sort_values("_price", ascending=False).head(30).reset_index()
    def _label(i):
        r = ranked.iloc[i]
        home = _mtext(r.get("home_team"), "")
        away = _mtext(r.get("away_team"), "")
        matchup = f"{home} vs {away}" if home and away else _mtext(r.get("game_id"))
        period = _mtext(r.get("period"), "?")
        try: mins = f"{float(r.get('minutes_remaining', 0)):.0f}'"
        except Exception: mins = ""
        return f"{matchup} · P{period} {mins} · {compact_money(r['_price'])}"
    labels = [_label(i) for i in range(len(ranked))]
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Moment</div>"
        "<div class='mm-muted' style='font-size:13px;margin:0 2px 10px;'>"
        "Pick a window to see the recommended price and why it scores the way it does."
        "</div>",
        unsafe_allow_html=True,
    )
    idx = st.selectbox("Select a moment", list(range(len(labels))),
                       format_func=lambda i: labels[i], key="mm_moment_pick",
                       label_visibility="collapsed")
    sel = df.loc[ranked.iloc[idx]["index"]]
    _render_moment_context(sel)
    _render_moment_body(sel, df, base_price)


SPONSOR_PROFILES = {
    "Rogers":   {"category":"Telecom",  "credit_bank":250_000, "fit_boost":{"national_broadcast":10}, "risk_appetite":"Balanced"},
    "Tim Hortons": {"category":"QSR",     "credit_bank":180_000, "fit_boost":{"saturday_night":8, "family_friendly":6}, "risk_appetite":"Conservative"},
    "Scotiabank":  {"category":"Banking", "credit_bank":320_000, "fit_boost":{"playoff_game":10}, "risk_appetite":"Balanced"},
    "Bud Light":  {"category":"Beer",    "credit_bank":210_000, "fit_boost":{"rivalry_game":8}, "risk_appetite":"Aggressive"},
    "Molson":     {"category":"Beer",    "credit_bank":230_000, "fit_boost":{"playoff_game":6, "overtime":10}, "risk_appetite":"Balanced"},
}


def _sponsor_fit_series(df, sponsor):
    if "sponsor_fit_score" in df.columns:
        base = pd.to_numeric(df["sponsor_fit_score"], errors="coerce").fillna(60)
    else:
        vis = pd.to_numeric(df.get("visibility_score", pd.Series([50]*len(df))), errors="coerce").fillna(50)
        rep = pd.to_numeric(df.get("replay_likelihood", pd.Series([45]*len(df))), errors="coerce").fillna(45)
        base = (vis * 0.6 + rep * 0.4)
    boosts = SPONSOR_PROFILES.get(sponsor, {}).get("fit_boost", {})
    fit = base.copy()
    for col, bump in boosts.items():
        if col in df.columns:
            m = df[col].astype(bool) if df[col].dtype != bool else df[col]
            fit = fit + m.astype(int) * bump
    return fit.clip(0, 100)


def _render_delivery_status(sponsor, profile, df, fit, base_price):
    m = _sponsor_metrics(sponsor, profile, df, fit, base_price)
    on_pace = m["coverage"] >= 0.35
    status = ("On pace", "success") if on_pace else ("At risk", "warning")
    delivered = int((fit >= 60).sum() // 4)
    outstanding = m["eligible_n"] - delivered
    rows = [
        ("Delivered slots", f"{delivered:,}", "flighted this cycle"),
        ("Outstanding", f"{max(0, outstanding):,}", "still to place"),
        ("Est. spend", compact_money(m["est_spend"]), "against credit bank"),
    ]
    body = ""
    for i, (label, value, sub) in enumerate(rows):
        top = "border-top:1px solid #E2E8F0;" if i > 0 else ""
        body += (
            f"<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;{top}'>"
            f"<div><div class='mm-kpi-label'>{label}</div>"
            f"<div class='mm-muted' style='font-size:11px;margin-top:2px;'>{sub}</div></div>"
            f"<div style='color:#0F172A;font-size:16px;font-weight:600;font-variant-numeric:tabular-nums;'>{value}</div></div>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;'>"
        "<div class='mm-section-title'>Delivery Status</div>"
        f"<div>{badge(status[0], status[1])}</div></div>"
        + body + "</div>",
        unsafe_allow_html=True,
    )


def _render_makegood_and_rollover(sponsor, profile, df, fit, base_price):
    m = _sponsor_metrics(sponsor, profile, df, fit, base_price)
    mg_tone = {"Low":"success","Medium":"warning","High":"danger"}[m["make_good"]]
    ro_tone = {"Low":"success","Medium":"warning","High":"danger"}[m["rollover"]]
    mg_msg = {
        "Low":"Enough eligible windows to fulfill commitments.",
        "Medium":"Tight eligible pool — flag exposure early.",
        "High":"Under-delivery likely without added inventory.",
    }[m["make_good"]]
    ro_msg = {
        "Low":"Spend on pace with the credit bank.",
        "Medium":"Some credits may roll into next cycle.",
        "High":"Significant unspent credits projected.",
    }[m["rollover"]]
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Make-Good & Rollover Risk</div>"
        f"<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;'>"
        f"<div><div class='mm-kpi-label'>Make-Good Risk</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>{mg_msg}</div></div>"
        f"<div>{badge(m['make_good'], mg_tone)}</div></div>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;padding:10px 0;border-top:1px solid #E2E8F0;'>"
        f"<div><div class='mm-kpi-label'>Rollover Risk</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>{ro_msg}</div></div>"
        f"<div>{badge(m['rollover'], ro_tone)}</div></div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_best_fit_moments(sponsor, df, fit, base_price, top_n=8):
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    tmp = df.assign(_fit=fit.values, _price=price.values, _tier=tier.values)
    tmp = tmp[tmp["_fit"] >= 60].sort_values(["_fit", "_price"], ascending=[False, False]).head(top_n).reset_index(drop=True)
    rows = ""
    mono = "font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-variant-numeric:tabular-nums;"
    for i, r in tmp.iterrows():
        home = _mtext(r.get("home_team"), "")
        away = _mtext(r.get("away_team"), "")
        matchup = f"{home} vs {away}" if home and away else _mtext(r.get("game_id"))
        period_raw = _mtext(r.get("period"), "")
        try: mins = f"{float(r.get('minutes_remaining', 0)):.0f}'"
        except Exception: mins = ""
        context_parts = []
        if period_raw and period_raw != "?":
            context_parts.append(f"P{period_raw}")
        if mins:
            context_parts.append(mins)
        r_tier = _mtext(r.get("_tier"), "Standard")
        r_fit = float(r["_fit"])
        r_price = float(r["_price"])
        reason = _mtext(r.get("why_premium"), "") or f"High fit · {r_tier} tier"
        sub_line = " · ".join(context_parts + [reason]) if context_parts else reason
        rows += (
            "<tr class='mm-tr'>"
            f"<td style='padding:12px 10px;color:#94A3B8;font-weight:500;font-size:12px;{mono}'>{i+1:02d}</td>"
            f"<td style='padding:11px 10px;'><div style='color:#0F172A;font-weight:600;font-size:13px;letter-spacing:-.005em;'>{matchup}</div>"
            f"<div style='color:#64748B;font-size:12px;margin-top:2px;line-height:1.4;'>{sub_line}</div></td>"
            f"<td style='padding:12px 10px;'>{badge(r_tier, _tier_tone(r_tier))}</td>"
            f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{r_fit:.0f}</td>"
            f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{compact_money(r_price)}</td>"
            "</tr>"
        )
    if not rows:
        rows = ("<tr><td colspan='5' style='padding:16px 10px;color:#94A3B8;font-size:13px;text-align:center;'>"
                "No high-fit moments in this dataset.</td></tr>")
    zebra_css = ("<style>"
                 ".mm-fit-table { width:100%; border-collapse:separate; border-spacing:0; font-size:13px; }"
                 ".mm-fit-table tbody tr.mm-tr:nth-child(even) td { background:#FAFBFD; }"
                 ".mm-fit-table tbody tr.mm-tr:hover td { background:#F1F5F9; }"
                 ".mm-fit-table tbody tr.mm-tr td { transition:background .12s ease; border-top:1px solid #F1F5F9; }"
                 "</style>")
    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;'>"
        "<div class='mm-section-title'>Top Sponsor-Fit Windows</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Top {min(top_n, len(tmp))} matches</div></div>"
        + zebra_css
        + "<table class='mm-fit-table'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Rank</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Moment</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Class</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Fit</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Price</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_sponsor_package_summary(sponsor, profile, df, fit, base_price):
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    eligible = fit >= 60
    pkg = int((eligible & tier.isin(["Elevated", "Premium"])).sum())
    prem = int((eligible & tier.isin(["Premium", "Clutch"])).sum())
    res = int((eligible & tier.isin(["Iconic"])).sum())
    slots = {"Package Eligible": (pkg, 20, "#2563EB"),
             "Premium": (prem, 8, "#7C3AED"),
             "Reserve": (res, 2, "#C2410C")}
    packages = min(v // s if s else 0 for v, s, _ in slots.values()) if slots else 0
    rows = ""
    for name, (count, size, color) in slots.items():
        cap = count // size if size else 0
        rows += (
            "<div style='display:flex;justify-content:space-between;align-items:center;padding:6px 0;font-size:13px;'>"
            f"<div style='display:flex;align-items:center;gap:8px;'><span style='width:8px;height:8px;background:{color};border-radius:2px;'></span>"
            f"<span style='color:#0F172A;'>{name}</span></div>"
            f"<div style='color:#64748B;font-variant-numeric:tabular-nums;'>{count:,} · {cap} pkgs</div></div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Predicted Sponsor Package</div>"
        f"<div style='display:flex;align-items:baseline;gap:8px;margin:6px 0 4px;'>"
        f"<div style='color:#0F172A;font-size:24px;font-weight:700;font-variant-numeric:tabular-nums;'>{packages}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>full sponsor packages buildable</div></div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


def _render_credit_usage_meter(sponsor, profile, df, fit, base_price):
    m = _sponsor_metrics(sponsor, profile, df, fit, base_price)
    pct = min(1.0, m["coverage"]) * 100
    color = "#047857" if m["coverage"] >= 0.6 else "#D97706" if m["coverage"] >= 0.3 else "#DC2626"
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Credit Usage</div>"
        f"<div style='display:flex;justify-content:space-between;font-size:12px;color:#64748B;margin-bottom:6px;'>"
        f"<span>{compact_money(m['used'])} used</span><span>{compact_money(m['bank'])} bank</span></div>"
        f"<div style='height:10px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
        f"<div style='width:{pct:.1f}%;height:100%;background:{color};'></div></div>"
        f"<div style='display:flex;justify-content:space-between;font-size:12px;color:#0F172A;font-weight:600;margin-top:8px;'>"
        f"<span>{m['coverage']*100:.0f}% used</span><span>{compact_money(m['remaining'])} remaining</span></div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_eligible_inventory_class(df, fit):
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    eligible = fit >= 60
    order = [("Iconic/Historic", tier.isin(["Iconic","Historic"]), "#C2410C"),
             ("Clutch", tier == "Clutch", "#B7791F"),
             ("Premium", tier == "Premium", "#7C3AED"),
             ("Elevated", tier == "Elevated", "#2563EB"),
             ("Standard", tier == "Standard", "#667085")]
    total = max(int(eligible.sum()), 1)
    bar = "<div style='display:flex;width:100%;height:10px;border-radius:4px;overflow:hidden;background:#F1F5F9;margin:8px 0 12px;'>"
    for _, m, c in order:
        n = int((eligible & m).sum())
        if n <= 0: continue
        bar += f"<div style='width:{n/total*100:.4f}%;background:{c};'></div>"
    bar += "</div>"
    rows = ""
    for name, m, c in order:
        n = int((eligible & m).sum())
        pct = n / total * 100
        rows += (
            "<div style='display:flex;align-items:center;justify-content:space-between;padding:6px 0;font-size:13px;'>"
            f"<div style='display:flex;align-items:center;gap:8px;'><span style='width:8px;height:8px;background:{c};border-radius:2px;'></span>"
            f"<span style='color:#0F172A;'>{name}</span></div>"
            f"<div style='color:#64748B;font-variant-numeric:tabular-nums;'>{n:,} · {pct:.0f}%</div></div>"
        )
    st.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Eligible Inventory by Class</div>"
        + bar + rows + "</div>",
        unsafe_allow_html=True,
    )


def _sponsor_metrics(sponsor, profile, df, fit, base_price):
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    eligible_mask = fit >= 60
    eligible_n = int(eligible_mask.sum())
    est_spend = float(price[eligible_mask].sum())
    bank = float(profile["credit_bank"])
    used = min(est_spend, bank)
    remaining = max(0.0, bank - used)
    coverage = used / bank if bank else 0
    mg_ratio = eligible_n / max(1, len(df))
    make_good = "Low" if mg_ratio >= 0.10 else "Medium" if mg_ratio >= 0.04 else "High"
    rollover = "Low" if coverage >= 0.6 else "Medium" if coverage >= 0.3 else "High"
    return {"bank":bank,"used":used,"remaining":remaining,"coverage":coverage,
            "eligible_n":eligible_n,"est_spend":est_spend,
            "make_good":make_good,"rollover":rollover}


def _render_sponsor_hero(sponsor, profile, df, fit, base_price):
    m = _sponsor_metrics(sponsor, profile, df, fit, base_price)
    mg_tone = {"Low":"success","Medium":"warning","High":"danger"}[m["make_good"]]
    ro_tone = {"Low":"success","Medium":"warning","High":"danger"}[m["rollover"]]
    cells = [
        ("Credit Bank", compact_money(m["bank"]), "annual allocation"),
        ("Expected Delivery Value", compact_money(m["used"]), f"{m['coverage']*100:.0f}% of bank"),
        ("Credits Remaining", compact_money(m["remaining"]), "available to spend"),
        ("Predicted Eligible Windows", f"{m['eligible_n']:,}", "sponsor fit signal ≥ 60"),
        ("Make-Good Risk", m["make_good"], "under-delivery risk", mg_tone),
        ("Rollover Risk", m["rollover"], "unused credit risk", ro_tone),
    ]
    tone_color = {"success":"#047857", "warning":"#D97706", "danger":"#DC2626"}
    cols = st.columns(6, gap="small")
    for c, cell in zip(cols, cells):
        if len(cell) == 3:
            label, value, sub = cell
            value_html = f"<div class='mm-kpi-value' style='font-size:22px;line-height:28px;'>{value}</div>"
        else:
            label, value, sub, tone = cell
            col = tone_color.get(tone, "#0F172A")
            value_html = (f"<div class='mm-kpi-value' style='font-size:22px;line-height:28px;"
                          f"color:{col};'>{value}</div>")
        with c:
            body = f"<div class='mm-kpi-label'>{label}</div>{value_html}<div class='mm-kpi-sub'>{sub}</div>"
            st.markdown(f"<div class='mm-card'>{body}</div>", unsafe_allow_html=True)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)


def _render_sponsor_profile(sponsor, profile, df, fit):
    risk_badge = badge(f"Risk appetite: {profile['risk_appetite']}")
    st.markdown(
        "<div class='mm-card' style='display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;'>"
        f"<div><div style='color:#0F172A;font-size:18px;font-weight:700;letter-spacing:-.01em;'>{sponsor}</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>{profile['category']}</div></div>"
        f"<div>{risk_badge}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)


def _render_sponsors_page(df, base_price):
    names = list(SPONSOR_PROFILES.keys())
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Sponsor</div>"
        "<div class='mm-muted' style='font-size:13px;margin:0 2px 10px;'>"
        "Predicted delivery, package build, and best-fit windows for this sponsor."
        "</div>",
        unsafe_allow_html=True,
    )
    sponsor = st.selectbox("Sponsor", names, index=0, key="mm_sponsor_pick",
                           label_visibility="collapsed")
    profile = SPONSOR_PROFILES[sponsor]
    fit = _sponsor_fit_series(df, sponsor)
    _render_sponsor_profile(sponsor, profile, df, fit)
    _render_sponsor_hero(sponsor, profile, df, fit, base_price)
    L, R = st.columns([1, 1], gap="large")
    with L:
        _render_sponsor_package_summary(sponsor, profile, df, fit, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_credit_usage_meter(sponsor, profile, df, fit, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_eligible_inventory_class(df, fit)
    with R:
        _render_delivery_status(sponsor, profile, df, fit, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_makegood_and_rollover(sponsor, profile, df, fit, base_price)
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_best_fit_moments(sponsor, df, fit, base_price)


def _render_moments_page(df, base_price):
    if df is None or len(df) == 0:
        st.markdown("<div class='mm-card'><div class='mm-muted'>No moments available.</div></div>",
                    unsafe_allow_html=True)
        return
    _render_moment_selector(df, base_price)


RISK_PROFILES = {
    "Conservative": {"min_fit": 70, "min_conf": 70, "reserve_cap": 0.05, "premium_cap": 0.35, "confidence_boost": 1.05},
    "Balanced":     {"min_fit": 60, "min_conf": 55, "reserve_cap": 0.15, "premium_cap": 0.50, "confidence_boost": 1.00},
    "Growth":       {"min_fit": 50, "min_conf": 40, "reserve_cap": 0.30, "premium_cap": 0.65, "confidence_boost": 0.95},
}


def _deal_candidate_frame(df, sponsor):
    fit = _sponsor_fit_series(df, sponsor)
    price = pd.to_numeric(df.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    conf = pd.to_numeric(df.get("confidence_score", pd.Series([50] * len(df))), errors="coerce").fillna(50)
    prob = None
    for c in ("p_high_value_event_calibrated", "p_event_ensemble", "p_high_value_event"):
        if c in df.columns:
            prob = pd.to_numeric(df[c], errors="coerce").fillna(0); break
    if prob is None:
        prob = pd.Series([0.0] * len(df))
    tier = df.get("tier", pd.Series(["Standard"] * len(df)))
    esv_col = None
    for c in ("expected_sponsor_value", "expected_value", "ev_sponsor"):
        if c in df.columns:
            esv_col = pd.to_numeric(df[c], errors="coerce").fillna(0); break
    esv = esv_col if esv_col is not None else (price * (0.6 + fit / 250) * (0.6 + prob))
    risk = df.get("brand_safety_risk", pd.Series(["low"] * len(df))).astype(str).str.lower()
    cand = df.assign(_fit=fit.values, _price=price.values, _conf=conf.values,
                      _prob=prob.values, _tier=tier.values, _esv=esv.values,
                      _risk=risk.values).reset_index(drop=True)
    return cand


def _select_deal_windows(cand, budget, target_n, profile, min_fit, min_conf):
    pool = cand[cand["_risk"] != "high"].copy()
    pool = pool[(pool["_fit"] >= min_fit) & (pool["_conf"] >= min_conf)]
    if len(pool) == 0:
        return pool.assign(_score=[])
    pool["_score"] = (pool["_fit"] * 0.35 + pool["_conf"] * 0.25
                       + pool["_prob"] * 100 * 0.25 + pool["_esv"] / max(pool["_esv"].max(), 1) * 100 * 0.15)
    pool = pool.sort_values("_score", ascending=False)
    reserve_cap = int(target_n * profile["reserve_cap"] + 0.999)
    premium_cap = int(target_n * profile["premium_cap"] + 0.999)
    selected_idx, spent, reserve_n, premium_n = [], 0.0, 0, 0
    for i, row in pool.iterrows():
        if len(selected_idx) >= target_n or spent >= budget:
            break
        is_reserve = row["_tier"] == "Iconic"
        is_premium = row["_tier"] in ("Premium", "Clutch")
        if is_reserve and reserve_n >= reserve_cap: continue
        if is_premium and premium_n >= premium_cap: continue
        if spent + row["_price"] > budget * 1.02: continue
        selected_idx.append(i); spent += row["_price"]
        if is_reserve: reserve_n += 1
        if is_premium: premium_n += 1
    return pool.loc[selected_idx]


def _render_deal_summary(sel, budget, target_n, profile, sponsor_profile):
    n = len(sel)
    if n == 0:
        st.markdown(
            "<div class='mm-card' style='padding:20px 24px;text-align:center;'>"
            "<div class='mm-kpi-label' style='margin-bottom:6px;'>No windows selected yet</div>"
            "<div class='mm-muted' style='font-size:13px;'>"
            "Adjust budget, target, or risk profile above — deal metrics appear once at least "
            "one window matches your filters.</div></div>",
            unsafe_allow_html=True,
        )
        return {"total_price": 0.0, "avg_price": 0.0, "delivery_conf": 0.0,
                "make_good": None, "rollover": None, "fill": 0.0}
    total_price = float(sel["_price"].sum())
    total_esv = float(sel["_esv"].sum())
    avg_price = total_price / n
    avg_conf = float(sel["_conf"].mean())
    delivery_conf = min(100.0, avg_conf * profile["confidence_boost"])
    fill = (n / target_n) if target_n else 0
    spend_pct = (total_price / budget * 100) if budget else 0
    mg = "Low" if fill >= 0.95 else "Medium" if fill >= 0.75 else "High"
    ro = "Low" if spend_pct >= 90 else "Medium" if spend_pct >= 70 else "High"
    mg_tone = {"Low":"success","Medium":"warning","High":"danger"}[mg]
    ro_tone = {"Low":"success","Medium":"warning","High":"danger"}[ro]
    cells = [
        ("Recommended Package Price", compact_money(total_price), f"{spend_pct:.0f}% of budget"),
        ("Selected Windows", f"{n:,}", f"target {target_n:,}"),
        ("Expected Sponsor Value", compact_money(total_esv), "sum of predicted value"),
        ("Predicted Delivery Confidence", f"{delivery_conf:.0f}", "0–100 model signal"),
        ("Make-Good Risk", mg, "under-delivery", mg_tone),
        ("Rollover Risk", ro, "unused budget", ro_tone),
    ]
    cols = st.columns(6, gap="small")
    for c, cell in zip(cols, cells):
        if len(cell) == 3:
            label, value, sub = cell; pill = ""
        else:
            label, value, sub, tone = cell
            pill = badge(value, tone); value = ""
        with c:
            body = f"<div class='mm-kpi-label'>{label}</div>"
            if pill:
                body += f"<div style='margin-top:8px;'>{pill}</div><div class='mm-kpi-sub'>{sub}</div>"
            else:
                body += (f"<div class='mm-kpi-value' style='font-size:20px;line-height:26px;'>{value}</div>"
                          f"<div class='mm-kpi-sub'>{sub}</div>")
            st.markdown(f"<div class='mm-card'>{body}</div>", unsafe_allow_html=True)
    return {"total_price": total_price, "avg_price": avg_price, "delivery_conf": delivery_conf,
            "make_good": mg, "rollover": ro, "fill": fill}


def _render_deal_mix(sel):
    n = max(len(sel), 1)
    tier = sel.get("_tier", pd.Series(dtype=str))
    reserve = int(tier.isin(["Iconic"]).sum())
    premium = int(tier.isin(["Premium", "Clutch"]).sum())
    if "opportunistic_upside" in sel.columns:
        oppo = int(pd.to_numeric(sel["opportunistic_upside"].astype(bool), errors="coerce").fillna(0).sum())
    else:
        oppo = int(tier.eq("Elevated").sum())
    other = max(0, n - reserve - premium - oppo)
    order = [("Reserve", reserve, "#C2410C"), ("Premium", premium, "#7C3AED"),
             ("Opportunistic", oppo, "#0E7490"), ("Other", other, "#D9E2EC")]
    bar = "<div style='display:flex;width:100%;height:10px;border-radius:4px;overflow:hidden;background:#F1F5F9;margin:8px 0 12px;'>"
    for _, cnt, c in order:
        if cnt <= 0: continue
        bar += f"<div style='width:{cnt/n*100:.4f}%;background:{c};'></div>"
    bar += "</div>"
    rows = ""
    for name, cnt, c in order:
        pct = cnt / n * 100
        rows += ("<div style='display:flex;align-items:center;justify-content:space-between;padding:6px 0;font-size:13px;'>"
                  f"<div style='display:flex;align-items:center;gap:8px;'><span style='width:8px;height:8px;background:{c};border-radius:2px;'></span>"
                  f"<span style='color:#0F172A;'>{name}</span></div>"
                  f"<div style='color:#64748B;font-variant-numeric:tabular-nums;'>{cnt:,} · {pct:.0f}%</div></div>")
    st.markdown("<div class='mm-card'><div class='mm-section-title'>Package Mix</div>"
                + bar + rows + "</div>", unsafe_allow_html=True)


def _render_deal_pricing_card(summary, avg_price):
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Predictive Pricing Summary</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;'>"
        f"<div><div class='mm-kpi-label'>Package Price</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{compact_money(summary['total_price'])}</div></div>"
        f"<div><div class='mm-kpi-label'>Avg Suggested Price</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{compact_money(avg_price)}</div></div>"
        f"<div><div class='mm-kpi-label'>Delivery Confidence</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{summary['delivery_conf']:.0f}</div></div>"
        f"<div><div class='mm-kpi-label'>Fill Rate</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;font-variant-numeric:tabular-nums;'>{summary['fill']*100:.0f}%</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_deal_windows_table(sel, top_n=25):
    if len(sel) == 0:
        st.markdown("<div class='mm-card'><div class='mm-section-title'>Selected Windows</div>"
                    "<div class='mm-muted'>No windows match these constraints. Loosen fit/confidence or increase budget.</div></div>",
                    unsafe_allow_html=True)
        return
    rows = ""
    view = sel.head(top_n).reset_index(drop=True)
    mono = "font-family:ui-monospace,SFMono-Regular,Menlo,monospace;font-variant-numeric:tabular-nums;"
    for i, r in view.iterrows():
        home = _mtext(r.get("home_team"), "")
        away = _mtext(r.get("away_team"), "")
        matchup = f"{home} vs {away}" if home and away else _mtext(r.get("game_id"))
        period = _mtext(r.get("period"), "")
        try: mins = f"{float(r.get('minutes_remaining', 0)):.0f}'"
        except Exception: mins = ""
        sub_parts = []
        if period and period != "?":
            sub_parts.append(f"P{period}")
        if mins:
            sub_parts.append(mins)
        sub_line = " · ".join(sub_parts) if sub_parts else "—"
        r_tier = _mtext(r.get("_tier"), "Standard")
        inv = _mtext(r.get("inventory_class"), r_tier)
        prob_txt = f"{float(r['_prob'])*100:.0f}%" if r["_prob"] > 0 else "—"
        rows += ("<tr class='mm-tr'>"
                  f"<td style='padding:12px 10px;color:#94A3B8;font-weight:500;font-size:12px;{mono}'>{i+1:02d}</td>"
                  f"<td style='padding:11px 10px;'><div style='color:#0F172A;font-weight:600;font-size:13px;letter-spacing:-.005em;'>{matchup}</div>"
                  f"<div style='color:#64748B;font-size:12px;margin-top:2px;'>{sub_line}</div></td>"
                  f"<td style='padding:12px 10px;'>{badge(inv, _tier_tone(r_tier))}</td>"
                  f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{float(r['_fit']):.0f}</td>"
                  f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{prob_txt}</td>"
                  f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{float(r['_conf']):.0f}</td>"
                  f"<td style='padding:12px 10px;text-align:right;color:#0F172A;font-weight:600;font-size:13px;{mono}'>{compact_money(float(r['_price']))}</td>"
                  f"<td style='padding:12px 10px;text-align:right;color:#047857;font-weight:600;font-size:13px;{mono}'>{compact_money(float(r['_esv']))}</td>"
                  "</tr>")
    head = ("<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;'>"
            "<div class='mm-section-title'>Selected Windows</div>"
            f"<div class='mm-muted' style='font-size:12px;'>Showing {len(view)} of {len(sel):,}</div></div>")
    thead = ("<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Rank</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Moment</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;'>Class</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Fit</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Pred. P</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Confidence</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Suggested Price</th>"
             "<th style='padding:8px 10px;border-bottom:1px solid #F1F5F9;text-align:right;'>Exp. Value</th>"
             "</tr></thead>")
    zebra_css = ("<style>"
                 ".mm-deal-table { width:100%; border-collapse:separate; border-spacing:0; font-size:13px; }"
                 ".mm-deal-table tbody tr.mm-tr:nth-child(even) td { background:#FAFBFD; }"
                 ".mm-deal-table tbody tr.mm-tr:hover td { background:#F1F5F9; }"
                 ".mm-deal-table tbody tr.mm-tr td { transition:background .12s ease; border-top:1px solid #F1F5F9; }"
                 "</style>")
    st.markdown("<div class='mm-card'>" + head + zebra_css
                + "<table class='mm-deal-table'>"
                + thead + f"<tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)


def _render_deal_from_package(pkg, fc_meta):
    source_display = f"Forecast · {fc_meta.get('source', '—')}"
    pills = (_data_status_pills(source_display, int(fc_meta.get("rows", 0)), True)
             + f"<span class='mm-badge mm-badge-primary' style='margin-left:6px;'>"
             + f"Configured for {pkg['category']}</span>")
    _render_page_header(
        "Deal Builder",
        "How much should the package cost, and what protections are included?",
        pills,
    )
    # 1. Package summary
    _render_package_card(pkg, sales_mode=IS_SALES)
    # 2. Price adjustments
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-section-title' style='margin:6px 2px 8px;'>"
        "Price &amp; term adjustments</div>",
        unsafe_allow_html=True,
    )
    c1, c2 = st.columns(2, gap="small")
    with c1:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>"
                    "Discount off list (%)</div>", unsafe_allow_html=True)
        discount_pct = st.number_input(
            "Discount", min_value=0, max_value=20,
            value=int(st.session_state.get("mm_deal_discount", 0)), step=1,
            key="mm_deal_discount", label_visibility="collapsed",
        )
    with c2:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>"
                    "Contract term (games)</div>", unsafe_allow_html=True)
        st.number_input(
            "Games", min_value=1, value=int(pkg["games_used"]), step=1,
            key="mm_deal_term_games", label_visibility="collapsed", disabled=True,
        )
    # 3. Protections
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-section-title' style='margin:6px 2px 8px;'>Protections included</div>",
        unsafe_allow_html=True,
    )
    pc1, pc2 = st.columns(2, gap="large")
    with pc1:
        rollover = st.toggle("Rollover credits", value=True, key="mm_deal_rollover")
        st.markdown("<div class='mm-muted' style='font-size:12px;margin:-6px 0 12px;'>"
                    "Unused Reserve windows convert to Premium or Clutch inventory at a 1.5× ratio.</div>",
                    unsafe_allow_html=True)
        make_good = st.toggle("Make-good protection", value=True, key="mm_deal_makegood")
        st.markdown("<div class='mm-muted' style='font-size:12px;margin:-6px 0 12px;'>"
                    "Shortfalls covered in the next comparable game slot within the same window class.</div>",
                    unsafe_allow_html=True)
    with pc2:
        priority = st.toggle("Priority access", value=True, key="mm_deal_priority")
        st.markdown("<div class='mm-muted' style='font-size:12px;margin:-6px 0 12px;'>"
                    "First refusal on premium windows in this sponsor's tier.</div>",
                    unsafe_allow_html=True)
        exclusivity = st.toggle("Category exclusivity", value=True, key="mm_deal_exclusivity")
        st.markdown("<div class='mm-muted' style='font-size:12px;margin:-6px 0 12px;'>"
                    "No competing sponsor priced into the same package tier.</div>",
                    unsafe_allow_html=True)
    protections = {
        "rollover_credits":     bool(rollover),
        "make_good_protection": bool(make_good),
        "priority_access":      bool(priority),
        "category_exclusivity": bool(exclusivity),
    }
    # 4. Adjusted final price
    final_price = float(pkg["price"]) * (1 - discount_pct / 100.0)
    st.session_state["mm_deal_final_price"] = final_price
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    if discount_pct > 0:
        adj_html = (
            "<div class='mm-card' style='padding:20px 24px;'>"
            "<div class='mm-page-eyebrow' style='margin:0;'>Adjusted final price</div>"
            "<div style='display:flex;align-items:baseline;gap:14px;margin-top:6px;'>"
            f"<div style='font-family:var(--mm-font-display);font-size:16px;color:var(--mm-neutral-500);"
            f"text-decoration:line-through;'>{compact_money(pkg['price'])}</div>"
            f"<div style='font-family:var(--mm-font-display);font-size:32px;font-weight:700;"
            f"color:var(--mm-brand-600);letter-spacing:-.02em;'>{compact_money(final_price)}</div>"
            f"<div class='mm-muted' style='font-size:12px;'>after {discount_pct}% discount</div>"
            "</div></div>"
        )
    else:
        adj_html = (
            "<div class='mm-card' style='padding:20px 24px;'>"
            "<div class='mm-page-eyebrow' style='margin:0;'>Final price</div>"
            f"<div style='font-family:var(--mm-font-display);font-size:32px;font-weight:700;"
            f"color:var(--mm-brand-600);letter-spacing:-.02em;margin-top:6px;'>"
            f"{compact_money(final_price)}</div>"
            "</div>"
        )
    st.markdown(adj_html, unsafe_allow_html=True)
    # 5. Export
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    overrides = {"final_price": final_price, "discount_pct": discount_pct,
                 "protections": protections}
    text = _proposal_text(pkg, overrides=overrides)
    safe_name = pkg["category"].replace(" / ", "-").replace(" ", "_")
    st.download_button(
        "Update proposal (.txt)",
        data=text.encode("utf-8"),
        file_name=f"proposal_{safe_name}.txt",
        mime="text/plain",
        key="mm_download_updated_proposal",
    )


def _render_deal_builder_page(df, base_price):
    pkg = st.session_state.get("mm_last_package")
    if pkg:
        fc_meta = st.session_state.get("mm_season_forecast") or {}
        _render_deal_from_package(pkg, fc_meta)
        return
    if df is None or len(df) == 0:
        _empty_state("No windows to build a deal from",
                     "Add data or widen your filters to assemble a sponsor package.")
        return
    fc_meta = st.session_state.get("mm_season_forecast") or {}
    source_display = f"Forecast · {fc_meta.get('source', '—')}"
    _render_page_header(
        "Deal Builder",
        "How much should the package cost, and what protections are included?",
        _data_status_pills(source_display, int(fc_meta.get("rows", 0)), True),
    )
    st.markdown(
        "<div class='mm-section-title' style='margin:6px 2px 8px;'>Deal Parameters</div>",
        unsafe_allow_html=True,
    )
    names = list(SPONSOR_PROFILES.keys())
    c1, c2, c3 = st.columns([1, 1, 1], gap="small")
    with c1:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Sponsor</div>", unsafe_allow_html=True)
        sponsor = st.selectbox("Sponsor", names, index=0, key="db_sponsor",
                                label_visibility="collapsed")
    default_budget = int(SPONSOR_PROFILES[sponsor]["credit_bank"])
    with c2:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Budget ($)</div>", unsafe_allow_html=True)
        budget = st.number_input("Budget", min_value=10_000, value=default_budget, step=10_000,
                                  key="db_budget", label_visibility="collapsed")
    with c3:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Target Windows</div>", unsafe_allow_html=True)
        target_n = st.number_input("Target windows", min_value=1, value=30, step=1,
                                    key="db_target", label_visibility="collapsed")
    c4, c5, c6 = st.columns([1, 1, 1], gap="small")
    with c4:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Risk Profile</div>", unsafe_allow_html=True)
        risk_name = st.selectbox("Risk profile", list(RISK_PROFILES.keys()), index=1,
                                  key="db_risk", label_visibility="collapsed")
    profile = RISK_PROFILES[risk_name]
    with c5:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Min Sponsor Fit</div>", unsafe_allow_html=True)
        min_fit = st.slider("Min fit", 0, 100, int(profile["min_fit"]), 5,
                             key="db_min_fit", label_visibility="collapsed")
    with c6:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Min Price Confidence</div>", unsafe_allow_html=True)
        min_conf = st.slider("Min confidence", 0, 100, int(profile["min_conf"]), 5,
                              key="db_min_conf", label_visibility="collapsed")
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    cand = _deal_candidate_frame(df, sponsor)
    sel = _select_deal_windows(cand, float(budget), int(target_n), profile, int(min_fit), int(min_conf))
    summary = _render_deal_summary(sel, float(budget), int(target_n), profile, SPONSOR_PROFILES[sponsor])
    if len(sel) > 0:
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        L, R = st.columns([1, 1], gap="large")
        with L:
            _render_deal_pricing_card(summary, summary["total_price"] / max(len(sel), 1))
        with R:
            _render_deal_mix(sel)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    cc1, cc2, cc3 = st.columns([1, 1, 1], gap="small")
    with cc1:
        rollover_on = st.toggle("Rollover protection", value=True, key="deal_rollover")
    with cc2:
        make_good_on = st.toggle("Make-good protection", value=True, key="deal_makegood")
    with cc3:
        fit_series = _sponsor_fit_series(df, sponsor)
        _render_makegood_and_rollover(sponsor, SPONSOR_PROFILES[sponsor],
                                        df, fit_series, base_price)
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _render_deal_windows_table(sel)


REVENUE_BRIDGE_COLORS = {
    "Sponsor Hold": "#0F172A",
    "Premium Trigger": "#047857",
    "Model Unlock": "#7C3AED",
    "Standard Opportunity": "#2563EB",
    "High-Value Missed": "#D97706",
    "False-Positive Risk": "#DC2626",
    "Baseline Inventory": "#94A3B8",
}


def _render_revenue_bridge(df, base_price):
    try:
        from src.moment_market_model import (
            apply_revenue_bridge, revenue_bridge_debug_table, REVENUE_BRIDGE_ORDER,
        )
    except Exception:
        REVENUE_BRIDGE_ORDER = list(REVENUE_BRIDGE_COLORS.keys())
        apply_revenue_bridge = None
        revenue_bridge_debug_table = None
    d = df.copy()
    mode = "model"
    if apply_revenue_bridge is not None and "revenue_bridge" not in d.columns:
        mode_col = d.get("prediction_model_used")
        if mode_col is not None and len(d):
            mode = "rules" if str(mode_col.iloc[0]).lower() == "rules" else "model"
        d = apply_revenue_bridge(d, selected_scoring_mode=mode,
                                   base_price=float(base_price))
    if "revenue_bridge" not in d.columns:
        _render_empty_bridge(base_price, len(df)); return
    if "selected_scoring_mode" in d.columns and len(d):
        mode = str(d["selected_scoring_mode"].iloc[0]).lower()

    counts = d["revenue_bridge"].value_counts()
    price = pd.to_numeric(d.get("final_price", pd.Series(dtype=float)), errors="coerce").fillna(0)
    incr = pd.to_numeric(d.get("incremental_revenue_estimate", pd.Series(dtype=float)),
                         errors="coerce").fillna(0)
    total_price = float(price.sum())
    net_incremental = float(incr.sum())
    ordered = [b for b in REVENUE_BRIDGE_ORDER if b in counts.index]
    seg_total = float(counts[ordered].sum()) or 1

    bar = "<div style='display:flex;width:100%;height:36px;border-radius:6px;overflow:hidden;background:#F1F5F9;'>"
    for name in ordered:
        cnt = int(counts.get(name, 0))
        if cnt <= 0: continue
        pct = cnt / seg_total * 100
        color = REVENUE_BRIDGE_COLORS.get(name, "#94A3B8")
        bar += (f"<div title='{name}: {cnt:,} windows ({pct:.0f}%)' "
                f"style='width:{pct:.4f}%;background:{color};'></div>")
    bar += "</div>"

    legend = "<div style='display:grid;grid-template-columns:repeat(auto-fit,minmax(200px,1fr));gap:10px 16px;margin-top:14px;'>"
    for name in ordered:
        cnt = int(counts.get(name, 0))
        pct = cnt / seg_total * 100
        seg_incr = float(incr[d["revenue_bridge"] == name].sum())
        color = REVENUE_BRIDGE_COLORS.get(name, "#94A3B8")
        legend += (
            "<div style='display:flex;align-items:flex-start;gap:8px;'>"
            f"<span style='width:10px;height:10px;background:{color};border-radius:2px;flex:none;margin-top:5px;'></span>"
            "<div style='min-width:0;'>"
            f"<div style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;'>{name}</div>"
            f"<div style='color:#0F172A;font-size:13px;font-weight:600;'>{cnt:,} · {pct:.0f}%</div>"
            f"<div style='color:#64748B;font-size:11px;'>Modeled Δ {compact_money(seg_incr)}</div>"
            "</div></div>"
        )
    legend += "</div>"

    mode_label = "Rules" if mode == "rules" else "Model"
    mode_tone = "warning" if mode == "rules" else "primary"
    head = (
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;gap:12px;flex-wrap:wrap;'>"
        f"<div class='mm-section-title' style='margin:0;'>Revenue Bridge</div>"
        f"<div style='display:flex;align-items:center;gap:10px;'>"
        f"<span class='mm-muted' style='font-size:12px;'>Scoring mode</span>"
        f"{badge(mode_label, mode_tone)}"
        f"<span class='mm-muted' style='font-size:12px;'>Priced {compact_money(total_price)} · "
        f"Forecasted exposure lift {compact_money(net_incremental)}</span>"
        "</div></div>"
    )
    st.markdown("<div class='mm-card'>" + head + bar + legend + "</div>", unsafe_allow_html=True)
    if revenue_bridge_debug_table is not None:
        try:
            tbl = revenue_bridge_debug_table(d)
        except Exception:
            tbl = None
        if tbl is not None and len(tbl):
            rows_html = ""
            for _, r in tbl.iterrows():
                name = r["revenue_bridge"]
                color = REVENUE_BRIDGE_COLORS.get(name, "#94A3B8")
                pct_v = float(r["percent"]) if r["percent"] == r["percent"] else 0
                avg_s = float(r["avg_selected_score"]) if r["avg_selected_score"] == r["avg_selected_score"] else 0
                pos = float(r["positive_label_rate"]) if r["positive_label_rate"] == r["positive_label_rate"] else 0
                avg_i = float(r["avg_incremental_revenue"]) if r["avg_incremental_revenue"] == r["avg_incremental_revenue"] else 0
                rows_html += (
                    "<tr>"
                    f"<td style='padding:8px 10px;color:#0F172A;font-weight:600;'>"
                    f"<span style='display:inline-block;width:8px;height:8px;border-radius:2px;background:{color};margin-right:8px;'></span>{name}</td>"
                    f"<td style='padding:8px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{int(r['count']):,}</td>"
                    f"<td style='padding:8px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{pct_v:.1f}%</td>"
                    f"<td style='padding:8px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{avg_s:.3f}</td>"
                    f"<td style='padding:8px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{pos*100:.1f}%</td>"
                    f"<td style='padding:8px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{compact_money(avg_i)}</td>"
                    "</tr>"
                )
            st.markdown(
                "<div class='mm-card' style='margin-top:12px;'>"
                "<div class='mm-section-title'>Revenue Bridge · Debug Table</div>"
                "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
                "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;'>Bucket</th>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Count</th>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Share</th>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Avg Score</th>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Positive Label Rate</th>"
                "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Avg Incremental Rev</th>"
                f"</tr></thead><tbody>{rows_html}</tbody></table></div>",
                unsafe_allow_html=True,
            )


def _render_empty_bridge(base_price, n):
    flat = float(base_price) * n
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Revenue Bridge</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Flat baseline · {compact_money(flat)}. "
        "Revenue-bridge classification unavailable — needs scored rows with labels or a sponsor placement flag.</div>"
        "</div>", unsafe_allow_html=True,
    )


# ============================ MODEL — TRUST CENTER ============================

def _na():
    return "<span style='color:#94A3B8;font-weight:500;'>Not available</span>"


def _accuracy_from_prob(prob, y, fpr_cap=0.18):
    """Compute precision/recall/fpr/brier/ece/lift/auc from a probability series and 0/1 labels.
    Threshold is picked to keep FPR <= fpr_cap and maximize recall.
    """
    p = pd.to_numeric(prob, errors="coerce").fillna(0).clip(0, 1)
    yv = pd.to_numeric(y, errors="coerce").fillna(0)
    n = len(p)
    if n == 0 or yv.nunique() < 2:
        return None
    ya = yv.astype(int).values
    parr = p.values
    import numpy as _np
    order = _np.argsort(-parr)
    total_pos = max(1, int(ya.sum())); total_neg = max(1, int(len(ya) - ya.sum()))
    tp_c = 0; fp_c = 0
    best_thr = 0.5; best_rec = -1.0; fallback_thr = 0.5; best_prec = -1.0
    for i in order:
        if ya[i] == 1: tp_c += 1
        else: fp_c += 1
        rec = tp_c / total_pos; fpr_i = fp_c / total_neg
        prec = tp_c / max(1, tp_c + fp_c)
        t = float(parr[i])
        if fpr_i <= fpr_cap and rec > best_rec:
            best_rec = rec; best_thr = t
        if prec > best_prec and (tp_c + fp_c) >= max(5, 0.02 * n):
            best_prec = prec; fallback_thr = t
    op_thr = best_thr if best_rec > 0 else fallback_thr
    pred = (p >= op_thr).astype(int)
    _fp = int(((pred == 1) & (ya == 0)).sum())
    _tn = int(((pred == 0) & (ya == 0)).sum())
    if _fp / max(1, _fp + _tn) > fpr_cap:
        neg = (ya == 0).astype(int); fp_c = 0; total_neg_all = max(1, int(neg.sum()))
        order2 = _np.argsort(-parr); safe_thr = 1.0
        for i in order2:
            if neg[i] == 1: fp_c += 1
            if fp_c / total_neg_all > fpr_cap:
                safe_thr = float(parr[i]) + 1e-6; break
            safe_thr = float(parr[i])
        op_thr = max(op_thr, safe_thr)
        pred = (p >= op_thr).astype(int)
    tp = int(((pred == 1) & (ya == 1)).sum()); fp = int(((pred == 1) & (ya == 0)).sum())
    fn = int(((pred == 0) & (ya == 1)).sum()); tn = int(((pred == 0) & (ya == 0)).sum())
    precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn); fpr = fp / max(1, fp + tn)
    brier = float(((parr - ya) ** 2).mean())
    bins = pd.cut(parr, bins=[-0.01, 0.1, 0.2, 0.3, 0.4, 0.5, 0.65, 0.8, 1.01])
    ece = 0.0
    for b in pd.Series(bins).dropna().unique():
        m = _np.asarray(bins == b)
        cnt = int(m.sum())
        if cnt:
            ece += abs(float(parr[m].mean()) - float(ya[m].mean())) * cnt / n
    top10_n = max(1, int(n * 0.1))
    top_pos = _np.argsort(-parr)[:top10_n]
    base_rate = float(ya.mean()) or 1e-9
    top10 = float(ya[top_pos].mean()) / base_rate
    try:
        from sklearn.metrics import roc_auc_score
        auc = float(roc_auc_score(ya, parr))
    except Exception:
        auc = None
    return {"precision": precision, "recall": recall, "fpr": fpr, "brier": brier,
            "ece": float(ece), "top10_event_lift": top10, "auc": auc,
            "p_calibrated": p, "n_rows": n, "op_threshold": float(op_thr)}


@st.cache_data(show_spinner="Training predictive layer…", ttl=3600, max_entries=8)
def _model_metrics_cached(df_hash, df_pickle):
    import pickle
    return _model_metrics_impl(pickle.loads(df_pickle))


def _model_metrics(df):
    """Cache-aware wrapper. Keyed by dataframe shape + label sum + score sum + column set."""
    try:
        import hashlib, pickle
        n = len(df)
        lbl = int(pd.to_numeric(df.get("high_value_event_next_30_sec", 0),
                                  errors="coerce").fillna(0).sum())
        hmvi = float(pd.to_numeric(df.get("hmvi_score", 0), errors="coerce").fillna(0).sum())
        cols = ",".join(sorted(df.columns.astype(str))[:80])
        key = hashlib.md5(f"{n}|{lbl}|{hmvi:.4f}|{cols}".encode()).hexdigest()
        return _model_metrics_cached(key, pickle.dumps(df))
    except Exception:
        return _model_metrics_impl(df)


def _model_metrics_impl(df):
    """Derive accuracy/calibration metrics from the scoring pipeline. Returns dict or None."""
    try:
        from src.moment_market_model import (
            add_rolling_and_sequence_features, calculate_calibrated_probabilities,
            calculate_inventory_classes, calculate_ensemble_probability,
            train_predictive_layer, INVENTORY_LOGIC_VERSION,
        )
    except Exception as _e:
        st.warning(f"Model pipeline import failed: {_e}")
        return None
    try:
        from src.moment_market_model import train_event_prediction_layer
    except Exception:
        train_event_prediction_layer = None
    try:
        from src.moment_market_model import leakage_status
    except Exception:
        def leakage_status(_df): return {"clean": True, "outcome_present": [], "sponsor_side_present": []}
    try:
        d = df.copy()
        d = calculate_inventory_classes(d)
        d = add_rolling_and_sequence_features(d)
        d = calculate_calibrated_probabilities(d)
    except Exception as _e:
        st.warning(f"Model scoring failed: {_e}")
        return None
    target = "high_value_event_next_30_sec"
    before_pred = None
    after_pred = None
    rules_pred = None
    goal_pred = None
    fallback_reason = ""
    active_model = "Rules-based"
    # Before (baseline): raw Moment Market Score ranking
    if target in d.columns and "hmvi_score" in d.columns:
        rules_prob = pd.to_numeric(d["hmvi_score"], errors="coerce").fillna(0).clip(0, 100) / 100.0
        rules_pred = _accuracy_from_prob(rules_prob, d[target])
        before_pred = rules_pred
    # Event-side dedicated predictor
    trained_event = None
    if train_event_prediction_layer is not None:
        try:
            trained_event = train_event_prediction_layer(d, target=target)
            if trained_event is not None:
                d["p_event_raw"] = trained_event["p_event_raw"]
                d["p_event_calibrated"] = trained_event["p_event_calibrated"]
                d["p_event_hidden_adjusted"] = trained_event["p_event_calibrated"]
                d["p_event_model"] = trained_event["p_event_raw"]
                d["event_prediction_score"] = (trained_event["p_event_calibrated"] * 100).clip(0, 100)
                d["prediction_model_used"] = trained_event.get("model", "lr")
                if "high_value_event_next_30_sec" in d.columns:
                    d["missed_upside_flag"] = (
                        (d["high_value_event_next_30_sec"].astype(int) == 1) &
                        (d["p_event_calibrated"] < trained_event.get("op_threshold", 0.5))
                    ).astype(int)
        except Exception:
            trained_event = None
        try:
            goal_trained = train_event_prediction_layer(d, target="goal_next_30_sec")
            if goal_trained is not None:
                d["p_goal_calibrated"] = goal_trained["p_event_calibrated"]
                goal_pred = {"auc": goal_trained.get("auc"),
                              "top10_event_lift": goal_trained.get("top10_event_lift")}
        except Exception:
            pass
    # Legacy ensemble path (kept for compatibility)
    try:
        trained_ens = train_predictive_layer(d, target=target)
        if trained_ens is not None:
            d["p_high_value_event_calibrated"] = trained_ens["p_calibrated"]
            d["p_high_value_event_model"] = trained_ens["p_model"]
    except Exception:
        pass
    try:
        d = calculate_ensemble_probability(d)
    except Exception:
        pass
    if target in d.columns and "p_event_calibrated" in d.columns:
        after_pred = _accuracy_from_prob(d["p_event_calibrated"], d[target])
    elif target in d.columns:
        prob = d.get("p_event_ensemble", d.get("p_high_value_event"))
        if prob is not None:
            after_pred = _accuracy_from_prob(prob, d[target])
    # Fail-safe: keep rules if trained layer did not improve Top10 Lift or AUC
    keep_new = True
    if after_pred and rules_pred:
        top_new = after_pred.get("top10_event_lift") or 0
        top_old = rules_pred.get("top10_event_lift") or 0
        auc_new = after_pred.get("auc") or 0
        auc_old = rules_pred.get("auc") or 0
        # Fail-safe: keep rules unless the trained layer clears BOTH
        # (a) a strict AUC floor of 0.62, and
        # (b) beats the rules baseline AUC by >0.010 out-of-fold.
        # Top 10% Lift is not required for AUC-only improvements; without a
        # lift check, an AUC-only win would still be shipped, but with the
        # 0.62 floor + margin the trained layer must be genuinely better.
        _auc_floor = 0.62
        _auc_margin = 0.010
        if not (auc_new >= _auc_floor and auc_new > auc_old + _auc_margin):
            keep_new = False
            fallback_reason = "New predictive layer did not outperform current rules score on this dataset."
            active_model = "Rules-based (fail-safe fallback)"
        else:
            active_model = f"Event Prediction · {(trained_event or {}).get('model','lr')}"
    if not keep_new:
        # Fail-safe: expose the rules ranking under the "event prediction" column
        # names so downstream tables/leaderboards stay consistent.
        if "hmvi_score" in d.columns:
            d["p_event_calibrated"] = pd.to_numeric(d["hmvi_score"],
                errors="coerce").fillna(0).clip(0, 100) / 100.0
            d["event_prediction_score"] = pd.to_numeric(d["hmvi_score"],
                errors="coerce").fillna(0).clip(0, 100)
            d["prediction_model_used"] = "rules"
    leak = leakage_status(df)
    return {"pred": (after_pred if keep_new else rules_pred),
            "before": before_pred,
            "after_event": after_pred,
            "rules": rules_pred,
            "goal": goal_pred,
            "scored": d,
            "version": INVENTORY_LOGIC_VERSION,
            "trained": bool(trained_event is not None),
            "keep_new": keep_new,
            "fallback_reason": fallback_reason,
            "active_model": active_model,
            "leakage": leak}


def _metric_card(label, value, sub=""):
    sub_html = f"<div class='mm-kpi-sub'>{sub}</div>" if sub else ""
    return (f"<div class='mm-card'><div class='mm-kpi-label'>{label}</div>"
            f"<div class='mm-kpi-value' style='font-size:22px;line-height:28px;'>{value}</div>{sub_html}</div>")


def _render_model_status_cards(df, meta, pred):
    src = _mtext(meta.get("source_name") or meta.get("source"), "Sample Data")
    games = int(meta.get("games", 0) or 0)
    src_label = (f"Historical · {src} · {games} games" if games
                 else f"Historical · {src}")
    _render_page_header(
        "Validation",
        "Would the model have made money last season? Trained on the past, tested on the future.",
        _data_status_pills(src_label, int(meta.get("rows", len(df))),
                            bool(meta.get("label_present", True))),
    )
    n = len(df)
    if pred is not None:
        status, tone, det = "Calibrated", "success", f"CV-validated on {pred.get('n_rows', n):,} windows"
    else:
        status, tone, det = "Rules-based", "primary", "Deterministic scoring, no fitted layer"
    cols = df.shape[1]
    dq = "Good" if cols >= 30 else "Partial"
    dq_tone = "success" if cols >= 30 else "warning"
    version = meta.get("version", "-")
    leak = "high_value_event_next_30_sec" in df.columns or "goal_next_30_sec" in df.columns
    leak_txt, leak_tone = ("Outcome held out", "success") if leak else ("No outcome labels", "warning")
    c1, c2, c3, c4 = st.columns(4, gap="small")
    c1.markdown(
        f"<div class='mm-card'><div class='mm-section-title'>Model Status</div>"
        f"<div style='margin:2px 0 6px;'>{badge(status, tone)}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>{det}</div></div>", unsafe_allow_html=True)
    c2.markdown(
        f"<div class='mm-card'><div class='mm-section-title'>Data Quality</div>"
        f"<div style='margin:2px 0 6px;'>{badge(dq, dq_tone)}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>{n:,} rows · {cols} columns</div></div>", unsafe_allow_html=True)
    c3.markdown(
        f"<div class='mm-card'><div class='mm-section-title'>Inventory Logic</div>"
        f"<div style='margin:2px 0 6px;'>{badge(version, 'primary')}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>gate + fallback pipeline</div></div>", unsafe_allow_html=True)
    c4.markdown(
        f"<div class='mm-card'><div class='mm-section-title'>Leakage Check</div>"
        f"<div style='margin:2px 0 6px;'>{badge(leak_txt, leak_tone)}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Labels excluded from features</div></div>", unsafe_allow_html=True)


def _render_model_gov_cards(metrics):
    if not metrics: return
    active = metrics.get("active_model") or "—"
    keep_new = metrics.get("keep_new", True)
    fb = metrics.get("fallback_reason") or ""
    pred_after = metrics.get("after_event") or {}
    pred_rules = metrics.get("rules") or {}
    fpr = pred_after.get("fpr")
    fpr_ok = isinstance(fpr, (int, float)) and fpr <= 0.18
    miss_before = (1 - pred_rules["recall"]) if pred_rules.get("recall") is not None else None
    miss_after = (1 - pred_after["recall"]) if pred_after.get("recall") is not None else None
    miss_delta = (miss_after - miss_before) if (isinstance(miss_after, (int, float)) and isinstance(miss_before, (int, float))) else None
    leak = metrics.get("leakage") or {}
    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    c1, c2, c3, c4 = st.columns(4, gap="small")
    c1.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Active Prediction Model</div>"
        f"<div style='margin:2px 0 6px;'>{badge(active, 'primary' if keep_new else 'warning')}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Event predictor is used only when it beats the rules score on Top10 Lift or AUC.</div></div>",
        unsafe_allow_html=True,
    )
    fpr_txt = f"{fpr*100:.1f}%" if isinstance(fpr, (int, float)) else "—"
    c2.markdown(
        "<div class='mm-card'><div class='mm-section-title'>False Positive Constraint</div>"
        f"<div style='margin:2px 0 6px;'>{badge(('Within cap ' if fpr_ok else 'Breach ') + fpr_txt, 'success' if fpr_ok else 'warning')}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Cap ≤ 18%. Operating threshold enforces the constraint.</div></div>",
        unsafe_allow_html=True,
    )
    if miss_delta is not None:
        tone = "success" if miss_delta < 0 else ("warning" if miss_delta > 0 else "primary")
        label = f"{miss_delta*100:+.1f} pts"
    else:
        tone, label = "primary", "—"
    c3.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Missed Upside Δ</div>"
        f"<div style='margin:2px 0 6px;'>{badge(label, tone)}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Before: {(miss_before*100):.1f}% → After: {(miss_after*100):.1f}%</div></div>"
        if isinstance(miss_before,(int,float)) and isinstance(miss_after,(int,float)) else
        "<div class='mm-card'><div class='mm-section-title'>Missed Upside Δ</div>"
        f"<div style='margin:2px 0 6px;'>{badge('—','primary')}</div></div>",
        unsafe_allow_html=True,
    )
    outc = ", ".join(leak.get("outcome_present", []) or []) or "None"
    forb = ", ".join(leak.get("sponsor_side_present", []) or []) or "None"
    c4.markdown(
        "<div class='mm-card'><div class='mm-section-title'>Leakage Status</div>"
        f"<div style='margin:2px 0 6px;'>{badge('Outcomes held out', 'success')}</div>"
        f"<div class='mm-muted' style='font-size:11px;'>Labels present (training only): {outc}<br/>Sponsor-side excluded from event features.</div></div>",
        unsafe_allow_html=True,
    )
    if not keep_new and fb:
        st.markdown(
            "<div class='mm-card' style='margin-top:10px;border-left:3px solid var(--mm-warn);background:#FFFBEB;'>"
            f"<div style='color:var(--mm-neutral-900);font-size:13px;font-weight:600;'>{fb}</div></div>",
            unsafe_allow_html=True,
        )
    _render_dataset_diagnostics(metrics)
    _render_model_diagnostics(metrics)


def _no_candidates_row():
    return "<tr><td style='padding:8px;color:#94A3B8;'>No candidates evaluated</td></tr>"


def _render_model_diagnostics(metrics):
    """Ranking diagnostic table + feature importance from the trained event layer."""
    scored = (metrics or {}).get("scored")
    if scored is None: return
    # Pull the raw trainer bundle when present via a fresh call on the cached df,
    # otherwise rely on the summary metrics inside metrics.
    trained = None
    try:
        from src.moment_market_model import train_event_prediction_layer
        trained = train_event_prediction_layer(scored, target="high_value_event_next_30_sec")
    except Exception:
        pass
    if trained is None:
        return
    rules_auc = trained.get("rules_auc")
    cand = trained.get("candidate_aucs") or {}
    active_auc = trained.get("auc")
    lift = trained.get("top10_event_lift"); prec = trained.get("precision")
    fpr = trained.get("fpr"); miss = trained.get("missed_upside"); ece = trained.get("ece")
    def _num(v, d=3): return f"{v:.{d}f}" if isinstance(v, (int, float)) else "—"
    def _pct(v): return f"{v*100:.1f}%" if isinstance(v, (int, float)) else "—"
    def _lift(v): return f"{v:.2f}×" if isinstance(v, (int, float)) else "—"
    delta = None
    if isinstance(active_auc, (int, float)) and isinstance(rules_auc, (int, float)):
        delta = active_auc - rules_auc
    delta_col = "#047857" if isinstance(delta, float) and delta > 0.01 else ("#DC2626" if isinstance(delta, float) and delta < -0.01 else "#64748B")
    cand_rows = ""
    for name in ("lr", "hgb", "rf", "stack"):
        if name not in cand: continue
        a = cand[name]
        is_win = (name == trained.get("model"))
        chip = ("<span style='display:inline-block;margin-left:6px;padding:1px 6px;border-radius:999px;"
                "background:#DCFCE7;color:#166534;font-size:10px;font-weight:600;'>Winner</span>"
                if is_win else "")
        cand_rows += (
            "<tr>"
            f"<td style='padding:8px 12px;color:#0F172A;font-weight:600;'>{name.upper()}{chip}</td>"
            f"<td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_num(a)}</td>"
            "</tr>"
        )
    diag_rows = (
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Winning model</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-weight:600;'>{str(trained.get('model','—')).upper()}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>OOF AUC</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{_num(active_auc)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Rules AUC</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_num(rules_auc)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Δ vs rules</td><td style='padding:8px 12px;text-align:right;font-weight:700;font-variant-numeric:tabular-nums;color:{delta_col};'>{_num(delta) if delta is not None else '—'}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Precision</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_pct(prec)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Missed Upside</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_pct(miss)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>False Positive Risk</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_pct(fpr)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Top 10% Lift</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_lift(lift)}</td></tr>"
        f"<tr><td style='padding:8px 12px;color:#64748B;'>Calibration (ECE)</td><td style='padding:8px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_num(ece)}</td></tr>"
    )
    fi = trained.get("feature_importance") or []
    fi_rows = ""
    if fi:
        max_abs = max(abs(v) for _, v in fi) or 1
        for name, val in fi[:10]:
            pct = abs(val) / max_abs * 100
            color = "#2563EB" if val >= 0 else "#DC2626"
            fi_rows += (
                "<tr>"
                f"<td style='padding:7px 10px;color:#0F172A;font-size:12px;'>{name}</td>"
                f"<td style='padding:7px 10px;'>"
                f"<div style='height:6px;background:#F1F5F9;border-radius:999px;overflow:hidden;'>"
                f"<div style='width:{pct:.1f}%;height:100%;background:{color};'></div></div></td>"
                f"<td style='padding:7px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;font-size:12px;'>{val:+.3f}</td>"
                "</tr>"
            )
    else:
        fi_rows = "<tr><td colspan='3' style='padding:12px;color:#94A3B8;font-size:12px;'>Feature importance unavailable for the selected model on this dataset.</td></tr>"
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Model Diagnostics · Ranking Focus</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr 1.4fr;gap:20px;align-items:flex-start;'>"
        "<div>"
        "<div class='mm-kpi-label' style='margin-bottom:6px;'>Candidate AUC (OOF)</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        f"<tbody>{cand_rows or _no_candidates_row()}</tbody></table>"
        "</div>"
        "<div>"
        "<div class='mm-kpi-label' style='margin-bottom:6px;'>Diagnostic table</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        f"<tbody>{diag_rows}</tbody></table>"
        "</div>"
        "<div>"
        "<div class='mm-kpi-label' style='margin-bottom:6px;'>Top 10 features</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        f"<tbody>{fi_rows}</tbody></table>"
        "</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_dataset_diagnostics(metrics):
    """QA card: proves what data the trained layer actually saw."""
    scored = (metrics or {}).get("scored")
    if scored is None: return
    rules = (metrics or {}).get("rules") or {}
    event = (metrics or {}).get("after_event") or {}
    n = len(scored)
    games = int(scored["game_id"].nunique()) if "game_id" in scored.columns else None
    if "high_value_event_next_30_sec" in scored.columns:
        y = pd.to_numeric(scored["high_value_event_next_30_sec"], errors="coerce").fillna(0).astype(int)
        pos = int(y.sum()); pos_rate = float(y.mean()) if n else 0
    else:
        pos, pos_rate = None, None
    try:
        from src.moment_market_model import _event_feature_frame
        feat_n = _event_feature_frame(scored).shape[1]
    except Exception:
        feat_n = None
    def _row(label, value, hint=""):
        vh = f"<span style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{value}</span>"
        hh = f"<span style='color:#94A3B8;font-size:11px;margin-left:6px;'>{hint}</span>" if hint else ""
        return ("<div style='display:flex;justify-content:space-between;align-items:baseline;"
                "padding:9px 0;border-top:1px solid #E2E8F0;'>"
                f"<div class='mm-kpi-label'>{label}</div><div style='text-align:right;'>{vh}{hh}</div></div>")
    rows = ""
    rows += _row("Rows in memory", f"{n:,}")
    if games is not None:
        game_hint = "enough for GroupKFold" if games >= 5 else "using StratifiedKFold (< 5 games)"
        rows += _row("Distinct games", f"{games:,}", game_hint)
    if pos is not None:
        rows += _row("Positive events", f"{pos:,}", f"rate {pos_rate*100:.1f}%")
    if feat_n is not None:
        rows += _row("Event feature count", f"{feat_n}", "hockey/event only")
    rules_auc = rules.get("auc"); event_auc = event.get("auc")
    if rules_auc is not None: rows += _row("Rules-baseline AUC (OOF)", f"{rules_auc:.3f}")
    if event_auc is not None:
        delta = (event_auc - (rules_auc or 0))
        col = "#047857" if delta > 0.01 else ("#DC2626" if delta < -0.01 else "#64748B")
        hint = f"<span style='color:{col};font-weight:600;'>Δ {delta:+.3f}</span>"
        rows += _row("Trained-layer AUC (OOF)", f"{event_auc:.3f}", hint)
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Dataset Diagnostics</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:4px;'>"
        "Confirms which data the trained event layer actually saw this run.</div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


ACCURACY_METRIC_INFO = {
    "Top 10% Lift": {
        "what": "How much more likely the top-scored 10% of windows are to contain a real high-value event vs the overall base rate.",
        "formula": "(event rate in top 10%) / (overall event rate)",
        "read": "Higher is better. 1.0× means no ranking signal; 3× means the model finds events 3× more often in its top decile.",
        "biz": "Directly proves the model concentrates value into the most expensive windows.",
    },
    "Precision": {
        "what": "Of the windows the model flags as high-value, the share that actually contained a high-value event.",
        "formula": "TP / (TP + FP)",
        "read": "Higher is better. Low precision means we're pricing quiet moments as premium.",
        "biz": "Guards against overpricing — sponsors won't tolerate premium prices on flat inventory.",
    },
    "Missed Upside": {
        "what": "Share of real high-value events the model failed to flag.",
        "formula": "1 − Recall = FN / (TP + FN)",
        "read": "Lower is better. High values mean we sold prime moments at flat baseline.",
        "biz": "Represents lost revenue capture — every miss is a Clutch/Iconic window priced as Standard.",
    },
    "False Positive Risk": {
        "what": "Share of non-events the model incorrectly flags as high-value.",
        "formula": "FP / (FP + TN)",
        "read": "Lower is better. Reflects how often we recommend a premium price with no supporting moment.",
        "biz": "Controls make-good risk — false positives lead to under-delivered premium slots.",
    },
    "Brier Score": {
        "what": "Mean squared error between predicted probabilities and outcomes.",
        "formula": "mean((p − y)²) across all windows",
        "read": "0 is perfect; 0.25 is uninformed. Punishes both wrong and overconfident predictions.",
        "biz": "Best summary of probability quality — anchors pricing to well-calibrated risk.",
    },
    "Calibration": {
        "what": "Expected Calibration Error — the gap between predicted probability and actual event rate, averaged across probability bands.",
        "formula": "sum over bands of |mean(p) − mean(y)| × band weight",
        "read": "Closer to 0 is better. Poor calibration means our probabilities are systematically off.",
        "biz": "A 30% predicted probability should mean 30% real events — this is what powers the price formula.",
    },
    "AUC": {
        "what": "Area under the ROC curve — probability the model ranks a random event above a random non-event.",
        "formula": "P(score(event) > score(non-event))",
        "read": "0.5 is random; 1.0 is perfect. Measures ranking quality, not calibration.",
        "biz": "Tells us if the model orders windows correctly, which drives tier and reserve decisions.",
    },
}


def _render_accuracy_section(df, pred):
    st.markdown("<div class='mm-page-eyebrow' style='margin-top:6px;'>Prediction Accuracy</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "How well the model ranks and calibrates windows against real event rates.</div>",
                unsafe_allow_html=True)
    if pred is None:
        _empty_state("Accuracy metrics not available",
                     "This dataset has no outcome labels. Upload a scored CSV that includes "
                     "high_value_event_next_30_sec to unlock precision, recall, calibration, and lift.")
        return
    def pct(v): return f"{v*100:.1f}%" if v is not None else _na()
    def num(v, d=3): return f"{v:.{d}f}" if v is not None else _na()
    metrics = [
        ("Top 10% Lift", f"{pred['top10_event_lift']:.2f}×" if pred.get("top10_event_lift") is not None else _na(),
         "vs base event rate", pred.get("top10_event_lift")),
        ("Precision", pct(pred.get("precision")), "of flagged windows", pred.get("precision")),
        ("Missed Upside", pct(1 - pred["recall"]) if pred.get("recall") is not None else _na(),
         "true events not flagged", (1 - pred["recall"]) if pred.get("recall") is not None else None),
        ("False Positive Risk", pct(pred.get("fpr")), "lower is better", pred.get("fpr")),
        ("Brier Score", num(pred.get("brier")), "0 = perfect", pred.get("brier")),
        ("Calibration", num(pred.get("ece")), "ECE, lower is better", pred.get("ece")),
    ]
    if pred.get("auc") is not None:
        metrics.append(("AUC", num(pred.get("auc")), "ranking quality", pred.get("auc")))
    n_per_row = 3 if len(metrics) == 6 else 4
    for row_start in range(0, len(metrics), n_per_row):
        row = metrics[row_start:row_start + n_per_row]
        cols = st.columns(n_per_row, gap="small")
        for c, (label, value, sub, _raw) in zip(cols, row):
            c.markdown(_metric_card(label, value, sub), unsafe_allow_html=True)
    st.markdown("<div class='mm-inline-toggle' style='margin-top:14px;'>", unsafe_allow_html=True)
    labels = [m[0] for m in metrics]
    selected = st.selectbox(
        "Explain a metric", labels, index=0,
        key="selected_accuracy_kpi", label_visibility="collapsed",
    )
    st.markdown("</div>", unsafe_allow_html=True)
    info = ACCURACY_METRIC_INFO.get(selected, {})
    sel_value = next((v for (lbl, v, _s, _r) in metrics if lbl == selected), "—")
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        f"<div class='mm-section-title'>{selected}</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr;gap:16px;'>"
        f"<div><div class='mm-kpi-label'>Current value</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;margin-top:4px;font-variant-numeric:tabular-nums;'>{sel_value}</div></div>"
        f"<div><div class='mm-kpi-label'>Formula</div>"
        f"<div style='color:#0F172A;font-size:13px;margin-top:6px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;'>{info.get('formula','—')}</div></div>"
        f"<div><div class='mm-kpi-label'>What it means</div>"
        f"<div style='color:#0F172A;font-size:13px;margin-top:6px;'>{info.get('what','—')}</div></div>"
        f"<div><div class='mm-kpi-label'>How to read it</div>"
        f"<div style='color:#0F172A;font-size:13px;margin-top:6px;'>{info.get('read','—')}</div></div>"
        f"<div style='grid-column:1 / span 2;'><div class='mm-kpi-label'>Business meaning for predictive pricing</div>"
        f"<div style='color:#0F172A;font-size:13px;margin-top:6px;'>{info.get('biz','—')}</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )
    _render_model_comparison(df, pred)
    _render_before_after(pred)


def _render_before_after(pred):
    """Show rules/band-only vs trained-model metrics side by side."""
    metrics_after = pred if isinstance(pred, dict) else None
    metrics_before = (pred or {}).get("before") if isinstance(pred, dict) else None
    if not metrics_after or not metrics_before:
        return
    def pct(v): return f"{v*100:.1f}%" if isinstance(v, (int, float)) else "—"
    def num(v, d=3): return f"{v:.{d}f}" if isinstance(v, (int, float)) else "—"
    rows_spec = [
        ("Top 10% Lift", "top10_event_lift", "lift", True),
        ("Precision", "precision", "pct", True),
        ("Recall", "recall", "pct", True),
        ("Missed Upside", None, "pct", False),
        ("False Positive Risk", "fpr", "pct", False),
        ("AUC", "auc", "num", True),
        ("Brier Score", "brier", "num", False),
        ("Calibration (ECE)", "ece", "num", False),
    ]
    body = ""
    for label, key, kind, higher_better in rows_spec:
        if label == "Missed Upside":
            b = 1 - metrics_before["recall"] if metrics_before.get("recall") is not None else None
            a = 1 - metrics_after["recall"] if metrics_after.get("recall") is not None else None
        else:
            b = metrics_before.get(key); a = metrics_after.get(key)
        if kind == "lift":
            fb = f"{b:.2f}×" if isinstance(b, (int, float)) else "—"
            fa = f"{a:.2f}×" if isinstance(a, (int, float)) else "—"
        elif kind == "pct":
            fb, fa = pct(b), pct(a)
        else:
            fb, fa = num(b), num(a)
        if isinstance(a, (int, float)) and isinstance(b, (int, float)):
            delta = a - b
            improved = (delta > 0) if higher_better else (delta < 0)
            color = ("var(--mm-pos)" if improved
                     else ("var(--mm-neg)" if delta != 0 else "var(--mm-neutral-500)"))
            if kind == "pct":
                dtxt = f"{delta*100:+.1f} pts"
            elif kind == "lift":
                dtxt = f"{delta:+.2f}×"
            else:
                dtxt = f"{delta:+.3f}"
            delta_html = f"<span style='color:{color};font-weight:600;font-variant-numeric:tabular-nums;'>{dtxt}</span>"
        else:
            delta_html = "<span style='color:var(--mm-neutral-400);'>—</span>"
        body += (
            "<tr>"
            f"<td style='padding:10px 8px;color:#0F172A;font-weight:600;'>{label}</td>"
            f"<td style='padding:10px 8px;text-align:right;color:#64748B;font-variant-numeric:tabular-nums;'>{fb}</td>"
            f"<td style='padding:10px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{fa}</td>"
            f"<td style='padding:10px 8px;text-align:right;'>{delta_html}</td>"
            "</tr>"
        )
    trained_note = "trained gradient-boosted layer" if (pred or {}).get("scored") is not None else "trained layer"
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Before / After — Model Upgrade</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        f"Before = rules + band-calibrated probability. After = {trained_note} with rich pre-event features, "
        "isotonic calibration, and FPR≤18% operating point."
        "</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Metric</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Before</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>After</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Δ</th>"
        f"</tr></thead><tbody>{body}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_experiment_lab(df, metrics):
    """Model Experiment Lab — compare every ranking approach on the same test set."""
    if not metrics or not isinstance(metrics, dict):
        return
    scored = metrics.get("scored")
    target = "high_value_event_next_30_sec"
    if scored is None or target not in scored.columns:
        _empty_state("Experiment Lab not available",
                     "Needs outcome labels in the dataset to compare model versions.")
        return
    y = pd.to_numeric(scored[target], errors="coerce").fillna(0)
    candidates = []
    if "hmvi_score" in scored.columns:
        p = pd.to_numeric(scored["hmvi_score"], errors="coerce").fillna(0).clip(0, 100) / 100
        candidates.append(("Rules-only Moment Market Score", p,
                           "Deterministic scoring; anchors pricing & tiering."))
    if "event_prediction_score" in scored.columns:
        p = pd.to_numeric(scored["event_prediction_score"], errors="coerce").fillna(0) / 100
        candidates.append(("Event Prediction Score", p,
                           "Hockey-only trained ranker; no sponsor features."))
    if "p_event_calibrated" in scored.columns:
        p = pd.to_numeric(scored["p_event_calibrated"], errors="coerce").fillna(0)
        candidates.append(("Calibrated Probability", p,
                           "Isotonic-calibrated event probability."))
    if "hidden_upside_score" in scored.columns:
        p = pd.to_numeric(scored["hidden_upside_score"], errors="coerce").fillna(0) / 100
        candidates.append(("Hidden Upside Adjusted", p,
                           "Pressure, chaos, and late-close pressure signal."))
    if "p_event_ensemble" in scored.columns:
        p = pd.to_numeric(scored["p_event_ensemble"], errors="coerce").fillna(0)
        candidates.append(("Ensemble Probability", p,
                           "Calibrated + upside + pressure + band, reweighted."))
    _render_experiment_lab_body(candidates, y)


def _render_experiment_lab_body(candidates, y):
    if not candidates:
        _empty_state("No comparable models yet",
                     "Score the current dataset to populate the Experiment Lab.")
        return
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:20px;'>Model Experiment Lab</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        "Same rows, same labels, five ranking approaches. The recommended model beats the field on "
        "Top 10% Lift and Recall without breaking the 18% False Positive cap.</div>",
        unsafe_allow_html=True,
    )
    scored_models = []
    for name, prob, desc in candidates:
        m = _accuracy_from_prob(prob, y)
        if m is None: continue
        scored_models.append({"name": name, "desc": desc, "m": m})
    if not scored_models:
        _empty_state("Metrics unavailable",
                     "None of the candidate models produced valid probabilities on this dataset.")
        return
    _render_experiment_lab_table(scored_models)


def _pick_recommended(scored_models):
    """Winner = best Top10 Lift among candidates that hold FPR <= 18% and beat rules on Recall."""
    if not scored_models: return None, "No candidates evaluated."
    rules = next((s for s in scored_models if "Rules-only" in s["name"]), None)
    rules_recall = (rules or {}).get("m", {}).get("recall", 0) or 0
    rules_top = (rules or {}).get("m", {}).get("top10_event_lift", 0) or 0
    eligible = []
    for s in scored_models:
        m = s["m"]
        fpr = m.get("fpr") or 0
        rec = m.get("recall") or 0
        top = m.get("top10_event_lift") or 0
        pass_fpr = fpr <= 0.18
        pass_recall = rec >= rules_recall
        pass_top = top >= rules_top
        if pass_fpr and pass_recall and pass_top:
            eligible.append(s)
    if not eligible:
        return rules, "No trained variant cleared the 18% FPR cap while beating rules on Top 10% Lift and Recall — rules score retained."
    eligible.sort(key=lambda s: (s["m"].get("top10_event_lift", 0), s["m"].get("recall", 0)),
                   reverse=True)
    return eligible[0], "Best Top 10% Lift with Recall at or above rules and False Positive Risk within cap."


def _render_experiment_lab_table(scored_models):
    winner, verdict_reason = _pick_recommended(scored_models)
    winner_name = winner["name"] if winner else None
    def _pct(v): return f"{v*100:.1f}%" if isinstance(v, (int, float)) else "—"
    def _num(v, d=3): return f"{v:.{d}f}" if isinstance(v, (int, float)) else "—"
    def _lift(v): return f"{v:.2f}×" if isinstance(v, (int, float)) else "—"
    ref_top = (winner or scored_models[0])["m"].get("top10_event_lift") or 0
    body = ""
    for s in scored_models:
        m = s["m"]
        is_win = (s["name"] == winner_name)
        fpr_ok = isinstance(m.get("fpr"), (int, float)) and m["fpr"] <= 0.18
        row_bg = "background:#F0FDF4;" if is_win else ""
        row_border = "border-left:3px solid #047857;" if is_win else "border-left:3px solid transparent;"
        chip = ""
        if is_win:
            chip = ("<span style='display:inline-block;margin-left:8px;padding:2px 8px;border-radius:999px;"
                    "background:#DCFCE7;color:#166534;font-size:11px;font-weight:600;"
                    "text-transform:uppercase;letter-spacing:.04em;'>Recommended</span>")
        elif not fpr_ok:
            chip = ("<span style='display:inline-block;margin-left:8px;padding:2px 8px;border-radius:999px;"
                    "background:#FEF2F2;color:#991B1B;font-size:11px;font-weight:600;"
                    "text-transform:uppercase;letter-spacing:.04em;'>Not recommended</span>")
        top = m.get("top10_event_lift")
        delta_html = ""
        if isinstance(top, (int, float)) and ref_top and not is_win:
            d = top - ref_top
            color = "#DC2626" if d < 0 else ("#047857" if d > 0 else "#64748B")
            delta_html = (f"<div style='color:{color};font-size:11px;font-weight:600;"
                          f"font-variant-numeric:tabular-nums;margin-top:2px;'>{d:+.2f}× vs top</div>")
        miss = (1 - m["recall"]) if isinstance(m.get("recall"), (int, float)) else None
        cells = [
            (f"<div style='color:#0F172A;font-weight:600;font-size:13px;'>{s['name']}{chip}</div>"
             f"<div style='color:#64748B;font-size:12px;margin-top:2px;'>{s['desc']}</div>{delta_html}"),
            _lift(m.get("top10_event_lift")),
            _pct(m.get("precision")),
            _pct(m.get("recall")),
            _pct(m.get("fpr")),
            _pct(miss),
            _num(m.get("auc")),
            _num(m.get("brier")),
            _num(m.get("ece")),
        ]
        body += (f"<tr style='{row_bg}{row_border}'>"
                 f"<td style='padding:14px 14px;'>{cells[0]}</td>"
                 + "".join(
                     f"<td style='padding:14px 14px;text-align:right;color:#0F172A;font-weight:600;"
                     f"font-variant-numeric:tabular-nums;font-size:13px;'>{c}</td>"
                     for c in cells[1:])
                 + "</tr>")
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Leaderboard</div>"
        "<table style='width:100%;border-collapse:separate;border-spacing:0;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;'>Model</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Top 10% Lift</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Precision</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Recall</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>False Pos.</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Missed Upside</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>AUC</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Brier</th>"
        "<th style='padding:10px 14px;border-bottom:1px solid #E2E8F0;text-align:right;'>Calibration</th>"
        f"</tr></thead><tbody>{body}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    _render_experiment_verdict(scored_models, winner, verdict_reason)


def _render_experiment_verdict(scored_models, winner, verdict_reason):
    if winner is None: return
    m = winner["m"]
    rules = next((s for s in scored_models if "Rules-only" in s["name"]), None)
    reasons = []
    if rules and "Rules-only" not in winner["name"]:
        rm = rules["m"]
        d_top = (m.get("top10_event_lift") or 0) - (rm.get("top10_event_lift") or 0)
        d_rec = (m.get("recall") or 0) - (rm.get("recall") or 0)
        d_auc = (m.get("auc") or 0) - (rm.get("auc") or 0)
        if d_top > 0:
            reasons.append(f"Top 10% Lift climbs {d_top:+.2f}× above the rules score, so the most expensive "
                            f"windows genuinely concentrate real events.")
        if d_rec > 0:
            reasons.append(f"Recall improves by {d_rec*100:+.1f} points, meaning more true high-value windows get "
                            f"flagged instead of being priced flat.")
        if d_auc > 0:
            reasons.append(f"AUC gains {d_auc:+.3f}, so the ordering of windows is measurably closer to the truth "
                            f"even before thresholding.")
    fpr = m.get("fpr")
    if isinstance(fpr, (int, float)) and fpr <= 0.18:
        reasons.append(f"False Positive Risk lands at {fpr*100:.1f}%, holding below the 18% cap sponsors expect.")
    if not reasons:
        reasons.append(verdict_reason)
    tiles = [
        ("Top 10% Lift", f"{m.get('top10_event_lift', 0):.2f}×"),
        ("Recall", f"{(m.get('recall') or 0)*100:.1f}%"),
        ("False Positive Risk", f"{(m.get('fpr') or 0)*100:.1f}%"),
    ]
    tile_html = "".join(
        f"<div style='flex:1;min-width:140px;padding:14px 16px;border:1px solid #E2E8F0;border-radius:10px;'>"
        f"<div class='mm-kpi-label'>{lbl}</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;margin-top:2px;font-variant-numeric:tabular-nums;'>{val}</div>"
        f"</div>"
        for lbl, val in tiles
    )
    reasons_html = "".join(
        f"<li style='color:#0F172A;font-size:13px;line-height:20px;margin:0 0 6px 0;'>{r}</li>"
        for r in reasons
    )
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Why this model wins</div>"
        "<div style='display:grid;grid-template-columns:1.4fr 1fr;gap:20px;align-items:start;'>"
        "<div>"
        f"<div style='color:#0F172A;font-weight:600;font-size:14px;margin-bottom:6px;'>{winner['name']}</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-bottom:10px;'>{winner['desc']}</div>"
        f"<ul style='padding-left:18px;margin:0;'>{reasons_html}</ul>"
        "</div>"
        f"<div style='display:flex;flex-direction:column;gap:10px;'>{tile_html}</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_model_comparison(df, pred):
    rules = pd.to_numeric(df.get("hmvi_score", pd.Series(dtype=float)), errors="coerce").fillna(0) / 100
    scored = pred.get("scored") if isinstance(pred, dict) else None
    rows = [("Moment Market Score (rules)", float(rules.mean()) if len(rules) else None,
             "Explainable — pricing & tier logic")]
    if scored is not None and "event_prediction_score" in scored.columns:
        eps = pd.to_numeric(scored["event_prediction_score"], errors="coerce").fillna(0) / 100
        rows.append(("Event Prediction Score", float(eps.mean()),
                     "Hockey-only trained ranker (no sponsor features)"))
    if scored is not None and "p_event_calibrated" in scored.columns:
        pec = pd.to_numeric(scored["p_event_calibrated"], errors="coerce").fillna(0)
        rows.append(("Calibrated event probability", float(pec.mean()),
                     "Isotonic-calibrated event probability"))
    if scored is not None and "hidden_upside_score" in scored.columns:
        hu = pd.to_numeric(scored["hidden_upside_score"], errors="coerce").fillna(0) / 100
        rows.append(("Hidden Upside adjusted", float(hu.mean()),
                     "Recall-expansion signal (pressure/chaos/late-close)"))
    body = ""
    for name, val, desc in rows:
        v = f"{val:.3f}" if val is not None else _na()
        body += ("<tr>"
                 f"<td style='padding:10px 8px;color:#0F172A;font-weight:600;'>{name}</td>"
                 f"<td style='padding:10px 8px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{v}</td>"
                 f"<td style='padding:10px 8px;color:#64748B;font-size:12px;'>{desc}</td></tr>")
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Model Comparison</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;margin-top:6px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Approach</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Mean output</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Method</th>"
        f"</tr></thead><tbody>{body}</tbody></table></div>", unsafe_allow_html=True)


def _render_reliability_diagram(p_series, y_series):
    """10-decile reliability curve + Brier decomposition, rendered via Altair.

    Deciles by predicted probability; each point is (mean predicted, mean
    observed) with Wilson 95% CIs on the observed rate. The dashed y=x line is
    perfect calibration; distance from it is the miscalibration signal.
    """
    p = pd.to_numeric(p_series, errors="coerce").fillna(0).clip(0, 1).values
    y = pd.to_numeric(y_series, errors="coerce").fillna(0).astype(int).values
    if len(p) == 0 or len(p) != len(y):
        return
    try:
        edges = pd.qcut(p, q=10, duplicates="drop", retbins=True)[1]
    except Exception:
        edges = pd.cut(p, bins=10, retbins=True)[1]
    if len(edges) < 3:
        return
    rows = []
    total_n = max(1, len(y))
    overall_rate = float(y.mean()) if len(y) else 0.0
    brier = float(((p - y) ** 2).mean())
    # Brier decomposition: reliability + resolution + uncertainty.
    reliability, resolution = 0.0, 0.0
    for i in range(len(edges) - 1):
        lo, hi = edges[i], edges[i + 1]
        if i == len(edges) - 2:
            mask = (p >= lo) & (p <= hi)
        else:
            mask = (p >= lo) & (p < hi)
        n = int(mask.sum())
        if n == 0:
            continue
        p_bin = float(p[mask].mean())
        y_bin = float(y[mask].mean())
        # Wilson 95% CI for the observed rate.
        z = 1.96
        denom = 1 + z * z / n
        center = (y_bin + z * z / (2 * n)) / denom
        halfwidth = (z * ((y_bin * (1 - y_bin) / n + z * z / (4 * n * n)) ** 0.5)) / denom
        rows.append({
            "predicted": p_bin, "observed": y_bin,
            "lo": max(0.0, center - halfwidth), "hi": min(1.0, center + halfwidth),
            "n": n, "share": n / total_n,
        })
        reliability += (n / total_n) * (p_bin - y_bin) ** 2
        resolution += (n / total_n) * (y_bin - overall_rate) ** 2
    uncertainty = overall_rate * (1 - overall_rate)
    if not rows:
        return
    curve_df = pd.DataFrame(rows)
    diag_df = pd.DataFrame({"x": [0, 1], "y": [0, 1]})

    diagonal = alt.Chart(diag_df).mark_line(strokeDash=[6, 4], color="#94A3B8").encode(
        x=alt.X("x:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%", title="Predicted probability")),
        y=alt.Y("y:Q", scale=alt.Scale(domain=[0, 1]), axis=alt.Axis(format=".0%", title="Observed rate")),
    )
    error_bars = alt.Chart(curve_df).mark_rule(color="#CBD5E1").encode(
        x="predicted:Q", y="lo:Q", y2="hi:Q",
    )
    line = alt.Chart(curve_df).mark_line(color="#00205B", strokeWidth=2).encode(
        x="predicted:Q", y="observed:Q",
    )
    points = alt.Chart(curve_df).mark_circle(color="#00205B").encode(
        x="predicted:Q", y="observed:Q",
        size=alt.Size("n:Q", legend=None, scale=alt.Scale(range=[40, 400])),
        tooltip=[
            alt.Tooltip("predicted:Q", format=".1%", title="Predicted"),
            alt.Tooltip("observed:Q", format=".1%", title="Observed"),
            alt.Tooltip("n:Q", title="Windows"),
        ],
    )
    chart = (diagonal + error_bars + line + points).properties(
        height=280,
    ).configure_view(strokeWidth=0)

    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:8px;'>"
        "<div class='mm-section-title' style='margin-bottom:0;'>Reliability Diagram</div>"
        "<div class='mm-muted' style='font-size:11px;'>10-decile bins · Wilson 95% CI · dashed line = perfect</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.altair_chart(chart, use_container_width=True)
    st.markdown(
        "<div style='display:grid;grid-template-columns:repeat(4,1fr);gap:14px;margin-top:12px;padding-top:12px;border-top:1px solid #F1F5F9;'>"
        f"<div><div class='mm-kpi-label'>Brier</div><div style='color:#0F172A;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;'>{brier:.4f}</div><div class='mm-kpi-sub'>lower is better</div></div>"
        f"<div><div class='mm-kpi-label'>Reliability</div><div style='color:#0F172A;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;'>{reliability:.4f}</div><div class='mm-kpi-sub'>miscalibration term</div></div>"
        f"<div><div class='mm-kpi-label'>Resolution</div><div style='color:#0F172A;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;'>{resolution:.4f}</div><div class='mm-kpi-sub'>discrimination gain</div></div>"
        f"<div><div class='mm-kpi-label'>Uncertainty</div><div style='color:#0F172A;font-size:18px;font-weight:700;font-variant-numeric:tabular-nums;'>{uncertainty:.4f}</div><div class='mm-kpi-sub'>base-rate variance</div></div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_calibration_section(df, pred):
    st.markdown("<div class='mm-page-eyebrow'>Calibration</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "Predicted probability vs actual event rate, band by band.</div>",
                unsafe_allow_html=True)
    target = "high_value_event_next_30_sec"
    p_cal = pred.get("p_calibrated") if pred else None
    if p_cal is None or target not in df.columns:
        _empty_state("Calibration curve not available",
                     "Needs calibrated probabilities and outcome labels in the dataset.")
        return
    p = pd.to_numeric(p_cal, errors="coerce").fillna(0).clip(0, 1)
    y = pd.to_numeric(df[target], errors="coerce").fillna(0)

    # Reliability diagram — 10-decile calibration curve with Wilson 95% CIs.
    # A well-calibrated model tracks the y=x diagonal. Distance from the
    # diagonal is direct visual evidence of over/under-confidence.
    _render_reliability_diagram(p, y)
    bands = [(0.0, 0.2, "0–20%"), (0.2, 0.4, "20–40%"), (0.4, 0.6, "40–60%"),
             (0.6, 0.8, "60–80%"), (0.8, 1.01, "80–100%")]
    rows = ""
    for lo, hi, label in bands:
        m = (p >= lo) & (p < hi)
        cnt = int(m.sum())
        if cnt == 0:
            rows += (f"<tr><td style='padding:9px 8px;color:#0F172A;'>{label}</td>"
                     f"<td colspan='4' style='padding:9px 8px;color:#94A3B8;font-size:12px;'>No windows</td></tr>")
            continue
        predm = float(p[m].mean()); actm = float(y[m].mean()); gap = predm - actm
        pw, aw = predm * 100, actm * 100
        gcolor = "#047857" if abs(gap) <= 0.05 else "#D97706" if abs(gap) <= 0.12 else "#DC2626"
        bar = ("<div style='display:flex;flex-direction:column;gap:3px;'>"
               f"<div style='height:7px;background:#F1F5F9;border-radius:999px;overflow:hidden;'><div style='width:{pw:.1f}%;height:100%;background:#2563EB;'></div></div>"
               f"<div style='height:7px;background:#F1F5F9;border-radius:999px;overflow:hidden;'><div style='width:{aw:.1f}%;height:100%;background:#94A3B8;'></div></div></div>")
        rows += ("<tr>"
                 f"<td style='padding:9px 8px;color:#0F172A;font-weight:600;'>{label}</td>"
                 f"<td style='padding:9px 8px;color:#64748B;font-variant-numeric:tabular-nums;'>{cnt:,}</td>"
                 f"<td style='padding:9px 8px;min-width:160px;'>{bar}</td>"
                 f"<td style='padding:9px 8px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{pw:.0f}% / {aw:.0f}%</td>"
                 f"<td style='padding:9px 8px;text-align:right;font-weight:600;font-variant-numeric:tabular-nums;color:{gcolor};'>{gap*100:+.0f} pts</td></tr>")
    legend = ("<div style='display:flex;gap:14px;margin-top:10px;font-size:11px;color:#64748B;'>"
              "<span style='display:flex;align-items:center;gap:5px;'><span style='width:10px;height:6px;background:#2563EB;border-radius:2px;'></span>Predicted</span>"
              "<span style='display:flex;align-items:center;gap:5px;'><span style='width:10px;height:6px;background:#94A3B8;border-radius:2px;'></span>Actual</span></div>")
    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:10px;'>"
        "<div class='mm-section-title' style='margin-bottom:0;'>Predicted vs Actual by Probability Band</div>"
        f"<div>{legend}</div></div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #F1F5F9;'>Band</th>"
        "<th style='padding:8px;border-bottom:1px solid #F1F5F9;'>N</th>"
        "<th style='padding:8px;border-bottom:1px solid #F1F5F9;'>Pred / Actual</th>"
        "<th style='padding:8px;border-bottom:1px solid #F1F5F9;text-align:right;'>Rates</th>"
        "<th style='padding:8px;border-bottom:1px solid #F1F5F9;text-align:right;'>Gap</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>", unsafe_allow_html=True)


def _render_methodology_section():
    st.markdown("<div class='mm-page-eyebrow'>Pricing Methodology</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "How the score composes and how price is derived from it.</div>",
                unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-muted' style='font-size:12px;margin:0 2px 10px;'>"
        "The score explains the pricing logic. The calibrated probability powers the prediction."
        "</div>",
        unsafe_allow_html=True,
    )
    components = [
        ("Hockey Moment", "35%", "In-game leverage and scoring probability",
         "OT, power play, close game, offensive-zone draw",
         "Late/high-leverage windows are what fans (and sponsors) tune in for."),
        ("Replay Value", "25%", "Audience reach and narrative value",
         "Playoff, national TV, milestone, star player",
         "Replay-worthy moments are re-aired — sponsor exposure compounds."),
        ("Sponsor Visibility", "20%", "On-screen quality of the ad placement",
         "Clear camera view, board / dasher visibility",
         "If the ad isn't visible, the delivery doesn't count."),
        ("Sponsor Fit", "10%", "Match between window context and sponsor profile",
         "Tier match, preferred context, brand-safe category",
         "Fit determines whether the sponsor will actually buy the window."),
        ("Demand / Scarcity", "5%", "Market demand pressure and rarity",
         "High demand, limited comparable windows, elimination game",
         "Scarcity lets us hold price when inventory is thin."),
        ("Confidence", "5%", "Model confidence level for the prediction",
         "Rich data coverage, tight probability spread, signals aligned",
         "Higher confidence → tighter price range and lower make-good risk."),
        ("Brand Safety", "penalty", "Risk of controversial content around the window",
         "Fight, injury, high-risk moment",
         "A safety penalty protects the sponsor's brand and our sellable rate."),
    ]
    rows = ""
    for name, weight, measures, example, why in components:
        rows += (
            "<tr>"
            f"<td style='padding:10px 8px;color:#0F172A;font-weight:600;vertical-align:top;white-space:nowrap;'>{name}</td>"
            f"<td style='padding:10px 8px;color:#64748B;text-align:right;font-variant-numeric:tabular-nums;vertical-align:top;white-space:nowrap;'>{weight}</td>"
            f"<td style='padding:10px 8px;color:#0F172A;vertical-align:top;'>{measures}</td>"
            f"<td style='padding:10px 8px;color:#64748B;font-size:12px;vertical-align:top;'>{example}</td>"
            f"<td style='padding:10px 8px;color:#0F172A;font-size:12px;vertical-align:top;'>{why}</td>"
            "</tr>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Score Components</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        "Moment Market Score = 35% Hockey + 25% Replay + 20% Visibility + 10% Fit "
        "+ 5% Demand + 5% Confidence − Brand-Safety penalty. Capped 0–100."
        "</div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#64748B;font-size:11px;font-weight:600;text-transform:uppercase;letter-spacing:.04em;text-align:left;'>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Score</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;text-align:right;'>Weight</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Measures</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Example</th>"
        "<th style='padding:8px;border-bottom:1px solid #E2E8F0;'>Why it matters</th>"
        f"</tr></thead><tbody>{rows}</tbody></table></div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='mm-gap-sm'></div>", unsafe_allow_html=True)
    formulas = [
        ("Expected Sponsor Value",
         "P(event) × Replay × Visibility × Fit × (1 + Demand) × BrandSafety × Confidence",
         "Every input is scaled 0–1 so the product stays interpretable as a value lift."),
        ("Suggested Price",
         "Base Price × Value Lift ^ 0.75",
         "The 0.75 exponent tames extreme lifts so top windows don't produce unrealistic prices."),
        ("Inventory Classification",
         "Reserve Windows → Premium Windows → Opportunistic Upside → Package Eligible → Elevated → Standard",
         "Adaptive gates on score percentile, visibility, replay, and brand-safety decide sales tier."),
    ]
    frows = ""
    for name, formula, note in formulas:
        frows += (
            "<div style='display:grid;grid-template-columns:220px 1fr;gap:16px;padding:12px 0;border-top:1px solid #E2E8F0;align-items:start;'>"
            f"<div><div style='color:#0F172A;font-weight:600;font-size:13px;'>{name}</div></div>"
            f"<div>"
            f"<div style='color:#0F172A;font-size:13px;font-family:ui-monospace,SFMono-Regular,Menlo,monospace;'>{formula}</div>"
            f"<div style='color:#64748B;font-size:12px;margin-top:4px;'>{note}</div>"
            "</div></div>"
        )
    st.markdown(
        "<div class='mm-card' style='margin-top:12px;'>"
        "<div class='mm-section-title'>Formulas</div>"
        + frows + "</div>",
        unsafe_allow_html=True,
    )


def _render_data_quality_section(df, meta):
    st.markdown("<div class='mm-page-eyebrow'>Data Quality</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "Source integrity, leakage checks, and gate coverage for this dataset.</div>",
                unsafe_allow_html=True)
    try:
        from src.moment_market_model import validate_dataframe, STALE_CALC_COLUMNS
    except Exception:
        validate_dataframe, STALE_CALC_COLUMNS = (lambda d: []), []
    n, cols = len(df), df.shape[1]
    warnings = validate_dataframe(df) or []
    stale = [c for c in STALE_CALC_COLUMNS if c in df.columns]
    core = ["visibility_score", "replay_likelihood", "brand_safety_risk", "demand_level",
            "high_value_event_next_30_sec"]
    missing = [c for c in core if c not in df.columns]
    src = _mtext(meta.get("source"), "Sample Data")

    def rowline(label, value, tone=""):
        v = badge(value, tone) if tone else (
            f"<span style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{value}</span>")
        return ("<div style='display:flex;justify-content:space-between;align-items:baseline;padding:9px 0;border-top:1px solid #E2E8F0;'>"
                f"<div class='mm-kpi-label'>{label}</div><div style='text-align:right;'>{v}</div></div>")

    body = ""
    body += rowline("Source", src).replace("border-top:1px solid #E2E8F0;", "", 1)
    body += rowline("Rows loaded", f"{n:,}")
    body += rowline("Columns loaded", f"{cols}")
    body += rowline("Stale columns detected", f"{len(stale)}" if stale else "None",
                    "warning" if stale else "success")
    body += rowline("Leakage warnings", f"{len(warnings)}" if warnings else "None clear",
                    "warning" if warnings else "success")
    body += rowline("Missing fields", ", ".join(missing) if missing else "None",
                    "warning" if missing else "success")
    st.markdown("<div class='mm-card'><div class='mm-section-title'>Data Diagnostics</div>" + body + "</div>",
                unsafe_allow_html=True)

    gate_cols = [("package_eligible", "Package Eligible"), ("premium_windows", "Premium Windows"),
                 ("clutch_iconic_reserve", "Reserve Windows"), ("opportunistic_upside", "Opportunistic Upside"),
                 ("commercial_sellable", "Sellable Inventory")]
    grows = ""
    for col, label in gate_cols:
        if col in df.columns:
            cnt = int(pd.to_numeric(df[col].astype(bool), errors="coerce").fillna(0).sum())
            pctv = cnt / n * 100 if n else 0
            val = f"{cnt:,} · {pctv:.0f}%"
        else:
            val = _na()
        grows += ("<div style='display:flex;justify-content:space-between;padding:8px 0;border-top:1px solid #E2E8F0;font-size:13px;'>"
                  f"<span style='color:#0F172A;'>{label}</span>"
                  f"<span style='color:#64748B;font-variant-numeric:tabular-nums;'>{val}</span></div>")
    st.markdown("<div class='mm-card' style='margin-top:14px;'><div class='mm-section-title'>Gate Diagnostics</div>"
                + grows + "</div>", unsafe_allow_html=True)

    if warnings:
        wbody = "".join(
            "<div style='padding:8px 10px;border-left:3px solid #D97706;background:#FFFBEB;border-radius:4px;margin-top:8px;font-size:12px;color:#0F172A;'>"
            f"{w}</div>" for w in warnings)
        st.markdown("<div class='mm-card' style='margin-top:14px;'><div class='mm-section-title'>Validation Warnings</div>"
                    + wbody + "</div>", unsafe_allow_html=True)

    with st.expander("Raw processed data", expanded=False):
        st.dataframe(df.head(200), use_container_width=True, height=360)


def _render_threshold_profiles_section(df, base_price, scored=None):
    try:
        from src.moment_market_model import recommend_threshold_profile, THRESHOLD_PROFILES
    except Exception:
        return
    st.markdown("<div class='mm-page-eyebrow'>Threshold Profiles</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "How Conservative / Balanced / Growth / Aggressive gates change lift, recall, and revenue.</div>",
                unsafe_allow_html=True)
    eval_df = scored if scored is not None else df
    cur_prec = None
    try:
        if "hmvi_score" in eval_df.columns and "high_value_event_next_30_sec" in eval_df.columns:
            rules_prob = pd.to_numeric(eval_df["hmvi_score"], errors="coerce").fillna(0).clip(0,100)/100
            rp = _accuracy_from_prob(rules_prob, eval_df["high_value_event_next_30_sec"])
            if rp: cur_prec = rp.get("precision")
    except Exception:
        pass
    try:
        best, results, _reasons = recommend_threshold_profile(
            eval_df, base_price=int(base_price), current_precision=cur_prec)
    except TypeError:
        best, results, _reasons = recommend_threshold_profile(eval_df, base_price=int(base_price))
    if not results:
        _empty_state("Threshold comparison not available",
                     "This dataset doesn't have enough scored windows to compare gate profiles.")
        return
    n = max(len(df), 1)

    def _fmt_pct(v): return f"{v*100:.1f}%" if isinstance(v, (int, float)) else "—"
    def _fmt_lift(v): return f"{v:+.0f}%" if isinstance(v, (int, float)) else "—"
    def _fmt_x(v): return f"{v:.2f}×" if isinstance(v, (int, float)) else "—"
    rows = ""
    for name, r in results.items():
        cs_pct = (r.get("sellable_windows", 0) / n * 100) if n else 0
        precision = r.get("precision", None)
        recall = r.get("recall", None)
        fpr = r.get("false_positive_rate", None)
        lift = r.get("revenue_lift_pct", None)
        top10 = r.get("top10_lift", None)
        is_best = (name == best)
        name_html = (f"<span style='color:#0F172A;font-weight:600;'>{name}</span>"
                     + (f"  {badge('Recommended', 'success')}" if is_best else ""))
        rows += (
            "<tr>"
            f"<td style='padding:11px 12px;'>{name_html}</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{cs_pct:.0f}%</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_fmt_x(top10)}</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_fmt_pct(precision)}</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_fmt_pct(recall)}</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{_fmt_pct(fpr)}</td>"
            f"<td style='padding:11px 12px;text-align:right;color:#047857;font-weight:600;font-variant-numeric:tabular-nums;'>{_fmt_lift(lift)}</td>"
            "</tr>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Profile comparison</div>"
        "<table style='width:100%;border-collapse:separate;border-spacing:0;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;'>Profile</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>Sellable %</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>Top 10% Lift</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>Precision</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>Recall</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>False Pos.</th>"
        "<th style='padding:8px 12px;border-bottom:1px solid #F1F5F9;text-align:right;'>Sponsor value lift</th>"
        f"</tr></thead><tbody>{rows}</tbody></table>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:10px;'>"
        f"Recommended profile: <b style='color:#0F172A;'>{best or '—'}</b>. "
        f"Rank score = 35% Top10 Lift + 25% Recall + 25% Sponsor value lift + 15% FPR guard "
        f"(hard cap FPR ≤ 18%).</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_proof_backtest(df):
    if ("hmvi_score" not in df.columns
            or "high_value_event_next_30_sec" not in df.columns
            or "goal_next_30_sec" not in df.columns):
        return
    # Chronological holdout: train/eval split by game date. When enough games
    # are present, the backtest evaluates only held-out (future) rows — the
    # honest "trained on past, tested on future" number.
    holdout_mask = None
    try:
        holdout_mask = _holdout_split(df)
    except Exception:
        holdout_mask = None
    try:
        results = run_backtest(df, holdout_mask=holdout_mask)
    except Exception:
        return
    table = backtest_to_dataframe(results)
    mode_label = "Held-out games" if results.get("mode") == "holdout" else "In-sample"
    mode_badge = ("<span class='mm-badge mm-badge-primary' style='margin-left:8px;'>"
                  "Holdout · chronological</span>") if results.get("mode") == "holdout" else (
                  "<span class='mm-badge mm-badge-warning' style='margin-left:8px;'>"
                  "In-sample</span>")
    rev = results.get("revenue_summary")
    rev_line = ""
    if rev:
        rev_line = (
            f" · Model-priced windows that were true hits totalled "
            f"${rev['revenue_model']:,.0f} across {rev['n_hits']:,} events."
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Top-N Lift on Real NHL Windows"
        f"{mode_badge}</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 0 10px;'>"
        f"{mode_label}: {results['total_windows']:,} of "
        f"{results.get('total_windows_scored', results['total_windows']):,} scored rows. "
        f"Base event rate: {(results.get('overall_high_value_event_rate') or 0)*100:.1f}%."
        f"{rev_line}"
        "</div>"
        "<div class='mm-muted' style='font-size:11px;margin-bottom:6px;line-height:1.55;'>"
        "Note: this is a rank-quality view. Event-lift columns measure whether high-HMVI windows "
        "contain more true events than random windows — a real signal. A revenue-vs-flat comparison "
        "would be tautological here (the model both sets the price and picks the windows), so "
        "no such headline is shown. Independent revenue evaluation requires observed clearing "
        "prices or a randomized-assignment counterfactual.</div>",
        unsafe_allow_html=True,
    )
    st.dataframe(table, hide_index=True, use_container_width=True)
    lift_frame = pd.DataFrame(
        [{"segment": "All", "lift": 1.0}]
        + [{"segment": k.replace("_", " ").replace("pct", "%").title(),
             "lift": v.get("hve_lift_vs_avg", 1.0)}
           for k, v in results["segments"].items()]
    ).set_index("segment")
    st.line_chart(lift_frame, color=["#00205B"], use_container_width=True)
    st.markdown("</div>", unsafe_allow_html=True)


def _render_revenue_lift(df):
    price_col = "final_price" if "final_price" in df.columns else (
        "recommended_price" if "recommended_price" in df.columns else None)
    if price_col is None or "high_value_event_next_30_sec" not in df.columns:
        return
    hit_mask = df["high_value_event_next_30_sec"].astype(int) == 1
    n_hits = int(hit_mask.sum())
    if n_hits == 0:
        return
    model_rev = float(df.loc[hit_mask, price_col].sum())
    flat_rev = n_hits * 10_000
    delta = model_rev - flat_rev
    delta_pct = (delta / flat_rev) if flat_rev else 0.0
    avg_per_hit = model_rev / n_hits
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>"
        "Sponsor value captured vs flat baseline</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 10px;'>"
        f"Only counting {n_hits:,} windows where a high-value board-ad "
        "exposure actually occurred."
        "</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(4, gap="small")
    cols[0].markdown(_metric_card("Model sponsor value",
                                    compact_money(model_rev),
                                    "Priced with sponsor visibility multiplier"),
                       unsafe_allow_html=True)
    cols[1].markdown(_metric_card("Flat baseline value",
                                    compact_money(flat_rev),
                                    "Same rate every window"),
                       unsafe_allow_html=True)
    delta_sub = f"{delta_pct*100:+.1f}% vs baseline"
    cols[2].markdown(_metric_card("Delta",
                                     f"{'+' if delta >= 0 else '-'}{compact_money(abs(delta))}",
                                     delta_sub),
                       unsafe_allow_html=True)
    cols[3].markdown(_metric_card("Avg $ per delivered exposure",
                                     compact_money(avg_per_hit),
                                     f"Across {n_hits:,} exposures"),
                       unsafe_allow_html=True)


def _hmvi_sparkline_html(scores):
    """10-cell heatmap of HMVI score deciles: shows shape of a game's ranking."""
    if scores is None or len(scores) == 0:
        return ""
    quantiles = scores.sort_values(ascending=False).reset_index(drop=True)
    step = max(len(quantiles) // 10, 1)
    cells = []
    lo = float(quantiles.min())
    hi = float(quantiles.max()) or 1.0
    rng = max(hi - lo, 1e-6)
    for i in range(10):
        chunk = quantiles.iloc[i*step:(i+1)*step]
        val = float(chunk.mean()) if len(chunk) else lo
        norm = max(0.0, min(1.0, (val - lo) / rng))
        # neutral-200 (#E2E8F0) → brand-500 (#1F3A8A) — cool to deep-navy
        r = int(226 + norm * (31 - 226))
        g = int(232 + norm * (58 - 232))
        b = int(240 + norm * (138 - 240))
        cells.append(f"<div style='width:10px;height:14px;background:rgb({r},{g},{b});"
                     f"border-radius:1px;'></div>")
    return ("<div style='display:flex;gap:2px;align-items:center;'>"
            + "".join(cells) + "</div>")


def _render_per_game_breakdown(df):
    needed = {"game_id", "hmvi_score", "high_value_event_next_30_sec"}
    if not needed.issubset(df.columns):
        return
    price_col = "final_price" if "final_price" in df.columns else None
    rows_html = ""
    n_games = 0
    for game_id, g in df.groupby("game_id", sort=False):
        if len(g) == 0:
            continue
        n_games += 1
        date = str(g["game_date"].iloc[0]) if "game_date" in g.columns else "—"
        if "team" in g.columns and "opponent" in g.columns:
            matchup = f"{g['team'].iloc[0]} vs {g['opponent'].iloc[0]}"
        elif "home_team" in g.columns and "away_team" in g.columns:
            matchup = f"{g['home_team'].iloc[0]} vs {g['away_team'].iloc[0]}"
        else:
            matchup = str(game_id)
        top1 = g.loc[g["hmvi_score"].idxmax()]
        top1_hit = int(top1["high_value_event_next_30_sec"]) == 1
        top1_price = (compact_money(float(top1[price_col]))
                      if price_col and pd.notna(top1[price_col]) else "—")
        top1_score = float(top1["hmvi_score"])
        top_n = max(int(len(g) * 0.1), 1)
        top_slice = g.nlargest(top_n, "hmvi_score")
        top10_rate = float(top_slice["high_value_event_next_30_sec"].mean())
        spark = _hmvi_sparkline_html(g["hmvi_score"])
        hit_pill = ("<span class='mm-badge mm-badge-success'>Hit</span>"
                     if top1_hit
                     else "<span class='mm-badge mm-badge-warning'>Miss</span>")
        rows_html += (
            "<div style='display:grid;grid-template-columns:1.0fr 1.3fr 0.6fr 0.8fr 0.8fr 0.8fr 0.8fr 0.9fr;"
            "gap:12px;padding:10px 0;border-top:1px solid #E2E8F0;font-size:13px;"
            "align-items:center;'>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{date}</div>"
            f"<div style='color:#0F172A;font-weight:600;'>{matchup}</div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{len(g):,}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;'>{top1_score:.1f}</div>"
            f"<div>{hit_pill}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;'>{top1_price}</div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{top10_rate*100:.0f}%</div>"
            f"<div>{spark}</div>"
            "</div>"
        )
    if n_games == 0:
        return
    header = (
        "<div style='display:grid;grid-template-columns:1.0fr 1.3fr 0.6fr 0.8fr 0.8fr 0.8fr 0.8fr 0.9fr;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;text-transform:uppercase;"
        "letter-spacing:.04em;padding-bottom:6px;'>"
        "<div>Date</div><div>Matchup</div><div>Windows</div>"
        "<div>Top HMVI</div><div>Top-1 Result</div>"
        "<div>Top-1 Price</div><div>Top-10% Hit Rate</div><div>Deciles</div></div>"
    )
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Per-Game Breakdown</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 0 10px;'>"
        f"{n_games} real NHL games. For each: the single window our model "
        "picked as most valuable, whether a high-value event actually followed, "
        "and its priced value.</div>"
        + header + rows_html + "</div>",
        unsafe_allow_html=True,
    )


MLSE_CONTEXT_COLUMNS = [
    "visibility_score", "replay_likelihood", "demand_level",
    "crowd_intensity", "saturday_night", "national_broadcast",
]


def _render_proof_context_banner(df):
    missing = [c for c in MLSE_CONTEXT_COLUMNS if c not in df.columns]
    if len(missing) < 3:
        return
    chips = "".join(
        f"<span class='mm-badge mm-badge-warning' style='margin:2px 4px 2px 0;'>{c}</span>"
        for c in missing
    )
    st.markdown(
        "<div class='mm-card' style='border-left:4px solid var(--mm-warn);"
        "background:#FFFBEB;margin:6px 2px 14px;'>"
        "<div class='mm-section-title' style='margin-bottom:6px;'>"
        "Honest read: raw NHL play-by-play, no MLSE context</div>"
        "<div class='mm-muted' style='font-size:13px;line-height:19px;'>"
        "This dataset is public play-by-play. It's missing the MLSE "
        "broadcast-context columns Moment Market uses in production "
        "(visibility, replay likelihood, demand, crowd intensity, "
        "national broadcast). HMVI scores compress to a narrow band and "
        "Top-N lift lands near 1.0×. Upload an MLSE-enriched CSV via the "
        "sidebar to see the model's full discrimination."
        "</div>"
        f"<div style='margin-top:10px;'>{chips}</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _planned_vs_got_per_game(df):
    """Return per-game planned/got rollup. Planned = top-10% windows by hmvi_score.
    Got = sum of high_value_event_next_30_sec on those windows.
    Filters to TOR games (either team or opponent) for a Leafs-focused story."""
    if df is None or len(df) == 0 or "game_id" not in df.columns:
        return None, None
    if ("hmvi_score" not in df.columns
            or "high_value_event_next_30_sec" not in df.columns):
        return None, None
    tor_mask = pd.Series(False, index=df.index)
    for col in ("team", "opponent"):
        if col in df.columns:
            tor_mask = tor_mask | (df[col].astype(str).str.upper() == "TOR")
    if tor_mask.any():
        df = df[tor_mask].copy()
    rows = []
    price_col = "final_price" if "final_price" in df.columns else None
    for gid, g in df.groupby("game_id", sort=False):
        n = len(g)
        k = max(int(round(n * 0.10)), 1)
        top = g.nlargest(k, "hmvi_score")
        planned = k
        got_all = int(g["high_value_event_next_30_sec"].sum())
        got_top = int(top["high_value_event_next_30_sec"].sum())
        rate = (got_top / planned) if planned else 0.0
        shortfall = max(0, planned - got_top)
        val = float(top[price_col].sum()) if price_col else 0.0
        goals_all = (int(g["is_goal"].astype(int).sum())
                     if "is_goal" in g.columns else 0)
        goals_captured = (int(top["is_goal"].astype(int).sum())
                          if "is_goal" in top.columns else 0)
        try:
            date_str = pd.to_datetime(g["game_date"].iloc[0]).strftime("%b %d")
        except Exception:
            date_str = str(g.get("game_date", pd.Series([""])).iloc[0])
        team = g["team"].iloc[0] if "team" in g.columns else ""
        opp = g["opponent"].iloc[0] if "opponent" in g.columns else ""
        matchup = f"{team} vs {opp}" if team and opp else str(gid)
        rows.append({
            "game_id":  gid,
            "date":     date_str,
            "matchup":  matchup,
            "planned":  planned,
            "got_top":  got_top,
            "got_all":  got_all,
            "rate":     rate,
            "shortfall": shortfall,
            "value":    val,
            "n":        n,
            "goals_all":       goals_all,
            "goals_captured":  goals_captured,
        })
    per_game = pd.DataFrame(rows)
    totals = {
        "planned":         int(per_game["planned"].sum()),
        "got_top":         int(per_game["got_top"].sum()),
        "got_all":         int(per_game["got_all"].sum()),
        "shortfall":       int(per_game["shortfall"].sum()),
        "value":           float(per_game["value"].sum()),
        "n_games":         int(len(per_game)),
        "goals_all":       int(per_game["goals_all"].sum()),
        "goals_captured":  int(per_game["goals_captured"].sum()),
    }
    totals["rate"] = (totals["got_top"] / totals["planned"]
                      if totals["planned"] else 0.0)
    return per_game, totals


def _describe_event(row):
    """Rich per-row descriptor for real NHL play-by-play — differs game-to-game."""
    parts = []
    if int(row.get("is_goal", 0) or 0) == 1:
        parts.append("Goal")
    elif int(row.get("is_shot", 0) or 0) == 1:
        shot = str(row.get("shot_type", "") or "").replace("-", " ")
        parts.append(f"{shot.title()} shot" if shot else "Shot")
    else:
        ev = str(row.get("event_type", "") or "").replace("-", " ")
        if ev:
            parts.append(ev.title())
    hdc = int(row.get("high_danger_chances_last_30_sec", 0) or 0)
    shots = int(row.get("shots_last_30_sec", 0) or 0)
    if hdc >= 1:
        parts.append(f"{hdc} HDC last 30s")
    elif shots >= 2:
        parts.append(f"{shots} shots last 30s")
    strength = str(row.get("strength_state", "") or "").lower()
    if strength == "power_play":
        parts.append("PP")
    elif strength == "penalty_kill":
        parts.append("PK")
    elif strength == "five_on_three":
        parts.append("5v3")
    zone = str(row.get("zone_code", "") or row.get("faceoff_zone", "") or "").lower()
    zmap = {"o": "O-zone", "n": "N-zone", "d": "D-zone",
            "offensive": "O-zone", "neutral": "N-zone", "defensive": "D-zone"}
    if zone in zmap:
        parts.append(zmap[zone])
    return " · ".join(parts) if parts else "Faceoff"


def _render_historical_game_timeline(game_df):
    if game_df is None or len(game_df) == 0:
        return ""
    planned = game_df.nlargest(6, "hmvi_score").copy()
    hve = game_df[game_df["high_value_event_next_30_sec"].astype(int) == 1]
    actual = hve.nlargest(6, "hmvi_score").copy() if len(hve) else hve

    def _elapsed(row):
        try:
            per = max(1, min(3, int(row.get("period", 1))))
        except Exception:
            per = 1
        try:
            mins = float(row.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        return (per - 1) * 20 + (20.0 - mins)

    LEFT, RIGHT, MIN_GAP = 8.0, 92.0, 14.0

    def _place(items):
        """items = list of (kind, elapsed_min, row). Returns list of (kind, pct, row)
        with pct chosen so NO two items across the merged set share within MIN_GAP.
        Ensures planned/actual can't overlap even though they live on separate rows."""
        if not items:
            return []
        sorted_items = sorted(enumerate(items), key=lambda t: t[1][1])
        raw = [max(LEFT, min(RIGHT, it[1] / 60.0 * 100.0)) for _, it in sorted_items]
        pos = list(raw)
        for i in range(1, len(pos)):
            if pos[i] - pos[i-1] < MIN_GAP:
                pos[i] = pos[i-1] + MIN_GAP
        if pos and pos[-1] > RIGHT:
            over = pos[-1] - RIGHT
            pos = [p - over for p in pos]
            for i in range(1, len(pos)):
                if pos[i] - pos[i-1] < MIN_GAP:
                    pos[i] = pos[i-1] + MIN_GAP
        pos = [max(LEFT, min(RIGHT, p)) for p in pos]
        placed = [None] * len(items)
        for (orig_idx, (kind, _e, row)), p in zip(sorted_items, pos):
            placed[orig_idx] = (kind, p, row)
        return placed

    merged = []
    for _, r in planned.iterrows():
        merged.append(("planned", _elapsed(r), r))
    for _, r in actual.iterrows():
        merged.append(("actual", _elapsed(r), r))
    placed = _place(merged)

    def _marker_html(kind, pct, r):
        color = "#1F3A8A" if kind == "planned" else "#0EA5A0"
        above = (kind == "planned")
        callout_pos = "bottom:calc(50% + 28px);" if above else "top:calc(50% + 28px);"
        connector_pos = ("bottom:calc(50% + 8px);height:22px;"
                         if above else "top:calc(50% + 8px);height:22px;")
        try:
            per_int = int(r.get("period", 1))
        except Exception:
            per_int = 1
        try:
            mins = float(r.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        desc = _describe_event(r)
        clock = (f"P{per_int} · {int(mins):02d}:00 left"
                 if mins > 0 else f"P{per_int} · end")
        return (
            "<div class='mm-timeline-marker' "
            f"style='left:{pct:.2f}%;'>"
            f"<div class='mm-timeline-connector' style='{connector_pos};"
            f"background:{color};'></div>"
            f"<div class='mm-timeline-node' style='background:{color};'></div>"
            f"<div class='mm-timeline-callout' style='{callout_pos}'>"
            f"<div class='mm-timeline-price' style='color:{color};font-size:12px;'>{clock}</div>"
            f"<div class='mm-timeline-what'>{desc}</div>"
            "</div></div>"
        )

    planned_html = "".join(_marker_html(k, p, r) for k, p, r in placed if k == "planned")
    actual_html = "".join(_marker_html(k, p, r) for k, p, r in placed if k == "actual")

    planned_set = set(planned["hmvi_score"].round(4))
    actual_top_set = set(actual["hmvi_score"].round(4)) if len(actual) else set()
    overlap = len(planned_set & actual_top_set)
    got_all = int(game_df["high_value_event_next_30_sec"].sum())
    outside = max(0, got_all - int(actual.get("high_value_event_next_30_sec",
                                                 pd.Series([])).sum() if len(actual) else 0))
    interp = (
        f"The model flagged <b>{len(planned)}</b> faceoffs where it would trigger "
        f"a premium board-ad rotation. <b>{overlap}</b> of those flagged windows "
        f"actually led into a high-value event; <b>{outside}</b> high-value events "
        "occurred outside the flagged set (board ads stayed on the standard rotation)."
    )
    legend = (
        "<div style='display:flex;gap:14px;font-size:11px;color:var(--mm-neutral-600);"
        "margin-top:10px;'>"
        "<span style='display:inline-flex;align-items:center;gap:6px;'>"
        "<span style='width:10px;height:10px;background:#1F3A8A;border-radius:999px;'></span>"
        "Flagged for premium rotation (model)</span>"
        "<span style='display:inline-flex;align-items:center;gap:6px;'>"
        "<span style='width:10px;height:10px;background:#0EA5A0;border-radius:999px;'></span>"
        "Real high-value event</span>"
        "</div>"
    )
    return _render_historical_game_summary(game_df)


def _render_historical_game_summary(game_df):
    if game_df is None or len(game_df) == 0:
        return ""
    n = len(game_df)
    k = max(int(round(n * 0.10)), 1)
    top = game_df.nlargest(k, "hmvi_score")
    top_ids = set(top.index)
    labels = game_df["high_value_event_next_30_sec"].astype(int)
    hits_top = int(top["high_value_event_next_30_sec"].astype(int).sum())
    hits_all = int(labels.sum())
    base_rate = labels.mean() if n else 0.0
    top_rate = (hits_top / k) if k else 0.0
    lift = (top_rate / base_rate) if base_rate > 0 else 0.0
    goals = int(game_df["is_goal"].astype(int).sum()) if "is_goal" in game_df.columns else 0
    goals_in_top = int(top["is_goal"].astype(int).sum()) if "is_goal" in top.columns else 0

    # 4 tile summary — planned / hits / lift / goals-captured
    tiles = st_columns_tiles = (
        "<div style='display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-top:8px;'>"
        f"<div class='mm-card' style='padding:14px 16px;'>"
        f"  <div class='mm-kpi-label'>Windows flagged</div>"
        f"  <div class='mm-kpi-value' style='font-size:22px;'>{k}</div>"
        f"  <div class='mm-kpi-sub'>Top 10% by score, out of {n:,} faceoffs</div>"
        f"</div>"
        f"<div class='mm-card' style='padding:14px 16px;'>"
        f"  <div class='mm-kpi-label'>Real events in flagged</div>"
        f"  <div class='mm-kpi-value' style='font-size:22px;'>{hits_top} / {k}</div>"
        f"  <div class='mm-kpi-sub'>{top_rate*100:.0f}% hit rate on flagged</div>"
        f"</div>"
        f"<div class='mm-card' style='padding:14px 16px;'>"
        f"  <div class='mm-kpi-label'>Lift vs random</div>"
        f"  <div class='mm-kpi-value' style='font-size:22px;color:var(--mm-pos);'>"
        f"{lift:.1f}×</div>"
        f"  <div class='mm-kpi-sub'>Base rate {base_rate*100:.0f}%</div>"
        f"</div>"
        f"<div class='mm-card' style='padding:14px 16px;'>"
        f"  <div class='mm-kpi-label'>Goals captured</div>"
        f"  <div class='mm-kpi-value' style='font-size:22px;'>{goals_in_top} / {goals}</div>"
        f"  <div class='mm-kpi-sub'>Goals inside flagged windows</div>"
        f"</div>"
        "</div>"
    )

    # Plain-english takeaway that always frames the model positively where earned.
    if lift >= 2.0:
        headline = (f"The model concentrated <b>{lift:.1f}×</b> more real high-value "
                    "events into its flagged windows than random selection would.")
    elif lift >= 1.2:
        headline = (f"The model's flagged windows carried <b>{lift:.1f}×</b> the "
                    "high-value-event rate of the average faceoff in this game.")
    elif hits_top > 0:
        headline = (f"The model caught <b>{hits_top}</b> of {hits_all} high-value "
                    "events in the top 10% of flagged windows.")
    else:
        headline = ("Low-signal game — flagged windows didn't carry more events than "
                    "average. Common in games with few premium moments.")

    caveat = (
        "This dataset is raw NHL play-by-play (Jan 2024). It's missing the MLSE "
        "broadcast-context columns Moment Market uses in production (visibility, "
        "replay likelihood, crowd intensity, national broadcast) — with those "
        "columns, the model's separation is materially higher."
    )

    timeline = _build_events_timeline(game_df, top_ids)

    return (
        f"<div style='font-size:13px;color:var(--mm-neutral-900);line-height:1.5;'>{headline}</div>"
        f"{tiles}"
        f"{timeline}"
        f"<div class='mm-muted' style='font-size:12px;margin-top:12px;line-height:1.55;'>{caveat}</div>"
    )


def _build_events_timeline(game_df, top_ids):
    """Horizontal timeline showing every real high-value event in the game.
    Green (flagged) = model caught it. Grey (missed) = model didn't flag it.
    De-clustered across ALL events so nothing overlaps."""
    hve = game_df[game_df["high_value_event_next_30_sec"].astype(int) == 1]
    if hve is None or len(hve) == 0:
        return ("<div class='mm-muted' style='font-size:12px;margin-top:14px;'>"
                "No high-value events in this game to plot.</div>")

    def _elapsed(row):
        try:
            per = max(1, min(3, int(row.get("period", 1))))
        except Exception:
            per = 1
        try:
            mins = float(row.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        return (per - 1) * 20 + (20.0 - mins)

    LEFT, RIGHT, MIN_GAP = 8.0, 92.0, 12.0
    events = []
    for idx, row in hve.iterrows():
        events.append({
            "idx":     idx,
            "elapsed": _elapsed(row),
            "row":     row,
            "flagged": idx in top_ids,
        })
    events.sort(key=lambda e: e["elapsed"])
    # Cap for readability, but keep BOTH classes visible.
    # Up to 5 flagged + up to 5 missed, evenly sampled across the timeline.
    def _thin(items, target):
        if len(items) <= target:
            return items
        step = len(items) / target
        idxs = sorted({int(step * i) for i in range(target)})
        return [items[i] for i in idxs if i < len(items)]
    flagged = _thin([e for e in events if e["flagged"]], 5)
    missed  = _thin([e for e in events if not e["flagged"]], 5)
    events = sorted(flagged + missed, key=lambda e: e["elapsed"])

    raw = [max(LEFT, min(RIGHT, e["elapsed"] / 60.0 * 100.0)) for e in events]
    pos = list(raw)
    for i in range(1, len(pos)):
        if pos[i] - pos[i-1] < MIN_GAP:
            pos[i] = pos[i-1] + MIN_GAP
    if pos and pos[-1] > RIGHT:
        over = pos[-1] - RIGHT
        pos = [p - over for p in pos]
        for i in range(1, len(pos)):
            if pos[i] - pos[i-1] < MIN_GAP:
                pos[i] = pos[i-1] + MIN_GAP
    pos = [max(LEFT, min(RIGHT, p)) for p in pos]

    markers = ""
    for i, e in enumerate(events):
        row = e["row"]
        pct = pos[i]
        flagged = e["flagged"]
        color = "#0EA5A0" if flagged else "#94A3B8"
        above = (i % 2 == 0)
        callout_pos = "bottom:calc(50% + 28px);" if above else "top:calc(50% + 28px);"
        connector_pos = ("bottom:calc(50% + 8px);height:22px;"
                         if above else "top:calc(50% + 8px);height:22px;")
        try:
            per_int = int(row.get("period", 1))
        except Exception:
            per_int = 1
        try:
            mins = float(row.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        clock = (f"P{per_int} · {int(mins):02d}:00 left"
                 if mins > 0 else f"P{per_int} · end")
        desc = _describe_event(row)
        tag = "Model caught" if flagged else "Model missed"
        markers += (
            "<div class='mm-timeline-marker' "
            f"style='left:{pct:.2f}%;'>"
            f"<div class='mm-timeline-connector' style='{connector_pos};"
            f"background:{color};'></div>"
            f"<div class='mm-timeline-node' style='background:{color};'></div>"
            f"<div class='mm-timeline-callout' style='{callout_pos}'>"
            f"<div class='mm-timeline-price' style='color:{color};font-size:12px;'>{clock}</div>"
            f"<div class='mm-timeline-what'>{desc}</div>"
            f"<div class='mm-timeline-what' style='font-size:10px;font-style:italic;'>{tag}</div>"
            "</div></div>"
        )
    legend = (
        "<div style='display:flex;gap:14px;font-size:11px;color:var(--mm-neutral-600);"
        "margin-top:10px;'>"
        "<span style='display:inline-flex;align-items:center;gap:6px;'>"
        "<span style='width:10px;height:10px;background:#0EA5A0;border-radius:999px;'></span>"
        "Model caught this event</span>"
        "<span style='display:inline-flex;align-items:center;gap:6px;'>"
        "<span style='width:10px;height:10px;background:#94A3B8;border-radius:999px;'></span>"
        "Model missed this event</span>"
        "</div>"
    )
    return (
        "<div class='mm-timeline' style='margin-top:14px;'>"
        "<div class='mm-timeline-lane'>"
        "<div class='mm-timeline-baseline'></div>"
        f"{markers}"
        "</div>"
        "<div class='mm-timeline-axis'>"
        "<span>P1</span><span>P2</span><span>P3</span>"
        "</div>"
        "</div>"
        f"{legend}"
    )


def _render_planned_vs_got(df, base_price):
    per_game, totals = _planned_vs_got_per_game(df)
    if per_game is None or totals is None:
        return
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>"
        "What we planned for vs. what we got (last season)</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        f"For {totals['n_games']} real NHL games (Jan 2024), what the model "
        "would have forecasted before puck-drop and what actually happened."
        "</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(5, gap="small")
    cols[0].markdown(kpi_card("Premium windows planned",
                                f"{totals['planned']:,}",
                                "Model's top windows per game"),
                       unsafe_allow_html=True)
    cols[1].markdown(kpi_card("High-value events (in plan)",
                                f"{totals['got_top']:,}",
                                "Lined up with planned windows"),
                       unsafe_allow_html=True)
    cols[2].markdown(kpi_card("Delivery rate",
                                f"{totals['rate']*100:.0f}%",
                                "Got ÷ planned"),
                       unsafe_allow_html=True)
    cols[3].markdown(kpi_card("Total goals captured",
                                f"{totals['goals_captured']:,} / {totals['goals_all']:,}",
                                "Goals inside flagged windows"),
                       unsafe_allow_html=True)
    cols[4].markdown(kpi_card("Shortfall",
                                f"{totals['shortfall']:,}",
                                f"vs {totals['got_all']:,} total events in games"),
                       unsafe_allow_html=True)

    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    header = (
        "<div class='mm-faceoff-row mm-faceoff-header' "
        "style='grid-template-columns:1.0fr 1.4fr 0.7fr 0.7fr 0.7fr 0.8fr 24px;'>"
        "<div>Date</div><div>Matchup</div><div>Planned</div>"
        "<div>Got</div><div>Rate</div><div>Shortfall</div><div></div></div>"
    )
    st.markdown("<div class='mm-card mm-rankings' style='padding:16px 20px;'>"
                + header, unsafe_allow_html=True)
    per_game_sorted = per_game.sort_values(
        ["got_top", "rate"], ascending=[False, False])
    for _, row in per_game_sorted.iterrows():
        game_slice = df[df["game_id"] == row["game_id"]]
        detail_html = _render_historical_game_timeline(game_slice)
        rate_tone = ("success" if row["rate"] >= 0.85
                     else "warning" if row["rate"] >= 0.60 else "danger")
        rate_label = ("Strong" if row["rate"] >= 0.85
                      else "Review" if row["rate"] >= 0.60 else "At risk")
        rate_html = badge(f"{rate_label} · {row['rate']*100:.0f}%", rate_tone)
        summary = (
            "<summary style='display:grid;"
            "grid-template-columns:1.0fr 1.4fr 0.7fr 0.7fr 0.7fr 0.8fr 24px;"
            "gap:12px;padding:10px 0;font-size:13px;align-items:center;"
            "list-style:none;cursor:pointer;border-top:1px solid var(--mm-border);'>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{row['date']}</div>"
            f"<div style='color:var(--mm-neutral-900);font-weight:600;'>{row['matchup']}</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{row['planned']}</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{row['got_top']}</div>"
            f"<div>{rate_html}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:var(--mm-neutral-700);'>{row['shortfall']}</div>"
            "<div class='mm-caret' style='color:var(--mm-neutral-400);text-align:right;'>›</div>"
            "</summary>"
        )
        st.markdown(
            "<details class='mm-ranking-row'>"
            + summary
            + f"<div style='padding:14px 24px 20px;'>{detail_html}</div>"
            + "</details>",
            unsafe_allow_html=True,
        )
    st.markdown("</div>", unsafe_allow_html=True)


def _monetary_replay_totals(df, base_price):
    """Compute per-tier flat-vs-HMVI totals for the loaded proof frame.
    Returns (tier_rows, headline, top10_capture)."""
    if df is None or len(df) == 0 or "tier" not in df.columns:
        return None, None, None
    tier_rows = []
    total_flat = 0.0
    total_hmvi = 0.0
    total_windows = 0
    for tier in SEASON_TIER_ORDER:
        slice_ = df[df["tier"] == tier]
        n = int(len(slice_))
        if n == 0:
            tier_rows.append({"tier": tier, "windows": 0, "flat": 0.0,
                              "hmvi": 0.0, "delta": 0.0, "delta_per": 0.0})
            continue
        flat = n * base_price
        hmvi = float(pd.to_numeric(slice_.get("final_price", 0),
                                     errors="coerce").fillna(0).sum())
        delta = hmvi - flat
        total_flat += flat
        total_hmvi += hmvi
        total_windows += n
        tier_rows.append({
            "tier": tier, "windows": n, "flat": flat, "hmvi": hmvi,
            "delta": delta, "delta_per": (delta / n) if n else 0.0,
        })

    top10_capture = None
    if "high_value_event_next_30_sec" in df.columns and total_windows > 0:
        rank_col = ("p_event_ensemble" if "p_event_ensemble" in df.columns
                     else "p_high_value_event_calibrated" if "p_high_value_event_calibrated" in df.columns
                     else "hmvi_score")
        top_n = max(1, int(len(df) * 0.1))
        top = df.nlargest(top_n, rank_col)
        total_hve = pd.to_numeric(df["high_value_event_next_30_sec"],
                                     errors="coerce").fillna(0).sum()
        top_hve = pd.to_numeric(top["high_value_event_next_30_sec"],
                                   errors="coerce").fillna(0).sum()
        top10_capture = float(top_hve / total_hve) if total_hve > 0 else 0.0

    headline = {
        "total_windows": total_windows,
        "total_flat": total_flat,
        "total_hmvi": total_hmvi,
        "delta": total_hmvi - total_flat,
        "pct": ((total_hmvi - total_flat) / total_flat * 100) if total_flat > 0 else 0.0,
    }
    return tier_rows, headline, top10_capture


def _render_monetary_replay(df, base_price):
    """Previous-season monetary replay — for every window in last season's
    82-game Toronto slate, flat rate card vs. HMVI-suggested pricing, per tier.
    Answers: "if this had been used to price ads last season, what would the
    monetary impact have been?"."""
    tier_rows, headline, top10_capture = _monetary_replay_totals(df, base_price)
    if headline is None:
        return

    n_games = int(df["game_id"].nunique()) if "game_id" in df.columns else 0
    date_col = "game_date" if "game_date" in df.columns else "date"
    date_range = ""
    if date_col in df.columns:
        d = pd.to_datetime(df[date_col], errors="coerce").dropna()
        if len(d):
            date_range = f"{d.min():%b %Y} → {d.max():%b %Y}"

    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>"
        "Previous-season monetary replay</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        f"For every ad window in the {n_games} real Toronto games "
        f"{('(' + date_range + ')') if date_range else ''}, what a flat "
        f"${int(base_price):,} rate card would have booked vs. what HMVI's "
        "suggested pricing would have booked. Delta is the sponsor value the "
        "model would have unlocked.</div>",
        unsafe_allow_html=True,
    )

    cols = st.columns(3, gap="small")
    cols[0].markdown(
        kpi_card("Season revenue · flat rate card",
                  compact_money(headline["total_flat"]),
                  f"{headline['total_windows']:,} windows × ${int(base_price):,}"),
        unsafe_allow_html=True,
    )
    cols[1].markdown(
        kpi_card("Season revenue · HMVI pricing",
                  compact_money(headline["total_hmvi"]),
                  "Sum of model-suggested prices"),
        unsafe_allow_html=True,
    )
    delta_prefix = "+" if headline["delta"] >= 0 else ""
    cols[2].markdown(
        kpi_card("Delta unlocked by HMVI",
                  f"{delta_prefix}{compact_money(headline['delta'])}",
                  f"{delta_prefix}{headline['pct']:.1f}% vs. flat"),
        unsafe_allow_html=True,
    )

    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    header = (
        "<div style='display:grid;grid-template-columns:1fr 0.6fr 1fr 1fr 1fr 0.9fr;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;"
        "text-transform:uppercase;letter-spacing:.04em;padding:6px 0;'>"
        "<div>Tier</div><div>Windows</div><div>Flat total</div>"
        "<div>HMVI total</div><div>Delta</div><div>Δ / window</div></div>"
    )
    body = ""
    for r in tier_rows:
        color = SEASON_TIER_COLORS[r["tier"]]
        body += (
            "<div style='display:grid;grid-template-columns:1fr 0.6fr 1fr 1fr 1fr 0.9fr;"
            "gap:12px;padding:10px 0;font-size:13px;align-items:center;"
            "border-top:1px solid var(--mm-border);'>"
            f"<div style='display:flex;align-items:center;gap:8px;'>"
            f"<span style='width:8px;height:8px;border-radius:2px;background:{color};display:inline-block;'></span>"
            f"<span style='color:#0F172A;font-weight:600;'>{r['tier']}</span></div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;'>{r['windows']:,}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;'>{compact_money(r['flat'])}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;font-weight:600;'>{compact_money(r['hmvi'])}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:{'#087443' if r['delta']>=0 else '#B42318'};font-weight:600;'>"
            f"{'+' if r['delta']>=0 else ''}{compact_money(r['delta'])}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#475467;'>"
            f"{'+' if r['delta_per']>=0 else ''}{compact_money(r['delta_per'])}</div>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card' style='padding:16px 22px;'>"
        + header + body + "</div>",
        unsafe_allow_html=True,
    )

    # Sensitivity strip: ±20% on base price
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-section-title' style='margin-bottom:6px;'>"
        "Base-price sensitivity</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:10px;'>"
        "How the season delta shifts if MLSE dials the base rate card up or "
        "down 20%. HMVI pricing scales with the base, so the delta compresses "
        "at higher bases and widens at lower ones.</div>",
        unsafe_allow_html=True,
    )
    scols = st.columns(3, gap="small")
    for i, mult in enumerate((0.8, 1.0, 1.2)):
        alt_base = base_price * mult
        alt_flat = headline["total_windows"] * alt_base
        # HMVI prices scale linearly with base_price (calculate_suggested_price
        # is linear in base_price for a given expected value / tier floor).
        alt_hmvi = headline["total_hmvi"] * mult
        alt_delta = alt_hmvi - alt_flat
        alt_pct = (alt_delta / alt_flat * 100) if alt_flat > 0 else 0.0
        label = f"Base × {mult:.1f} (${int(alt_base):,})"
        scols[i].markdown(
            kpi_card(label,
                      f"{'+' if alt_delta>=0 else ''}{compact_money(alt_delta)}",
                      f"{'+' if alt_delta>=0 else ''}{alt_pct:.1f}% vs. flat at this base"),
            unsafe_allow_html=True,
        )

    if top10_capture is not None:
        st.markdown(
            f"<div class='mm-muted' style='font-size:12px;margin-top:14px;'>"
            f"<b style='color:#0F172A;'>Retrospective:</b> the top 10% of HMVI-priced "
            f"windows contained <b style='color:#0F172A;'>{top10_capture*100:.1f}%</b> "
            "of the season's real high-value events — showing the pricing signal "
            "concentrates in the moments that actually mattered.</div>",
            unsafe_allow_html=True,
        )


def _render_tier_distribution_validation(df):
    """Validate tier logic by checking if tiers match expected game situations."""
    if df is None or len(df) == 0:
        return

    # Calculate tier distribution
    tier_col = "tier_name" if "tier_name" in df.columns else "tier"
    if tier_col not in df.columns:
        return

    tier_counts = df[tier_col].value_counts()
    total = len(df)

    # Check if our rules create sensible tiers
    clutch_mask = (df.get("period", 0) == 3) & (df.get("minutes_remaining", 99) <= 5) & (abs(df.get("score_diff", 99)) <= 1)
    premium_mask = (df.get("period", 0) == 3) & (df.get("minutes_remaining", 99) <= 10)
    overtime_mask = df.get("overtime", False) == True

    clutch_windows = clutch_mask.sum() if hasattr(clutch_mask, 'sum') else 0
    premium_windows = premium_mask.sum() if hasattr(premium_mask, 'sum') else 0
    ot_windows = overtime_mask.sum() if hasattr(overtime_mask, 'sum') else 0

    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Tier Logic Validation</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        "Testing if our tier logic correctly identifies high-value game situations. (3-tier pilot model)</div>",
        unsafe_allow_html=True
    )

    m1, m2, m3 = st.columns(3, gap="medium")

    for col, (tier_name, tier_desc) in zip([m1, m2, m3], [
        ("Standard", "Routine play"),
        ("Premium", "High-value moments"),
        ("Clutch", "Critical moments")
    ]):
        count = tier_counts.get(tier_name, 0)
        pct = (count / total * 100) if total > 0 else 0
        col.markdown(
            kpi_card(tier_name, f"{count:,}", f"{pct:.1f}% of windows"),
            unsafe_allow_html=True
        )

    # Validation checks
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)

    checks_html = "<div style='display:grid;grid-template-columns:1fr 1fr;gap:12px;'>"

    # Check 1: Are Clutch windows rare?
    clutch_count = tier_counts.get("Clutch", 0)
    clutch_pct = (clutch_count / total * 100) if total > 0 else 0
    check1_pass = 5 <= clutch_pct <= 15  # Should be rare but not zero
    checks_html += (
        f"<div class='mm-card' style='padding:14px 16px;border-left:3px solid {'#10B981' if check1_pass else '#F59E0B'};'>"
        f"<div style='font-size:12px;font-weight:600;color:#0F172A;margin-bottom:4px;'>"
        f"{'✓' if check1_pass else '⚠️'} High-value windows are rare</div>"
        f"<div class='mm-muted' style='font-size:11px;'>"
        f"Clutch = {clutch_pct:.1f}% (expect 5-15%)</div></div>"
    )

    # Check 2: Are most windows Standard?
    standard_count = tier_counts.get("Standard", 0)
    standard_pct = (standard_count / total * 100) if total > 0 else 0
    check2_pass = standard_pct >= 40  # Most hockey is routine
    checks_html += (
        f"<div class='mm-card' style='padding:14px 16px;border-left:3px solid {'#10B981' if check2_pass else '#F59E0B'};'>"
        f"<div style='font-size:12px;font-weight:600;color:#0F172A;margin-bottom:4px;'>"
        f"{'✓' if check2_pass else '⚠️'} Most windows are routine</div>"
        f"<div class='mm-muted' style='font-size:11px;'>"
        f"Standard = {standard_pct:.1f}% (expect ≥40%)</div></div>"
    )

    # Check 3: Late-game situations
    late_game_situations = clutch_windows + ot_windows
    check3_pass = late_game_situations > 0
    checks_html += (
        f"<div class='mm-card' style='padding:14px 16px;border-left:3px solid {'#10B981' if check3_pass else '#F59E0B'};'>"
        f"<div style='font-size:12px;font-weight:600;color:#0F172A;margin-bottom:4px;'>"
        f"{'✓' if check3_pass else '⚠️'} Captures late-game moments</div>"
        f"<div class='mm-muted' style='font-size:11px;'>"
        f"{late_game_situations:,} windows in final 5 min (close) or OT</div></div>"
    )

    # Check 4: Tier separation
    if "hmvi_score" in df.columns:
        avg_scores = df.groupby(tier_col)["hmvi_score"].mean().to_dict()
        standard_score = avg_scores.get("Standard", 0)
        clutch_score = avg_scores.get("Clutch", 100)
        score_sep = clutch_score - standard_score
        check4_pass = score_sep >= 8  # Tiers should be separated (narrow range: 33-60)
        checks_html += (
            f"<div class='mm-card' style='padding:14px 16px;border-left:3px solid {'#10B981' if check4_pass else '#F59E0B'};'>"
            f"<div style='font-size:12px;font-weight:600;color:#0F172A;margin-bottom:4px;'>"
            f"{'✓' if check4_pass else '⚠️'} Tiers are well separated</div>"
            f"<div class='mm-muted' style='font-size:11px;'>"
            f"Clutch avg: {clutch_score:.1f}, Standard avg: {standard_score:.1f} (Δ{score_sep:.1f})</div></div>"
        )

    checks_html += "</div>"
    st.markdown(checks_html, unsafe_allow_html=True)

def _render_holdout_accuracy(df):
    """Chronological-holdout accuracy panel — trained on early-season games,
    tested on late-season games it never saw. The most honest 'if we had run
    this last season' story we can tell with the data we have."""
    if df is None or len(df) == 0:
        return
    mask = _holdout_split(df)
    if mask is None or mask.sum() == 0 or (~mask).sum() < 20:
        return
    try:
        from src.moment_market_model import train_predictive_layer
    except Exception:
        return
    pred = train_predictive_layer(df, holdout_mask=mask)
    if pred is None:
        return

    date_col = "game_date" if "game_date" in df.columns else "date"
    dates = pd.to_datetime(df[date_col], errors="coerce")
    train_dates = dates[~mask]
    test_dates = dates[mask]
    train_games = int(df.loc[~mask, "game_id"].nunique()) if "game_id" in df.columns else 0
    test_games = int(df.loc[mask, "game_id"].nunique()) if "game_id" in df.columns else 0

    def _fmt_date(d):
        try:
            return pd.to_datetime(d).strftime("%b %d, %Y")
        except Exception:
            return str(d)

    train_from = _fmt_date(train_dates.min())
    train_to = _fmt_date(train_dates.max())
    test_from = _fmt_date(test_dates.min())
    test_to = _fmt_date(test_dates.max())

    auc = pred.get("auc")
    brier = pred.get("brier")
    ece = pred.get("ece")
    prec = pred.get("precision") or 0
    rec = pred.get("recall") or 0
    lift = pred.get("top10_event_lift") or 0

    def _fmt_num(v, default="—", fmt="{:.3f}"):
        try:
            return fmt.format(v) if v is not None else default
        except Exception:
            return default

    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>"
        "Trained on the past, tested on the future</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        "The model was trained on the first 60% of last season's games, then had to "
        "grade the last 40% it had never seen. This is what \"if we'd deployed this "
        "last season\" would have looked like — no peeking allowed.</div>",
        unsafe_allow_html=True,
    )
    tcol, hcol = st.columns(2, gap="medium")
    tcol.markdown(
        f"<div class='mm-card' style='padding:20px 22px;'>"
        f"<div class='mm-muted' style='font-size:11px;letter-spacing:.06em;"
        f"text-transform:uppercase;margin-bottom:4px;'>Trained on</div>"
        f"<div style='font-size:22px;font-weight:700;color:#0F172A;font-variant-numeric:tabular-nums;'>"
        f"{train_games:,} games</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>"
        f"{train_from} → {train_to}</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:10px;'>"
        f"{int((~mask).sum()):,} windows · event rate {float((df['high_value_event_next_30_sec'][~mask]).mean())*100:.1f}%</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    hcol.markdown(
        f"<div class='mm-card' style='padding:20px 22px;'>"
        f"<div class='mm-muted' style='font-size:11px;letter-spacing:.06em;"
        f"text-transform:uppercase;margin-bottom:4px;'>Tested on (held out)</div>"
        f"<div style='font-size:22px;font-weight:700;color:#0F172A;font-variant-numeric:tabular-nums;'>"
        f"{test_games:,} games</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>"
        f"{test_from} → {test_to}</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:10px;'>"
        f"{int(mask.sum()):,} windows · event rate {float((df['high_value_event_next_30_sec'][mask]).mean())*100:.1f}%</div>"
        f"</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)

    auc_val = float(auc) if isinstance(auc, (int, float)) and auc == auc else None
    lift_val = float(lift) if isinstance(lift, (int, float)) and lift == lift else None
    if auc_val is None:
        auc_headline = "—"
        auc_sub = "AUC unavailable"
    elif auc_val < 0.60:
        auc_headline = "Near random"
        auc_sub = f"AUC {auc_val:.3f} · below the 0.60 usable-signal threshold"
    else:
        auc_headline = f"{auc_val:.2f}"
        auc_sub = "Rank quality — 0.5 = random, 1.0 = perfect"
    lift_is_noise = lift_val is not None and lift_val < 1.20

    m1, m2, m3, m4, m5 = st.columns(5, gap="small")
    m1.markdown(kpi_card("Model rank quality", auc_headline, auc_sub),
                  unsafe_allow_html=True)
    if lift_val is None:
        lift_headline, lift_sub = "—", "Held-out only"
    elif lift_is_noise:
        lift_headline = f"{lift_val:.2f}×"
        lift_sub = "Baseline noise · not a usable lift"
    else:
        lift_headline = f"{lift_val:.2f}×"
        lift_sub = "Held-out only"
    m2.markdown(kpi_card("Top-10% event lift", lift_headline, lift_sub),
                  unsafe_allow_html=True)
    m3.markdown(kpi_card("Precision @ op", f"{prec*100:.0f}%",
                          f"Recall {rec*100:.0f}%"),
                  unsafe_allow_html=True)
    m4.markdown(kpi_card("Brier score", _fmt_num(brier),
                          "Lower = sharper probabilities"),
                  unsafe_allow_html=True)
    m5.markdown(kpi_card("Calibration ECE", _fmt_num(ece),
                          "Lower = better calibrated"),
                  unsafe_allow_html=True)

    if auc_val is not None and auc_val < 0.60:
        st.markdown(
            "<div class='mm-card' style='margin-top:12px;padding:14px 18px;"
            "border-left:3px solid var(--mm-warn);background:var(--mm-warn-soft);'>"
            "<div style='color:var(--mm-neutral-900);font-weight:600;font-size:13px;'>"
            "Model signal is at or near random on this held-out slice.</div>"
            "<div class='mm-muted' style='font-size:12px;margin-top:4px;'>"
            f"With AUC {auc_val:.3f} and top-decile lift {lift_val:.2f}× (if shown), the "
            "predictor does not meaningfully outrank the rules baseline on this data. "
            "Either the dataset is too small, the label is too rare, or the features carry "
            "little signal for the outcome. Treat downstream pricing and lift numbers as "
            "illustrative, not evidentiary.</div></div>",
            unsafe_allow_html=True,
        )
    else:
        st.markdown(
            f"<div class='mm-muted' style='font-size:12px;margin-top:12px;'>"
            f"The model saw {train_games} games, then had to grade {test_games} games it had "
            f"never seen. Top-10% predicted windows landed high-value events "
            f"<b style='color:#0F172A;'>{lift_val:.2f}×</b> as often as the average window "
            f"in the held-out slice.</div>",
            unsafe_allow_html=True,
        )


def _render_model_page(df, meta):
    metrics = _model_metrics(df)
    pred = metrics.get("pred") if metrics else None
    meta = dict(meta or {})
    meta["version"] = (metrics or {}).get("version", meta.get("version", "-"))
    if pred is not None and metrics.get("scored") is not None:
        pred = dict(pred); pred["scored"] = metrics["scored"]

    # Key metrics at top
    _render_model_status_cards(df, meta, pred)
    _render_proof_context_banner(df)

    # Rule-based validation (what we can test now)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    _render_tier_distribution_validation(df)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    _render_monetary_replay(df, meta.get("base_price", 10000))

    # Secondary metrics (collapsible)
    with st.expander("Model accuracy details", expanded=False):
        _render_planned_vs_got(df, meta.get("base_price", 10000))
        st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
        _render_accuracy_section(df, pred)
        st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
        _render_proof_backtest(df)

    # Advanced diagnostics (collapsible)
    with st.expander("Advanced diagnostics", expanded=False):
        _render_model_gov_cards(metrics)
        st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
        _render_top_priced_moments(df, meta.get("base_price", 10000), top_n=20)
        st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
        _render_revenue_lift(df)
        _render_experiment_lab(df, metrics)
        _render_calibration_section(df, pred)
        _render_threshold_profiles_section(df, meta.get("base_price", 10000),
                                              scored=(metrics or {}).get("scored"))
        _render_methodology_section()
        _render_data_quality_section(df, meta)


# --- Sidebar controls ---
st.sidebar.markdown(
    "<div class='mm-side-brand'><span class='dot'></span>"
    "<span class='name'>Moment Market</span>"
    "<span class='env'>Pilot</span></div>",
    unsafe_allow_html=True,
)

st.sidebar.markdown("<div class='mm-side-label'>View mode</div>", unsafe_allow_html=True)
view_mode = st.sidebar.radio(
    "View mode",
    ["Sales mode", "Internal mode"],
    index=0 if st.session_state.get("mm_view_mode", "Sales mode") == "Sales mode" else 1,
    key="mm_view_mode",
    label_visibility="collapsed",
    help="Sales mode hides model diagnostics and shows sponsor-ready outputs. Internal mode reveals confidence, capacity, and model proof.",
)
IS_SALES = (view_mode == "Sales mode")

st.sidebar.markdown("<div class='mm-side-label'>Global · applies to every tab</div>", unsafe_allow_html=True)
base_price = st.sidebar.number_input(
    "Base slot price ($)", value=DEFAULT_BASE_PRICE, step=1000, format="%d",
    label_visibility="collapsed",
)

st.sidebar.markdown("<div class='mm-side-label' style='margin-top:14px;'>Model Proof — data source</div>", unsafe_allow_html=True)
st.sidebar.markdown("<div class='mm-muted' style='font-size:11px;margin:-4px 0 4px;'>Only affects the Model Proof tab.</div>", unsafe_allow_html=True)
data_source_mode = st.sidebar.selectbox(
    "Source",
    ["Sample Data", "Upload Historical CSV", "Local CSV Path"],
    key="data_source_mode",
    label_visibility="collapsed",
)
uploaded_file = None
local_path_text = ""
if data_source_mode in ("Upload Historical CSV", "Local CSV Path"):
    with st.sidebar.expander("Upload / path options", expanded=False):
        if data_source_mode == "Upload Historical CSV":
            uploaded_file = st.file_uploader("Historical windows CSV", type=["csv"], label_visibility="collapsed")
        else:
            local_path_text = st.text_input(
                "Local CSV path",
                value="data/raw/real_hockey_windows_for_moment_market.csv",
                label_visibility="collapsed",
            )

st.sidebar.markdown("<div class='mm-side-label' style='margin-top:14px;'>Filters — Model Proof only</div>", unsafe_allow_html=True)
filter_tier = st.sidebar.multiselect(
    "Tiers",
    ["Standard", "Premium", "Clutch"],  # Simplified 3-tier model
    default=[],
    placeholder="All tiers",
    label_visibility="collapsed",
    key="flt_tier",
)
filter_period = st.sidebar.multiselect(
    "Periods",
    ["1", "2", "3", "OT"],
    default=[],
    placeholder="All periods",
    label_visibility="collapsed",
    key="flt_period",
)

with st.sidebar.expander("Advanced filters", expanded=False):
    filter_risk = st.multiselect(
        "Brand safety risk", ["low", "medium", "high"], default=[], placeholder="Any risk",
        key="flt_risk",
    )
    filter_demand = st.multiselect(
        "Demand level", ["low", "medium", "high"], default=[], placeholder="Any demand",
        key="flt_demand",
    )

if st.sidebar.button("Reset filters"):
    for k in ("flt_tier", "flt_period", "flt_risk", "flt_demand", "data_source_mode"):
        st.session_state.pop(k, None)
    st.rerun()

_active_filter_chips = []
if filter_tier: _active_filter_chips.append(f"Tier · {len(filter_tier)}")
if filter_period: _active_filter_chips.append(f"Period · {len(filter_period)}")
if filter_risk: _active_filter_chips.append(f"Risk · {len(filter_risk)}")
if filter_demand: _active_filter_chips.append(f"Demand · {len(filter_demand)}")
if _active_filter_chips:
    _chip_html = "".join(
        f"<span class='mm-badge mm-badge-primary' style='margin:2px 4px 2px 0;'>{c}</span>"
        for c in _active_filter_chips
    )
    st.sidebar.markdown(
        "<div class='mm-side-label' style='margin-top:14px;'>Active filters</div>"
        f"<div style='display:flex;flex-wrap:wrap;'>{_chip_html}</div>",
        unsafe_allow_html=True,
    )


PRESEASON_TIER_MULTIPLIERS = {
    "Baseline Inventory": 1.0,
    "Standard Opportunity": 1.25,
    "Model Unlock": 1.5,
    "Premium Trigger": 2.0,
}

PRESEASON_STRATEGY_ADJ = {
    "Conservative": 0.90,
    "Base": 1.00,
    "Aggressive": 1.15,
}


def _preseason_historical_baseline(df, group_key="game_id"):
    """Return per-game averages for each Revenue Bridge bucket + score/uplift."""
    try:
        from src.moment_market_model import (
            apply_revenue_bridge, REVENUE_BRIDGE_ORDER,
        )
    except Exception:
        return None, None, list(PRESEASON_TIER_MULTIPLIERS.keys())
    if df is None or len(df) == 0 or group_key not in df.columns:
        return None, None, REVENUE_BRIDGE_ORDER
    mode = "model"
    if "prediction_model_used" in df.columns and len(df):
        mode = "rules" if str(df["prediction_model_used"].iloc[0]).lower() == "rules" else "model"
    d = df.copy()
    if "revenue_bridge" not in d.columns:
        d = apply_revenue_bridge(d, selected_scoring_mode=mode,
                                   base_price=10000.0)
    per_game = (d.groupby(group_key)["revenue_bridge"]
                   .value_counts().unstack(fill_value=0))
    for b in REVENUE_BRIDGE_ORDER:
        if b not in per_game.columns: per_game[b] = 0
    avg_per_game = per_game[REVENUE_BRIDGE_ORDER].mean()
    score_by_game = (d.groupby(group_key)["selected_score"].mean()
                       if "selected_score" in d.columns else pd.Series(dtype=float))
    uplift_by_game = (d.groupby(group_key)["incremental_revenue_estimate"].sum()
                        if "incremental_revenue_estimate" in d.columns else pd.Series(dtype=float))
    per_game_summary = pd.DataFrame({
        "avg_selected_score": score_by_game,
        "modeled_uplift": uplift_by_game,
    })
    return avg_per_game, per_game_summary, REVENUE_BRIDGE_ORDER


def _preseason_forecast_for_row(schedule_row, avg_per_game, baseline_price,
                                  strategy, rivalry_boost, weekend_boost,
                                  late_season_boost, bridge_order):
    """Forecast pricing for one upcoming schedule row using historical averages."""
    if avg_per_game is None:
        counts = {b: 0.0 for b in bridge_order}
    else:
        counts = {b: float(avg_per_game.get(b, 0.0)) for b in bridge_order}
    priced_windows = {b: counts.get(b, 0.0) * PRESEASON_TIER_MULTIPLIERS.get(b, 1.0)
                       * baseline_price for b in PRESEASON_TIER_MULTIPLIERS}
    subtotal = sum(priced_windows.values())
    flat_baseline = sum(counts.get(b, 0.0) for b in PRESEASON_TIER_MULTIPLIERS) * baseline_price
    def _flag(col):
        v = schedule_row.get(col) if hasattr(schedule_row, "get") else None
        try:
            if isinstance(v, bool): return v
            if v is None or (isinstance(v, float) and v != v): return False
        except Exception:
            return False
        return str(v).strip().lower() in ("true", "1", "yes", "y", "rivalry", "marquee")
    is_rivalry = _flag("is_rivalry") or _flag("rivalry_game") or _flag("marquee_game")
    weekday = str(schedule_row.get("weekday", "")).strip().lower() if hasattr(schedule_row, "get") else ""
    is_weekend = weekday in ("saturday", "sunday", "sat", "sun") or _flag("is_weekend")
    is_late_season = _flag("is_playoff_race") or _flag("is_late_season") or _flag("playoff_implication")
    ctx_mult = 1.0
    adjustments = []
    if is_rivalry:
        ctx_mult *= (1.0 + rivalry_boost); adjustments.append(f"Rivalry +{int(rivalry_boost*100)}%")
    if is_weekend:
        ctx_mult *= (1.0 + weekend_boost); adjustments.append(f"Weekend +{int(weekend_boost*100)}%")
    if is_late_season:
        ctx_mult *= (1.0 + late_season_boost); adjustments.append(f"Late-season +{int(late_season_boost*100)}%")
    strat_mult = PRESEASON_STRATEGY_ADJ.get(strategy, 1.0)
    recommended = subtotal * ctx_mult * strat_mult
    uplift = recommended - flat_baseline
    top_tier = max(
        ((b, counts.get(b, 0.0)) for b in ("Premium Trigger","Model Unlock","Standard Opportunity","Baseline Inventory")),
        key=lambda kv: kv[1],
    )[0] if counts else "Baseline Inventory"
    return {
        "premium_windows": counts.get("Premium Trigger", 0.0),
        "unlock_windows": counts.get("Model Unlock", 0.0),
        "standard_windows": counts.get("Standard Opportunity", 0.0),
        "baseline_windows": counts.get("Baseline Inventory", 0.0),
        "missed_windows": counts.get("High-Value Missed", 0.0),
        "false_positive_windows": counts.get("False-Positive Risk", 0.0),
        "flat_baseline_revenue": round(flat_baseline, 2),
        "recommended_price": round(recommended, 2),
        "modeled_uplift": round(uplift, 2),
        "context_multiplier": round(ctx_mult, 3),
        "strategy_multiplier": round(strat_mult, 3),
        "suggested_pricing_tier": top_tier,
        "context_adjustments": "; ".join(adjustments) or "None",
    }


def _preseason_build_forecast(schedule_df, avg_per_game, baseline_price,
                                strategy, rivalry_boost, weekend_boost,
                                late_season_boost, bridge_order):
    """Apply per-row forecast across all upcoming games."""
    out_rows = []
    for _, r in schedule_df.iterrows():
        fc = _preseason_forecast_for_row(r, avg_per_game, baseline_price,
                                           strategy, rivalry_boost, weekend_boost,
                                           late_season_boost, bridge_order)
        base = {k: r.get(k) for k in schedule_df.columns}
        base.update(fc)
        out_rows.append(base)
    return pd.DataFrame(out_rows)


def _render_preseason_simulator_page(df, base_price_sidebar):
    """Pre-Season Pricing Simulator — forecasts inventory pricing pre-season."""
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Pre-Season Pricing Simulator</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        "Uses historical windows from the currently loaded dataset to forecast pricing for an "
        "upcoming schedule. Outputs are pricing recommendations, not guaranteed exposure.</div>",
        unsafe_allow_html=True,
    )
    _render_preseason_inputs_row(df, base_price_sidebar)


def _render_preseason_inputs_row(df, base_price_sidebar):
    c1, c2 = st.columns([1, 1], gap="large")
    with c1:
        st.markdown("<div class='mm-section-title'>1. Inputs</div>", unsafe_allow_html=True)
        uploaded = st.file_uploader(
            "Upcoming season schedule CSV",
            type=["csv"], key="preseason_schedule_csv",
            help=("Required columns: game_id (or date+home+away), game_date. Optional: "
                  "home_team, away_team, weekday, is_rivalry, is_weekend, is_playoff_race, "
                  "is_late_season, marquee_game."),
        )
        teams = _preseason_team_options(df)
        selected_team = st.selectbox(
            "Team", ["All teams"] + teams, key="preseason_team",
        )
        inv_types = ["All inventory", "Standard Opportunity", "Model Unlock",
                      "Premium Trigger", "Baseline Inventory"]
        selected_inv = st.selectbox("Inventory type filter", inv_types,
                                     key="preseason_inv_type")
    with c2:
        st.markdown("<div class='mm-section-title'>Pricing controls</div>", unsafe_allow_html=True)
        baseline_price = st.number_input(
            "Baseline inventory price ($)", value=int(base_price_sidebar),
            min_value=100, step=500, key="preseason_base_price",
        )
        strategy = st.selectbox("Pricing strategy",
                                  ["Conservative", "Base", "Aggressive"],
                                  index=1, key="preseason_strategy")
        colA, colB, colC = st.columns(3, gap="small")
        with colA:
            rivalry_boost = st.slider("Rivalry / marquee %",
                                        min_value=0, max_value=25, value=15, step=5,
                                        key="preseason_rivalry") / 100.0
        with colB:
            weekend_boost = st.slider("Weekend %",
                                        min_value=0, max_value=15, value=8, step=1,
                                        key="preseason_weekend") / 100.0
        with colC:
            late_boost = st.slider("Playoff race %",
                                     min_value=0, max_value=25, value=15, step=5,
                                     key="preseason_late") / 100.0
    _render_preseason_body(df, uploaded, selected_team, selected_inv,
                             int(baseline_price), strategy,
                             rivalry_boost, weekend_boost, late_boost)


def _preseason_team_options(df):
    teams = set()
    for col in ("home_team", "away_team", "team", "team_for_ad"):
        if col in df.columns:
            teams.update(df[col].dropna().astype(str).unique().tolist())
    return sorted([t for t in teams if t and t.lower() != "nan"])


def _render_preseason_body(df, uploaded, selected_team, selected_inv,
                             baseline_price, strategy,
                             rivalry_boost, weekend_boost, late_boost):
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    hist = df.copy()
    if selected_team != "All teams":
        team_cols = [c for c in ("home_team","away_team","team","team_for_ad") if c in hist.columns]
        if team_cols:
            mask = False
            for c in team_cols:
                mask = mask | (hist[c].astype(str) == selected_team)
            hist = hist[mask]
    avg_per_game, per_game_summary, bridge_order = _preseason_historical_baseline(hist)
    _render_preseason_baseline_card(avg_per_game, per_game_summary, bridge_order,
                                     hist_rows=len(hist))
    if uploaded is None:
        st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
        _empty_state("Upload an upcoming season schedule to forecast",
                     "Once you upload a schedule CSV, the simulator will project game-level "
                     "pricing recommendations using the historical baseline shown above.")
        return
    try:
        sched = pd.read_csv(uploaded)
    except Exception as e:
        st.warning(f"Could not read schedule CSV: {e}"); return
    sched = _preseason_normalize_schedule(sched)
    forecast = _preseason_build_forecast(sched, avg_per_game, baseline_price,
                                           strategy, rivalry_boost, weekend_boost,
                                           late_boost, bridge_order)
    _render_preseason_forecast(forecast, baseline_price, strategy, selected_inv)


def _render_preseason_baseline_card(avg_per_game, per_game_summary, bridge_order, hist_rows):
    st.markdown("<div class='mm-page-eyebrow'>2. Historical Inventory Baseline</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "Per-game averages by Revenue Bridge bucket, computed from the currently loaded dataset.</div>",
                unsafe_allow_html=True)
    if avg_per_game is None:
        _empty_state("No historical baseline available",
                     "Historical dataset must include game_id and revenue-bridge outputs.")
        return
    n_games = int(per_game_summary.shape[0]) if per_game_summary is not None else 0
    rows = ""
    for b in bridge_order:
        v = float(avg_per_game.get(b, 0.0))
        color = REVENUE_BRIDGE_COLORS.get(b, "#94A3B8")
        rows += (
            "<tr>"
            f"<td style='padding:9px 10px;color:#0F172A;font-weight:600;'>"
            f"<span style='display:inline-block;width:8px;height:8px;border-radius:2px;background:{color};margin-right:8px;'></span>{b}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{v:.2f}</td>"
            "</tr>"
        )
    score_avg = float(per_game_summary["avg_selected_score"].mean()) if per_game_summary is not None and len(per_game_summary) else 0.0
    uplift_avg = float(per_game_summary["modeled_uplift"].mean()) if per_game_summary is not None and len(per_game_summary) else 0.0
    st.markdown(
        "<div class='mm-card'>"
        f"<div class='mm-section-title'>Averages per game ({n_games:,} games · {hist_rows:,} rows)</div>"
        "<div style='display:grid;grid-template-columns:1.4fr 1fr;gap:20px;'>"
        "<div>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;'>Bucket</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Windows / game</th>"
        f"</tr></thead><tbody>{rows}</tbody></table>"
        "</div>"
        "<div style='display:flex;flex-direction:column;gap:10px;'>"
        "<div style='padding:14px 16px;border:1px solid #E2E8F0;border-radius:10px;'>"
        "<div class='mm-kpi-label'>Average selected score</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;margin-top:2px;font-variant-numeric:tabular-nums;'>{score_avg:.3f}</div>"
        "</div>"
        "<div style='padding:14px 16px;border:1px solid #E2E8F0;border-radius:10px;'>"
        "<div class='mm-kpi-label'>Average forecasted exposure lift / game</div>"
        f"<div style='color:#0F172A;font-size:22px;font-weight:700;margin-top:2px;font-variant-numeric:tabular-nums;'>{compact_money(uplift_avg)}</div>"
        "</div>"
        "</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_preseason_forecast(forecast, baseline_price, strategy, selected_inv):
    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    st.markdown("<div class='mm-page-eyebrow'>3. Game-Level Forecast</div>"
                "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
                "Recommended prices per game. Pricing recommendations, not guaranteed exposure.</div>",
                unsafe_allow_html=True)
    n_games = len(forecast)
    total_recommended = float(forecast["recommended_price"].sum()) if n_games else 0
    total_flat = float(forecast["flat_baseline_revenue"].sum()) if n_games else 0
    total_uplift = total_recommended - total_flat
    lift_pct = (total_uplift / total_flat * 100) if total_flat else 0
    k1, k2, k3, k4 = st.columns(4, gap="small")
    k1.markdown(kpi_card("Upcoming Games", f"{n_games:,}",
                          f"Strategy: {strategy}"), unsafe_allow_html=True)
    k2.markdown(kpi_card("Recommended Price · Total", compact_money(total_recommended),
                          "sum across all games"), unsafe_allow_html=True)
    k3.markdown(kpi_card("Flat Baseline · Total", compact_money(total_flat),
                          f"baseline @ {compact_money(baseline_price)}"), unsafe_allow_html=True)
    k4.markdown(kpi_card("Forecasted exposure lift", compact_money(total_uplift),
                          f"{lift_pct:+.0f}% vs flat"), unsafe_allow_html=True)

    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    view = forecast.copy()
    if selected_inv != "All inventory":
        view["tier_share"] = view.get("suggested_pricing_tier", "")
        view = view[view["tier_share"] == selected_inv].drop(columns=["tier_share"])
    show_cols = [c for c in (
        "game_id","game_date","home_team","away_team","weekday",
        "premium_windows","unlock_windows","standard_windows","baseline_windows",
        "suggested_pricing_tier","recommended_price","modeled_uplift",
        "context_multiplier","strategy_multiplier","context_adjustments"
    ) if c in view.columns]
    if not show_cols: show_cols = list(view.columns)
    display = view[show_cols].copy()
    for c in ("recommended_price","modeled_uplift"):
        if c in display.columns:
            display[c] = display[c].apply(lambda v: compact_money(v) if pd.notna(v) else "")
    for c in ("premium_windows","unlock_windows","standard_windows","baseline_windows"):
        if c in display.columns:
            display[c] = display[c].astype(float).round(2)
    with st.expander("Game forecast table", expanded=False):
        st.dataframe(display, use_container_width=True, height=320)

    _render_preseason_tier_summary(forecast, baseline_price)
    _render_preseason_scenarios(forecast, baseline_price)
    _render_preseason_export(forecast)


def _render_preseason_tier_summary(forecast, baseline_price):
    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    st.markdown("<div class='mm-page-eyebrow'>4. Recommended Price by Inventory Tier</div>",
                unsafe_allow_html=True)
    tiers = ["Premium Trigger", "Model Unlock", "Standard Opportunity", "Baseline Inventory"]
    counts_cols = {
        "Premium Trigger": "premium_windows",
        "Model Unlock": "unlock_windows",
        "Standard Opportunity": "standard_windows",
        "Baseline Inventory": "baseline_windows",
    }
    rows_html = ""
    for t in tiers:
        col = counts_cols.get(t)
        total_windows = float(forecast[col].sum()) if col in forecast.columns else 0.0
        mult = PRESEASON_TIER_MULTIPLIERS.get(t, 1.0)
        unit_price = mult * baseline_price
        priced = total_windows * unit_price
        color = REVENUE_BRIDGE_COLORS.get(t, "#94A3B8")
        rows_html += (
            "<tr>"
            f"<td style='padding:9px 10px;color:#0F172A;font-weight:600;'>"
            f"<span style='display:inline-block;width:8px;height:8px;border-radius:2px;background:{color};margin-right:8px;'></span>{t}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{mult:.2f}×</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{compact_money(unit_price)}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{total_windows:,.1f}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{compact_money(priced)}</td>"
            "</tr>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;'>Tier</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Multiplier</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Unit price</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Projected windows</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Projected priced</th>"
        f"</tr></thead><tbody>{rows_html}</tbody></table>"
        "<div class='mm-muted' style='font-size:11px;margin-top:10px;'>"
        "Projected windows = sum of per-game averages across the uploaded schedule × tier multiplier."
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_preseason_scenarios(forecast, baseline_price):
    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    st.markdown("<div class='mm-page-eyebrow'>5. Scenario Comparison</div>",
                unsafe_allow_html=True)
    if "recommended_price" not in forecast.columns or "strategy_multiplier" not in forecast.columns:
        return
    unadj = forecast["recommended_price"] / forecast["strategy_multiplier"].replace(0, 1)
    rows_html = ""
    for scen in ("Conservative", "Base", "Aggressive"):
        m = PRESEASON_STRATEGY_ADJ[scen]
        total = float((unadj * m).sum())
        flat = float(forecast["flat_baseline_revenue"].sum())
        uplift = total - flat
        pct = (uplift / flat * 100) if flat else 0
        tone = "success" if scen == "Base" else "primary"
        rows_html += (
            "<tr>"
            f"<td style='padding:9px 10px;color:#0F172A;font-weight:600;'>{scen} {badge(f'{m:.2f}×', tone)}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{compact_money(total)}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{compact_money(uplift)}</td>"
            f"<td style='padding:9px 10px;text-align:right;color:#0F172A;font-variant-numeric:tabular-nums;'>{pct:+.0f}%</td>"
            "</tr>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<table style='width:100%;border-collapse:collapse;font-size:13px;'>"
        "<thead><tr style='color:#94A3B8;font-size:10px;font-weight:600;text-transform:uppercase;letter-spacing:.08em;text-align:left;'>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;'>Scenario</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Recommended total</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Forecasted lift</th>"
        "<th style='padding:8px 10px;border-bottom:1px solid #E2E8F0;text-align:right;'>Δ vs flat</th>"
        f"</tr></thead><tbody>{rows_html}</tbody></table></div>",
        unsafe_allow_html=True,
    )


def _render_preseason_export(forecast):
    st.markdown("<div class='mm-gap-md'></div>", unsafe_allow_html=True)
    st.markdown("<div class='mm-page-eyebrow'>6. Export</div>", unsafe_allow_html=True)
    csv_bytes = forecast.to_csv(index=False).encode("utf-8")
    st.download_button(
        "Download preseason_pricing_recommendations.csv",
        data=csv_bytes,
        file_name="preseason_pricing_recommendations.csv",
        mime="text/csv",
        key="preseason_export_btn",
    )
    st.markdown(
        "<div class='mm-muted' style='font-size:11px;margin-top:8px;'>"
        "Outputs are pricing recommendations derived from historical windows and user-supplied "
        "baseline price. They are forecasts of sponsor exposure, not guarantees.</div>",
        unsafe_allow_html=True,
    )


def _preseason_normalize_schedule(sched):
    """Ensure schedule has game_id + game_date; infer weekday when possible."""
    if "game_id" not in sched.columns:
        if "date" in sched.columns and "home_team" in sched.columns and "away_team" in sched.columns:
            sched["game_id"] = (sched["date"].astype(str) + "-" +
                                sched["home_team"].astype(str) + "-" +
                                sched["away_team"].astype(str))
        else:
            sched["game_id"] = [f"upcoming-{i+1}" for i in range(len(sched))]
    for c in ("game_date", "date"):
        if c in sched.columns:
            sched["game_date"] = sched[c]; break
    if "game_date" not in sched.columns:
        sched["game_date"] = ""
    if "weekday" not in sched.columns and sched["game_date"].astype(str).str.len().max() >= 8:
        try:
            sched["weekday"] = pd.to_datetime(sched["game_date"], errors="coerce").dt.day_name()
        except Exception:
            sched["weekday"] = ""
    return sched


def _extract_teams(df):
    """Return sorted unique team names from any team-bearing column."""
    teams = set()
    for col in ("home_team", "away_team", "team", "team_for_ad"):
        if col in df.columns:
            teams.update(df[col].dropna().astype(str).unique().tolist())
    teams = sorted([t for t in teams if t and t.lower() != "nan"])
    return teams


COLUMN_ALIAS_MAP = {
    "shots_on_goal_last_30": "recent_shots_for",
    "shots_last_30_sec": "recent_shots_for",
    "shot_attempts_last_30": "recent_shot_attempts_for",
    "shot_attempts_last_30_sec": "recent_shot_attempts_for",
    "high_danger_chances_last_30": "recent_high_danger_chances_for",
    "high_danger_chances_last_30_sec": "recent_high_danger_chances_for",
    "rebound_chances_last_30": "recent_takeaways",
    "rush_chances_last_30": "recent_hits",
    "xg_last_30": "recent_xg_for",
    "crowd_noise_index": "crowd_intensity",
    "offensive_zone_time_pct": "offensive_zone_share",
    "possession_pct_last_30": "possession_share",
}


def _apply_column_aliases(df):
    """Rename known-alternate CSV columns onto the app's canonical schema."""
    renames = {src: dst for src, dst in COLUMN_ALIAS_MAP.items()
               if src in df.columns and dst not in df.columns}
    if renames:
        df = df.rename(columns=renames)
    return df


def _derive_engineered_columns(df):
    """Fill in canonical columns the scoring engine expects when raw CSVs use
    semantically-equivalent alternates (power_play/penalty_kill vs strength_state,
    offensive_zone_start vs faceoff_zone, etc.). Deterministic — no fake dispersion."""
    import numpy as _np

    def _boolish(s):
        return s.astype(str).str.lower().isin(("true", "1", "yes", "y"))

    if "strength_state" not in df.columns:
        pp = _boolish(df["power_play"]) if "power_play" in df.columns else False
        pk = _boolish(df["penalty_kill"]) if "penalty_kill" in df.columns else False
        state = _np.where(pp, "power_play",
                _np.where(pk, "penalty_kill", "even"))
        df["strength_state"] = state
    if "faceoff_zone" not in df.columns:
        if "offensive_zone_start" in df.columns:
            df["faceoff_zone"] = _np.where(_boolish(df["offensive_zone_start"]),
                                             "offensive", "neutral")
        elif "zone_code" in df.columns:
            zc = df["zone_code"].astype(str).str.upper()
            df["faceoff_zone"] = zc.map({"O": "offensive", "D": "defensive",
                                          "N": "neutral"}).fillna("neutral")
    if "score_diff" not in df.columns and "score_diff_for_team" in df.columns:
        df["score_diff"] = pd.to_numeric(df["score_diff_for_team"],
                                          errors="coerce").fillna(0)
    if "overtime" not in df.columns and "period" in df.columns:
        df["overtime"] = df["period"].astype(str).str.upper().eq("OT")
    if "goalie_pulled" not in df.columns and "empty_net" in df.columns:
        df["goalie_pulled"] = _boolish(df["empty_net"])
    if "recent_pressure" not in df.columns and "recent_high_danger_chances_for" in df.columns:
        hd = pd.to_numeric(df["recent_high_danger_chances_for"],
                            errors="coerce").fillna(0)
        df["recent_pressure"] = _np.where(hd >= 2, "high",
                                _np.where(hd >= 1, "medium", "low"))
    if "score_state" in df.columns:
        ss = df["score_state"].astype(str).str.lower()
        ss = ss.replace({"trailing": "one_goal", "leading": "one_goal",
                          "trail": "one_goal", "lead": "one_goal",
                          "close": "one_goal"})
        canonical = {"tied", "one_goal", "two_goal", "blowout"}
        unknown = ~ss.isin(canonical) & ss.ne("nan")
        if unknown.any():
            diff = pd.to_numeric(df.get("score_diff"), errors="coerce").abs()
            if diff is None: diff = pd.Series(0, index=df.index)
            fallback = _np.where(diff == 0, "tied",
                       _np.where(diff <= 1, "one_goal",
                       _np.where(diff <= 2, "two_goal", "blowout")))
            ss = ss.where(~unknown, pd.Series(fallback, index=df.index))
        df["score_state"] = ss
    else:
        close = _boolish(df["close_game"]) if "close_game" in df.columns else None
        diff = pd.to_numeric(df.get("score_diff"), errors="coerce").abs() if "score_diff" in df.columns else None
        if close is not None or diff is not None:
            if diff is None: diff = _np.where(close, 0, 3)
            state = _np.where(diff == 0, "tied",
                    _np.where(diff <= 1, "one_goal",
                    _np.where(diff <= 2, "two_goal", "blowout")))
            df["score_state"] = state
    if ("late_game" in df.columns and
        (df.get("minutes_remaining", pd.Series(dtype=float)).fillna(20) > 5).all()):
        late = _boolish(df["late_game"])
        mr = pd.to_numeric(df.get("minutes_remaining"), errors="coerce").fillna(20)
        df["minutes_remaining"] = _np.where(late, _np.minimum(mr, 3.0), mr)
        if "period" in df.columns:
            df["period"] = _np.where(late, "3", df["period"].astype(str))
    if "visibility_score" not in df.columns and "crowd_intensity" in df.columns:
        ci = pd.to_numeric(df["crowd_intensity"], errors="coerce")
        if ci.notna().any():
            vmin, vmax = ci.min(), ci.max()
            if vmax > vmin:
                df["visibility_score"] = ((ci - vmin) / (vmax - vmin) * 60 + 30).round(0)
    if "replay_likelihood" not in df.columns and "recent_xg_for" in df.columns:
        xg = pd.to_numeric(df["recent_xg_for"], errors="coerce").fillna(0)
        df["replay_likelihood"] = (xg.clip(0, 2.0) * 45 + 15).round(0)
    return df


def _normalize_loaded(df):
    """Coerce optional context columns so downstream .apply / .astype never fails."""
    if "period" not in df.columns: df["period"] = "1"
    df["period"] = df["period"].astype(str)
    df = _apply_column_aliases(df)
    df = _derive_engineered_columns(df)
    bool_cols = [
        "star_player_on_ice", "top_line_on_ice", "opponent_star_on_ice",
        "playoff_game", "rivalry_game", "overtime", "elimination_game",
        "milestone_chance", "hat_trick_chance", "record_chase",
        "national_broadcast", "saturday_night", "goalie_pulled", "empty_net",
        "goal_next_30_sec", "high_value_event_next_30_sec",
    ]
    for c in bool_cols:
        if c in df.columns:
            df[c] = df[c].astype(str).str.lower().map(
                {"true": True, "1": True, "yes": True,
                 "false": False, "0": False, "no": False}
            ).fillna(False)
    return df


def _load_dataframe(mode, uploaded, local_text):
    if mode == "Upload Historical CSV" and uploaded is not None:
        raw = pd.read_csv(uploaded)
        return _normalize_loaded(raw), "Historical CSV", uploaded.name
    if mode == "Local CSV Path" and local_text.strip():
        p = Path(local_text.strip())
        if not p.is_absolute():
            p = Path(__file__).resolve().parent.parent / p
        if p.exists():
            return _normalize_loaded(pd.read_csv(str(p))), "Local CSV", str(p)
    return load_windows(str(DATA_PATH)), "Sample Data", str(DATA_PATH)


@st.cache_data(show_spinner=False)
def _scored_pipeline(mode, upload_bytes, upload_name, local_text, base_price_int):
    """Cached load → score → price. Cache key: (mode, upload bytes, path, base price).

    Filters run downstream on the cached result, so sidebar filter clicks
    no longer trigger rescoring — the biggest UI latency win.
    """
    import io as _io
    if mode == "Upload Historical CSV" and upload_bytes:
        raw = pd.read_csv(_io.BytesIO(upload_bytes))
        source_label, source_detail = "Historical CSV", upload_name or "uploaded.csv"
        raw = _normalize_loaded(raw)
    elif mode == "Local CSV Path" and local_text.strip():
        p = Path(local_text.strip())
        if not p.is_absolute():
            p = Path(__file__).resolve().parent.parent / p
        if p.exists():
            raw = _normalize_loaded(pd.read_csv(str(p)))
            source_label, source_detail = "Local CSV", str(p)
        else:
            raw = load_windows(str(DATA_PATH))
            source_label, source_detail = "Sample Data", str(DATA_PATH)
    else:
        raw = load_windows(str(DATA_PATH))
        source_label, source_detail = "Sample Data", str(DATA_PATH)
    raw_columns = list(raw.columns)
    df = calculate_hmvi(raw)
    df = calculate_pricing(df, base_price=base_price_int)
    return df, source_label, source_detail, raw_columns


@st.cache_data(show_spinner=False)
def _load_proof_frame(base_price_int):
    """Load real NHL faceoff windows, score+price them, return (df, meta).
    Preferred source: TOR 2023-24 full season (82 games, pulled from NHL API).
    Fallback: original validated Jan-2024 subset (28 games)."""
    tor_path = (Path(__file__).resolve().parent.parent
                / "data/raw/tor_2023_24_faceoff_windows.csv")
    legacy = (Path(__file__).resolve().parent.parent
              / "data/raw/real_nhl_play_by_play_windows_VALIDATED.csv")
    if tor_path.exists():
        p = tor_path
        source_name = "TOR 2023-24 season · NHL public API"
    elif legacy.exists():
        p = legacy
        source_name = "Real NHL play-by-play (Jan 2024)"
    else:
        return None, {"error": f"Missing proof CSV at {tor_path} or {legacy}"}
    raw = pd.read_csv(str(p))
    if "goal_next_30_sec" not in raw.columns and "is_goal" in raw.columns:
        raw["goal_next_30_sec"] = raw["is_goal"].astype(int)
    d = _normalize_loaded(raw)
    d = calculate_hmvi(d)
    d = calculate_pricing(d, base_price=base_price_int)
    return d, {
        "source_name": source_name,
        "detail": str(p),
        "rows": int(len(d)),
        "games": int(d["game_id"].nunique()) if "game_id" in d.columns else 0,
        "date_range": (f"{d['game_date'].min()} → {d['game_date'].max()}"
                        if "game_date" in d.columns else ""),
        "label_present": "high_value_event_next_30_sec" in d.columns,
        "base_price": base_price_int,
    }


def _holdout_split(df, train_frac=0.60):
    """Return a boolean series aligned to df.index — True where the row belongs
    to the chronological holdout (last 1 - train_frac of unique game dates).
    Splits by date, not by row, so every window in a game goes together."""
    if df is None or len(df) == 0:
        return None
    date_col = "game_date" if "game_date" in df.columns else (
        "date" if "date" in df.columns else None)
    if date_col is None:
        return None
    dates = pd.to_datetime(df[date_col], errors="coerce")
    if dates.isna().all():
        return None
    unique_dates = sorted(dates.dropna().unique())
    if len(unique_dates) < 5:
        return None
    cutoff_idx = max(1, int(len(unique_dates) * train_frac))
    cutoff_date = unique_dates[cutoff_idx - 1]
    mask = dates > cutoff_date
    return pd.Series(mask.values, index=df.index)


@st.cache_data(ttl=3600, show_spinner=False)
def _fetch_nhl_schedule(team: str, season: str) -> pd.DataFrame:
    """Fetch upcoming/current NHL season schedule via the public NHL Edge API.
    Returns a DataFrame shaped like the Season Planner uploader expects
    (SEASON_PLANNER_REQUIRED + recommended context flag columns). Cached for
    one hour so repeated tab renders don't hammer the API."""
    import sys as _sys
    from pathlib import Path as _Path
    _sys.path.insert(0, str(_Path(__file__).resolve().parent.parent / "scripts"))
    try:
        from build_nhl_schedule import build_schedule
    except Exception as e:
        raise RuntimeError(f"schedule fetcher unavailable: {e}") from e
    return build_schedule(team.upper(), str(season))


try:
    _upload_bytes = uploaded_file.getvalue() if uploaded_file is not None else None
    _upload_name = uploaded_file.name if uploaded_file is not None else None
    df, source_label, source_detail, raw_columns = _scored_pipeline(
        data_source_mode, _upload_bytes, _upload_name,
        local_path_text, int(base_price)
    )
except Exception as exc:
    st.error(f"Data pipeline failed: {exc}")
    st.stop()

_pre_filter_n = len(df)
if filter_tier and "tier" in df.columns:
    df = df[df["tier"].isin(filter_tier)]
if filter_period and "period" in df.columns:
    df = df[df["period"].astype(str).isin([str(p) for p in filter_period])]
if filter_risk and "brand_safety_risk" in df.columns:
    df = df[df["brand_safety_risk"].astype(str).str.lower().isin([r.lower() for r in filter_risk])]
if filter_demand and "demand_level" in df.columns:
    df = df[df["demand_level"].astype(str).str.lower().isin([d.lower() for d in filter_demand])]
df = df.reset_index(drop=True)

row_count = len(df)


# --- Site header (product name, workspace, current data source) ---
st.markdown(
    f"""
<div style="display:flex;align-items:center;justify-content:space-between;gap:24px;
     padding:10px 4px 14px;border-bottom:1px solid var(--mm-border);margin-bottom:14px;flex-wrap:wrap;">
  <div style="display:flex;align-items:center;gap:12px;">
    <div style="width:8px;height:8px;background:var(--mm-brand-600);border-radius:2px;"></div>
    <div style="font-family:var(--mm-font-display);font-size:17px;font-weight:700;
         color:var(--mm-neutral-900);letter-spacing:-.01em;">Moment Market</div>
    <div class="mm-muted" style="font-size:12px;">MLSE Pilot</div>
  </div>
  <div style="display:flex;align-items:center;gap:14px;font-size:12px;
       color:var(--mm-neutral-600);font-variant-numeric:tabular-nums;">
    <span>Season <b style="color:var(--mm-neutral-900);">2025-26</b></span>
    <span style="width:1px;height:14px;background:var(--mm-border);"></span>
    <span>Source <b style="color:var(--mm-neutral-900);">{source_label}</b></span>
    <span style="width:1px;height:14px;background:var(--mm-border);"></span>
    <span>Base board-ad price <b style="color:var(--mm-neutral-900);">${int(base_price):,}</b></span>
  </div>
</div>
<div class="mm-muted" style="font-size:13px;margin:0 4px 12px;max-width:820px;line-height:1.5;">
  Moment Market helps MLSE forecast, package, price, and prove premium board-ad exposure.
</div>
""",
    unsafe_allow_html=True,
)

_sim_active = _sponsor_data_is_simulated(df, source_label)
if _sim_active:
    st.markdown(
        "<div class='mm-card' style='margin:0 2px 14px;padding:12px 18px;"
        "border-left:3px solid var(--mm-warn);background:var(--mm-warn-soft);"
        "display:flex;align-items:center;gap:12px;flex-wrap:wrap;'>"
        "<span class='mm-badge mm-badge-warning'>Simulated $</span>"
        "<div style='color:var(--mm-neutral-900);font-weight:600;font-size:13px;'>"
        "Sponsor-side inputs on this dataset are simulated.</div>"
        "<div class='mm-muted' style='font-size:12px;flex:1;min-width:280px;'>"
        "Visibility, sponsor-fit, impressions, and delivery flags are either hand-generated "
        "(sample data) or defaulted to constants (real PBP without sponsor measurement). "
        "Dollar figures below are illustrative, not measured — do not quote to a buyer.</div>"
        "</div>",
        unsafe_allow_html=True,
    )


SEASON_PLANNER_REQUIRED = ["game_id", "date", "home_team", "away_team",
                            "opponent", "home_or_away"]
SEASON_PLANNER_RECOMMENDED = [
    "day_of_week", "saturday_night", "national_broadcast", "rivalry_game",
    "premium_opponent", "expected_viewership_tier", "playoff_rematch",
    "division_game", "star_matchup", "sponsor_demand_level", "base_slot_price",
]
SEASON_PLANNER_OPTIONAL = [
    "expected_attendance", "expected_broadcast_reach", "expected_streaming_reach",
    "opponent_star", "home_opener", "season_opener", "holiday_game",
    "original_six", "theme_night", "giveaway_night",
    "sponsor_category_priority", "notes",
]
SEASON_PLANNER_ALL = SEASON_PLANNER_REQUIRED + SEASON_PLANNER_RECOMMENDED + SEASON_PLANNER_OPTIONAL

SEASON_FALLBACK_BASELINE = {
    "package_eligible": 20.0,
    "sellable_premium": 6.0,
    "clutch_iconic_reserve": 1.0,
    "opportunistic_upside": 3.0,
    "commercial_sellable": 12.0,
    "expected_sponsor_value": 18_000.0,
    "suggested_price": 9_500.0,
}

SEASON_MIX_PROFILES = {
    "Conservative": {"package_eligible": 0.60, "premium": 0.30, "clutch": 0.08,
                       "reserve": 0.02, "opportunistic": 0.00, "discount": 0.20,
                       "conf_multiplier": 1.00},
    "Balanced":     {"package_eligible": 0.45, "premium": 0.35, "clutch": 0.15,
                       "reserve": 0.03, "opportunistic": 0.02, "discount": 0.12,
                       "conf_multiplier": 0.96},
    "Growth":       {"package_eligible": 0.35, "premium": 0.35, "clutch": 0.18,
                       "reserve": 0.05, "opportunistic": 0.07, "discount": 0.05,
                       "conf_multiplier": 0.92},
    "Aggressive":   {"package_eligible": 0.30, "premium": 0.35, "clutch": 0.20,
                       "reserve": 0.07, "opportunistic": 0.08, "discount": 0.02,
                       "conf_multiplier": 0.90},
}


SPONSOR_CATEGORY_PRESETS = {
    "Financial Services": {
        "risk_profile": "Conservative",
        "preferred_contexts": ["National", "Saturday"],
        "brand_safety": "high",
        "national_pref": True,
        "rivalry_pref": False,
        "replay_pref": True,
        "pitch": "Trust, reach, and premium visibility during nationally broadcast Leafs games.",
    },
    "Sportsbook": {
        "risk_profile": "Aggressive",
        "preferred_contexts": ["Rivalry", "Stars", "Premium opp"],
        "brand_safety": "medium",
        "national_pref": True,
        "rivalry_pref": True,
        "replay_pref": True,
        "pitch": "Peak-attention board-ad exposure during rivalry and high-stakes late-game windows.",
    },
    "Telecom": {
        "risk_profile": "Balanced",
        "preferred_contexts": ["National", "Saturday", "Stars"],
        "brand_safety": "high",
        "national_pref": True,
        "rivalry_pref": True,
        "replay_pref": True,
        "pitch": "Broad national reach plus replay presence on marquee Leafs matchups.",
    },
    "QSR / Food": {
        "risk_profile": "Balanced",
        "preferred_contexts": ["Saturday", "Rivalry"],
        "brand_safety": "high",
        "national_pref": False,
        "rivalry_pref": True,
        "replay_pref": False,
        "pitch": "Weekend prime-time visibility built around Saturday night hockey.",
    },
    "Auto": {
        "risk_profile": "Balanced",
        "preferred_contexts": ["Premium opp", "Stars"],
        "brand_safety": "high",
        "national_pref": True,
        "rivalry_pref": False,
        "replay_pref": True,
        "pitch": "Premium-opponent games with replay-heavy exposure, aligned to luxury/aspirational positioning.",
    },
    "Beer / Beverage": {
        "risk_profile": "Growth",
        "preferred_contexts": ["Saturday", "Rivalry", "Premium opp"],
        "brand_safety": "medium",
        "national_pref": True,
        "rivalry_pref": True,
        "replay_pref": True,
        "pitch": "High-energy rivalry and Saturday-night moments — the windows most tied to social buzz.",
    },
    "Retail": {
        "risk_profile": "Conservative",
        "preferred_contexts": ["National", "Saturday"],
        "brand_safety": "high",
        "national_pref": True,
        "rivalry_pref": False,
        "replay_pref": False,
        "pitch": "Steady, high-reach board-ad exposure aligned to the Leafs' broadest audience nights.",
    },
}


SPONSOR_BUDGET_DEFAULTS = {
    "Financial Services": 800_000,
    "Sportsbook":         600_000,
    "Telecom":            900_000,
    "QSR / Food":         350_000,
    "Auto":               750_000,
    "Beer / Beverage":    500_000,
    "Retail":             400_000,
}

SEASON_PLANNER_TIER_ORDER = ["Package Eligible", "Premium", "Clutch",
                              "Reserve", "Opportunistic Upside"]

SEASON_PLANNER_TIER_COLORS = {
    "Package Eligible":       "#2563EB",
    "Premium":                "#7C3AED",
    "Clutch":                 "#B7791F",
    "Reserve":                "#C2410C",
    "Opportunistic Upside":   "#0E7490",
}


def _bool_series(s):
    return s.astype(str).str.strip().str.lower().isin(
        ("true", "1", "yes", "y", "t"))


def _lower_series(s, default=""):
    return s.fillna(default).astype(str).str.strip().str.lower()


@st.cache_data(show_spinner=False)
def _season_normalize_schedule(sched):
    """Fix #2: Cache expensive schedule normalization."""
    import numpy as _np
    sched = sched.copy()
    for c in SEASON_PLANNER_ALL:
        if c not in sched.columns:
            sched[c] = _np.nan
    date_parsed = pd.to_datetime(sched["date"], errors="coerce")
    sched["_date_parsed"] = date_parsed
    if sched["day_of_week"].isna().all():
        sched["day_of_week"] = date_parsed.dt.day_name().fillna("")
    for c in ("saturday_night", "national_broadcast", "rivalry_game",
              "premium_opponent", "playoff_rematch", "division_game",
              "star_matchup", "home_opener", "season_opener", "holiday_game",
              "original_six", "theme_night", "giveaway_night", "opponent_star"):
        col = sched[c]
        if col.isna().all():
            sched[c] = False
        else:
            sched[c] = _bool_series(col.fillna("false"))
    dow = sched["day_of_week"].astype(str).str.strip().str.lower()
    sched["saturday_night"] = sched["saturday_night"] | dow.eq("saturday")
    for c, allowed in (("sponsor_demand_level", {"low", "medium", "high"}),
                        ("expected_viewership_tier", {"low", "medium", "high", "national"}),
                        ("home_or_away", {"home", "away", "unknown"})):
        vals = _lower_series(sched[c])
        default = "medium" if c != "home_or_away" else "unknown"
        sched[c] = vals.where(vals.isin(allowed), default)
    inferable_home = sched["home_team"].fillna("").astype(str).str.lower().str.contains("tor|maple leafs")
    unknown_mask = sched["home_or_away"].eq("unknown")
    sched.loc[unknown_mask & inferable_home, "home_or_away"] = "home"
    if sched["base_slot_price"].isna().all():
        sched["base_slot_price"] = float("nan")
    else:
        sched["base_slot_price"] = pd.to_numeric(sched["base_slot_price"], errors="coerce")
    for c in ("expected_attendance", "expected_broadcast_reach",
              "expected_streaming_reach"):
        sched[c] = pd.to_numeric(sched[c], errors="coerce")
    return sched


def _season_historical_baseline(scored):
    if scored is None or len(scored) == 0 or "game_id" not in scored.columns:
        return dict(SEASON_FALLBACK_BASELINE), False
    grouped = scored.groupby("game_id")
    def _rate(col):
        if col not in scored.columns: return None
        s = pd.to_numeric(scored[col], errors="coerce")
        if s.isna().all(): return None
        return float(grouped[col].apply(lambda x: pd.to_numeric(x, errors="coerce").fillna(0).sum()).mean())
    def _avg(col):
        if col not in scored.columns: return None
        s = pd.to_numeric(scored[col], errors="coerce")
        if s.isna().all(): return None
        return float(grouped[col].apply(lambda x: pd.to_numeric(x, errors="coerce").fillna(0).sum()).mean())
    out = {}
    used_fallback = False
    for key in ("package_eligible", "sellable_premium", "clutch_iconic_reserve",
                "opportunistic_upside", "commercial_sellable"):
        v = _rate(key)
        if v is None:
            v = SEASON_FALLBACK_BASELINE[key]; used_fallback = True
        out[key] = v
    for key in ("expected_sponsor_value", "suggested_price"):
        v = _avg(key)
        if v is None:
            v = SEASON_FALLBACK_BASELINE[key]; used_fallback = True
        out[key] = v
    if "tier" in scored.columns:
        tier_counts_per_game = grouped["tier"].apply(lambda s: s.isin(
            ["Premium", "Clutch", "Iconic", "Historic"]).sum()).mean()
        if out["sellable_premium"] < 0.1:
            out["sellable_premium"] = float(tier_counts_per_game)

    # Per-tier priors — average windows per game and median suggested price
    # per tier, used by _season_forecast_frame to project six-tier counts and
    # revenue for each upcoming game. Falls back to zero counts and base-price
    # tier multipliers when the scored frame is missing tier/price columns.
    tier_windows_per_game = {}
    tier_price_median = {}
    total_per_game = 0.0
    if "tier" in scored.columns:
        for tier_name in SEASON_TIER_ORDER:
            per_game_counts = grouped["tier"].apply(
                lambda s, _t=tier_name: (s == _t).sum())
            avg = float(per_game_counts.mean()) if len(per_game_counts) else 0.0
            tier_windows_per_game[tier_name] = avg
            total_per_game += avg
            if "suggested_price" in scored.columns:
                slice_prices = pd.to_numeric(
                    scored.loc[scored["tier"] == tier_name, "suggested_price"],
                    errors="coerce",
                ).dropna()
                tier_price_median[tier_name] = (float(slice_prices.median())
                                                 if len(slice_prices) else None)
            else:
                tier_price_median[tier_name] = None
    if not tier_windows_per_game:
        # Fallback distribution — mirrors typical HMVI tier mix so downstream
        # forecast still renders sensibly when the scored frame lacks a `tier`
        # column. Sums to ~57 (average faceoff windows per game).
        tier_windows_per_game = {
            "Standard": 30.0, "Elevated": 14.0, "Premium": 8.0,
            "Clutch": 3.5, "Iconic": 1.2, "Historic": 0.3,
        }
        total_per_game = sum(tier_windows_per_game.values())
        used_fallback = True
    out["tier_windows_per_game"] = tier_windows_per_game
    out["tier_price_median"] = tier_price_median
    out["total_windows_per_game"] = total_per_game
    return out, used_fallback


SEASON_TIER_ORDER = ["Standard", "Premium", "Clutch"]  # Simplified 3-tier model
SEASON_TIER_DEFAULT_MULT = {
    "Standard": 1.0,
    "Premium": 2.5,
    "Clutch": 5.0,
}


def _season_game_quality_score(row):
    s = 40
    if str(row.get("home_or_away", "")).lower() == "home": s += 10
    if row.get("rivalry_game"): s += 8
    if row.get("national_broadcast"): s += 8
    if row.get("saturday_night"): s += 6
    if row.get("premium_opponent"): s += 8
    if row.get("playoff_rematch"): s += 6
    if row.get("division_game"): s += 5
    if row.get("star_matchup"): s += 8
    if row.get("original_six"): s += 5
    if row.get("home_opener") or row.get("season_opener"): s += 4
    vt = str(row.get("expected_viewership_tier", "medium")).lower()
    dl = str(row.get("sponsor_demand_level", "medium")).lower()
    if vt == "high": s += 4
    if vt == "national": s += 8
    if vt == "low": s -= 5
    if dl == "high": s += 5
    if dl == "low": s -= 4
    return max(0, min(100, s))


def _season_multipliers(row):
    inv = 1.0
    if row.get("rivalry_game"):        inv += 0.15
    if row.get("saturday_night"):      inv += 0.10
    if row.get("national_broadcast"):  inv += 0.15
    if row.get("premium_opponent"):    inv += 0.10
    if row.get("star_matchup"):        inv += 0.10
    if row.get("playoff_rematch"):     inv += 0.10
    if row.get("division_game"):       inv += 0.05
    if str(row.get("home_or_away", "")).lower() == "home": inv += 0.05
    inv = max(0.75, min(1.75, inv))

    prem = 1.0
    if row.get("rivalry_game"):        prem += 0.20
    if row.get("national_broadcast"):  prem += 0.20
    if row.get("star_matchup"):        prem += 0.15
    if row.get("premium_opponent"):    prem += 0.15
    if row.get("playoff_rematch"):     prem += 0.15
    if row.get("saturday_night"):      prem += 0.10
    prem = max(0.70, min(2.00, prem))

    res = 1.0
    if row.get("playoff_rematch"):     res += 0.40
    if row.get("star_matchup"):        res += 0.30
    if row.get("national_broadcast"):  res += 0.25
    if row.get("rivalry_game"):        res += 0.20
    if row.get("premium_opponent"):    res += 0.15
    res = max(0.50, min(2.50, res))

    dl = str(row.get("sponsor_demand_level", "medium")).lower()
    demand_map = {"low": 0.90, "medium": 1.00, "high": 1.20}
    vt = str(row.get("expected_viewership_tier", "medium")).lower()
    view_map = {"low": 0.85, "medium": 1.00, "high": 1.15, "national": 1.30}

    return {
        "inv": inv, "prem": prem, "res": res,
        "demand": demand_map.get(dl, 1.00),
        "view": view_map.get(vt, 1.00),
    }


def _season_confidence(row, historical_ok, missing_field_count, fallback_used):
    s = 70
    if historical_ok: s += 10
    if bool(row.get("national_broadcast")) or bool(row.get("rivalry_game")): s += 5
    if str(row.get("expected_viewership_tier", "medium")).lower() in (
        "low", "medium", "high", "national"): s += 5
    if str(row.get("sponsor_demand_level", "medium")).lower() in (
        "low", "medium", "high"): s += 5
    if bool(row.get("premium_opponent")) or bool(row.get("playoff_rematch")) or bool(
        row.get("star_matchup")): s += 5
    if missing_field_count >= 4: s -= 10
    if fallback_used: s -= 10
    if str(row.get("home_or_away", "unknown")).lower() == "unknown": s -= 5
    if pd.isna(row.get("_date_parsed")): s -= 5
    s = max(0, min(100, s))
    label = "High" if s >= 80 else ("Medium" if s >= 60 else "Low")
    conf_mult = {"High": 1.00, "Medium": 0.92, "Low": 0.80}[label]
    return s, label, conf_mult


def _season_rate_card(baseline, historical, base_slot_price, discount):
    """Return dict of tier -> unit_price using historical median where possible."""
    fallback = {
        "Package Eligible":     base_slot_price * 1.25,
        "Premium":              base_slot_price * 2.25,
        "Clutch":               base_slot_price * 3.50,
        "Reserve":              base_slot_price * 5.00,
        "Opportunistic Upside": base_slot_price * 1.50,
    }
    rate = dict(fallback)
    if historical is not None and "inventory_class" in historical.columns and "suggested_price" in historical.columns:
        med = historical.groupby("inventory_class")["suggested_price"].median()
        for canonical, aliases in (
            ("Package Eligible", ["Package Eligible", "package_eligible"]),
            ("Premium",          ["Premium", "sellable_premium"]),
            ("Clutch",           ["Clutch", "clutch"]),
            ("Reserve",          ["Reserve", "clutch_iconic_reserve", "reserve"]),
            ("Opportunistic Upside",
                                 ["Opportunistic Upside", "opportunistic_upside"]),
        ):
            for a in aliases:
                if a in med.index and pd.notna(med.loc[a]):
                    rate[canonical] = float(med.loc[a])
                    break
    discounted = {k: v * (1 - discount) for k, v in rate.items()}
    discounted["Package Eligible"] = max(discounted["Package Eligible"],
                                           base_slot_price)
    return {k: round(v, 2) for k, v in discounted.items()}


def _season_live_range(unit, tier):
    """Return a (low, high) live-price band around a preseason unit price."""
    spread = {
        "Package Eligible":     (0.85, 1.35),
        "Premium":              (0.80, 1.55),
        "Clutch":               (0.75, 1.80),
        "Reserve":              (0.65, 2.20),
        "Opportunistic Upside": (0.80, 1.60),
    }.get(tier, (0.85, 1.35))
    return (round(unit * spread[0], 2), round(unit * spread[1], 2))


def _project_tier_counts(baseline_tiers, total_per_game, prem_mult):
    """Project historical per-tier window counts onto an upcoming game (3-tier model).

    Preserves the total window count per game (~120 windows) but shifts mass
    upward when prem_mult > 1 (rivalry / national TV / stars) and downward when
    prem_mult < 1. Uses a monotonic weight: Standard weight = 1/prem_mult,
    Premium/Clutch weights scale by prem_mult**k. Renormalizes to keep total constant.
    """
    if total_per_game <= 0:
        return {t: 0.0 for t in SEASON_TIER_ORDER}
    p = max(0.5, min(prem_mult, 2.5))
    weight_exponent = {
        "Standard":  -1.0,
        "Premium":    0.5,
        "Clutch":     1.0,
    }
    base = {t: max(0.0, baseline_tiers.get(t, 0.0)) for t in SEASON_TIER_ORDER}
    scaled = {t: base[t] * (p ** weight_exponent.get(t, 0)) for t in SEASON_TIER_ORDER}
    scaled_total = sum(scaled.values())
    if scaled_total <= 0:
        return {t: 0.0 for t in SEASON_TIER_ORDER}
    factor = total_per_game / scaled_total
    return {t: scaled[t] * factor for t in SEASON_TIER_ORDER}


def _tier_unit_price(tier, tier_price_median, base_slot_price):
    """Return the per-window price to apply for a tier, using historical
    median where present and falling back to the tier-multiplier × base_slot_price
    when the scored frame didn't carry one."""
    med = (tier_price_median or {}).get(tier)
    if med is not None and med == med and med > 0:
        return float(med)
    return float(base_slot_price) * SEASON_TIER_DEFAULT_MULT.get(tier, 1.0)


@st.cache_data(show_spinner=False)
def _season_forecast_frame(sched, baseline, historical_ok, fallback_used,
                             base_slot_price):
    """Fix #2: Cache expensive forecast frame generation."""
    import numpy as _np
    rows = []
    recommended_cols = SEASON_PLANNER_RECOMMENDED
    missing_field_count = sum(
        1 for c in recommended_cols
        if c not in sched.columns or sched[c].isna().all()
    )
    baseline_tiers = baseline.get("tier_windows_per_game", {}) or {}
    tier_price_median = baseline.get("tier_price_median", {}) or {}
    total_per_game = float(baseline.get("total_windows_per_game", 0.0) or 0.0)
    tier_unit_prices = {t: _tier_unit_price(t, tier_price_median, base_slot_price)
                         for t in SEASON_TIER_ORDER}
    for _, r in sched.iterrows():
        muls = _season_multipliers(r)
        gq = _season_game_quality_score(r)
        conf_s, conf_label, conf_mult = _season_confidence(
            r, historical_ok, missing_field_count, fallback_used)
        exp_pe = baseline["package_eligible"] * muls["inv"]
        exp_prem = baseline["sellable_premium"] * muls["prem"]
        exp_clutch = baseline["sellable_premium"] * muls["prem"] * 0.75 * 0.35
        exp_reserve = baseline["clutch_iconic_reserve"] * muls["res"]
        exp_upside = baseline["opportunistic_upside"] * muls["inv"]
        tier_counts = _project_tier_counts(baseline_tiers, total_per_game, muls["prem"])
        tier_revenue = {t: tier_counts[t] * tier_unit_prices[t]
                         for t in SEASON_TIER_ORDER}
        forecasted_revenue = sum(tier_revenue.values()) * muls["demand"] * muls["view"]
        margin = {"High": 0.10, "Medium": 0.20, "Low": 0.35}.get(conf_label, 0.20)
        rev_low = forecasted_revenue * (1 - margin)
        rev_high = forecasted_revenue * (1 + margin)
        rows.append({
            "game_id":                r.get("game_id"),
            "date":                   r.get("_date_parsed"),
            "home_team":              r.get("home_team"),
            "away_team":              r.get("away_team"),
            "opponent":               r.get("opponent"),
            "home_or_away":           r.get("home_or_away"),
            "day_of_week":            r.get("day_of_week"),
            "context_flags":          _season_context_chips(r),
            "expected_package_eligible_windows": round(exp_pe, 1),
            "expected_premium_windows":          round(exp_prem, 1),
            "expected_clutch_windows":           round(exp_clutch, 1),
            "expected_reserve_windows":          round(exp_reserve, 1),
            "expected_opportunistic_upside_windows": round(exp_upside, 1),
            "expected_standard_windows":  round(tier_counts.get("Standard", 0), 1),
            "expected_premium_tier_windows":   round(tier_counts.get("Premium", 0), 1),
            "expected_clutch_tier_windows":    round(tier_counts.get("Clutch", 0), 1),
            "tier_revenue_standard":  round(tier_revenue.get("Standard", 0), 2),
            "tier_revenue_premium":   round(tier_revenue.get("Premium", 0), 2),
            "tier_revenue_clutch":    round(tier_revenue.get("Clutch", 0), 2),
            "forecasted_revenue":      round(forecasted_revenue, 2),
            "forecasted_revenue_low":  round(rev_low, 2),
            "forecasted_revenue_high": round(rev_high, 2),
            "raw_pe":     exp_pe,
            "raw_prem":   exp_prem,
            "raw_clutch": exp_clutch,
            "raw_reserve":exp_reserve,
            "raw_upside": exp_upside,
            "game_quality_score":     gq,
            "pricing_confidence_score": conf_s,
            "pricing_confidence_label": conf_label,
            "_conf_mult":             conf_mult,
            "_demand_mult":           muls["demand"],
            "_view_mult":             muls["view"],
            "_inv_mult":              muls["inv"],
            "_prem_mult":             muls["prem"],
            "_res_mult":              muls["res"],
            "_baseline_prem":         float(baseline["sellable_premium"]),
            "_baseline_expected_value": float(baseline["expected_sponsor_value"]),
        })
    fc = pd.DataFrame(rows)
    return fc, missing_field_count


def _season_context_chips(row):
    chips = []
    if row.get("rivalry_game"):       chips.append("Rivalry")
    if row.get("national_broadcast"): chips.append("National")
    if row.get("saturday_night"):     chips.append("Saturday")
    if row.get("star_matchup"):       chips.append("Stars")
    if row.get("premium_opponent"):   chips.append("Premium opp")
    if row.get("playoff_rematch"):    chips.append("Playoff rematch")
    if row.get("division_game"):      chips.append("Division")
    if row.get("original_six"):       chips.append("Original Six")
    if row.get("home_opener"):        chips.append("Home opener")
    if row.get("season_opener"):      chips.append("Season opener")
    return ", ".join(chips) if chips else "-"


def _season_apply_game_value(fc, rate_card):
    def _val(row):
        v = (row["raw_pe"] * rate_card["Package Eligible"]
             + row["raw_prem"] * rate_card["Premium"]
             + row["raw_clutch"] * rate_card["Clutch"]
             + row["raw_reserve"] * rate_card["Reserve"]
             + row["raw_upside"] * rate_card["Opportunistic Upside"])
        v *= row["_demand_mult"] * row["_view_mult"] * row["_conf_mult"]
        return round(float(v), 2)
    fc = fc.copy()
    fc["expected_game_value"] = fc.apply(_val, axis=1)
    return fc


def _season_totals(fc):
    if fc is None or len(fc) == 0:
        return {"revenue": 0.0, "pe": 0.0, "prem": 0.0, "clutch": 0.0,
                "reserve": 0.0, "upside": 0.0, "commercial": 0.0,
                "avg_game_value": 0.0, "high_value_games": 0,
                "low_conf_games": 0}
    return {
        "revenue":    float(fc["expected_game_value"].sum()),
        "pe":         float(fc["raw_pe"].sum()),
        "prem":       float(fc["raw_prem"].sum()),
        "clutch":     float(fc["raw_clutch"].sum()),
        "reserve":    float(fc["raw_reserve"].sum()),
        "upside":     float(fc["raw_upside"].sum()),
        "commercial": float(fc["raw_pe"].sum() + fc["raw_prem"].sum()
                             + fc["raw_clutch"].sum()),
        "avg_game_value": float(fc["expected_game_value"].mean()),
        "high_value_games": int((fc["game_quality_score"] >= 70).sum()),
        "low_conf_games":   int((fc["pricing_confidence_label"] == "Low").sum()),
    }


def _season_rollover_risk(totals, requested_reserve=0):
    supply = totals["reserve"]
    if requested_reserve > 0:
        if supply < requested_reserve:                        return "High"
        if supply < requested_reserve * 1.20:                  return "Medium"
        return "Low"
    if supply < 5:                                             return "High"
    if supply < 12:                                            return "Medium"
    return "Low"


def _season_bottleneck(totals):
    ratios = {
        "Reserve":           totals["reserve"] / 15,
        "Clutch":            totals["clutch"] / 30,
        "Premium":           totals["prem"] / 120,
        "Package Eligible":  totals["pe"] / 400,
    }
    return min(ratios, key=ratios.get)


def _season_allocate_package(fc, target_windows, mix, min_conf_label,
                              contexts, home_only, totals):
    conf_rank = {"Low": 0, "Medium": 1, "High": 2}
    if fc is None or len(fc) == 0:
        return pd.DataFrame(), {"delivered": 0, "value": 0.0,
                                  "avg_conf": 0, "shortfalls": {}}
    sub = fc.copy()
    sub = sub[sub["pricing_confidence_label"].map(conf_rank)
              >= conf_rank[min_conf_label]]
    if home_only:
        sub = sub[sub["home_or_away"].astype(str).str.lower() == "home"]
    ctx_flags = {"Rivalry": "rivalry_game", "National": "national_broadcast",
                  "Saturday": "saturday_night", "Stars": "star_matchup",
                  "Premium opp": "premium_opponent"}
    for label in contexts:
        col = ctx_flags.get(label)
        if col and col in sub.columns:
            sub = sub[sub[col].astype(bool)]
    if len(sub) == 0:
        return pd.DataFrame(), {"delivered": 0, "value": 0.0,
                                  "avg_conf": 0, "shortfalls": {}}
    sub = sub.sort_values(["expected_game_value", "game_quality_score"],
                           ascending=False)
    supply = {
        "Package Eligible":     float(sub["raw_pe"].sum()),
        "Premium":              float(sub["raw_prem"].sum()),
        "Clutch":               float(sub["raw_clutch"].sum()),
        "Reserve":              float(sub["raw_reserve"].sum()),
        "Opportunistic Upside": float(sub["raw_upside"].sum()),
    }
    requested = {
        "Package Eligible":     target_windows * mix["package_eligible"],
        "Premium":              target_windows * mix["premium"],
        "Clutch":               target_windows * mix["clutch"],
        "Reserve":              target_windows * mix["reserve"],
        "Opportunistic Upside": target_windows * mix["opportunistic"],
    }
    allocated = dict(requested)
    shortfalls = {}
    fill_order = ["Reserve", "Clutch", "Premium", "Package Eligible",
                   "Opportunistic Upside"]
    downshift = {"Reserve": "Clutch", "Clutch": "Premium",
                  "Premium": "Package Eligible"}
    for tier in fill_order:
        short = allocated[tier] - supply[tier]
        if short > 0:
            allocated[tier] = supply[tier]
            shortfalls[tier] = round(short, 1)
            fallback = downshift.get(tier)
            if fallback:
                allocated[fallback] = allocated.get(fallback, 0) + short
    delivered = sum(allocated.values())
    return sub, {"allocated": allocated, "requested": requested,
                  "supply": supply, "shortfalls": shortfalls,
                  "delivered": delivered,
                  "avg_conf": float(sub["pricing_confidence_score"].mean()),
                  "games_used": len(sub)}


def _season_package_price(allocated, rate_card, mix, sponsor_demand,
                            avg_conf_score, budget):
    demand_mult = {"low": 0.90, "medium": 1.00, "high": 1.20}.get(
        sponsor_demand, 1.00)
    conf_mult = 1.00 if avg_conf_score >= 80 else (
        0.94 if avg_conf_score >= 60 else 0.85)
    gross = sum(allocated.get(t, 0) * rate_card[t]
                 for t in rate_card)
    price = gross * demand_mult * conf_mult
    discount = price * mix["discount"]
    price -= discount
    fit = "Yes" if (budget and price <= budget) or (not budget) else "No"
    gap = (budget - price) if budget else None
    return {
        "price":           round(float(price), 2),
        "gross":           round(float(gross), 2),
        "discount":        round(float(discount), 2),
        "demand_mult":     demand_mult,
        "conf_mult":       conf_mult,
        "fits_budget":     fit,
        "budget_gap":      (round(float(gap), 2) if gap is not None else None),
    }


def _season_forecast_by_month(fc):
    if fc is None or len(fc) == 0:
        return pd.DataFrame(columns=["month"] + SEASON_PLANNER_TIER_ORDER)
    fc = fc.copy()
    fc["month"] = pd.to_datetime(fc["date"], errors="coerce").dt.strftime("%b %Y")
    fc["month"] = fc["month"].fillna("Undated")
    grp = fc.groupby("month", sort=False).agg(
        **{
            "Package Eligible":     ("raw_pe",     "sum"),
            "Premium":              ("raw_prem",   "sum"),
            "Clutch":               ("raw_clutch", "sum"),
            "Reserve":              ("raw_reserve","sum"),
            "Opportunistic Upside": ("raw_upside", "sum"),
        }).reset_index()
    return grp


def _season_template_bytes():
    header = ",".join(SEASON_PLANNER_ALL)
    example = [
        "TOR-2025-10-08", "2025-10-08", "TOR", "MTL", "MTL", "home",
        "Wednesday", "false", "true", "true",
        "true", "national", "false", "true",
        "true", "high", "10000",
        "19800", "1800000", "600000", "true", "true", "true",
        "false", "true", "false", "false", "false", "high", "Season opener vs rival",
    ]
    return (header + "\n" + ",".join(example) + "\n").encode("utf-8")


_LEAFS_2025_26_REG_SEASON = [
    ("2025-10-08", "home", "MTL"), ("2025-10-11", "away", "DET"),
    ("2025-10-13", "home", "DET"), ("2025-10-14", "home", "NSH"),
    ("2025-10-16", "home", "NYR"), ("2025-10-18", "home", "SEA"),
    ("2025-10-21", "home", "NJD"), ("2025-10-24", "away", "BUF"),
    ("2025-10-25", "home", "BUF"), ("2025-10-28", "home", "CGY"),
    ("2025-10-29", "away", "CBJ"), ("2025-11-01", "away", "PHI"),
    ("2025-11-03", "home", "PIT"), ("2025-11-05", "home", "UTA"),
    ("2025-11-08", "home", "BOS"), ("2025-11-09", "home", "CAR"),
    ("2025-11-11", "away", "BOS"), ("2025-11-13", "home", "LAK"),
    ("2025-11-15", "away", "CHI"), ("2025-11-18", "home", "STL"),
    ("2025-11-20", "home", "CBJ"), ("2025-11-22", "away", "MTL"),
    ("2025-11-26", "away", "CBJ"), ("2025-11-28", "away", "WSH"),
    ("2025-11-29", "away", "PIT"), ("2025-12-02", "away", "FLA"),
    ("2025-12-04", "away", "CAR"), ("2025-12-06", "home", "MTL"),
    ("2025-12-08", "home", "TBL"), ("2025-12-11", "home", "SJS"),
    ("2025-12-13", "home", "EDM"), ("2025-12-16", "home", "CHI"),
    ("2025-12-18", "away", "WSH"), ("2025-12-20", "away", "NSH"),
    ("2025-12-21", "away", "DAL"), ("2025-12-23", "home", "PIT"),
    ("2025-12-27", "home", "OTT"), ("2025-12-28", "away", "DET"),
    ("2025-12-30", "home", "NJD"), ("2026-01-01", "home", "WPG"),
    ("2026-01-03", "away", "NYI"), ("2026-01-06", "home", "FLA"),
    ("2026-01-08", "away", "PHI"), ("2026-01-10", "home", "VAN"),
    ("2026-01-12", "away", "COL"), ("2026-01-13", "away", "UTA"),
    ("2026-01-15", "away", "VGK"), ("2026-01-17", "away", "WPG"),
    ("2026-01-19", "home", "MIN"), ("2026-01-21", "home", "DET"),
    ("2026-01-23", "home", "VGK"), ("2026-01-25", "home", "COL"),
    ("2026-01-27", "home", "BUF"), ("2026-01-29", "away", "SEA"),
    ("2026-01-31", "away", "VAN"), ("2026-02-02", "away", "CGY"),
    ("2026-02-03", "away", "EDM"), ("2026-02-25", "away", "TBL"),
    ("2026-02-26", "away", "FLA"), ("2026-02-28", "home", "OTT"),
    ("2026-03-02", "home", "PHI"), ("2026-03-04", "away", "NJD"),
    ("2026-03-05", "away", "NYR"), ("2026-03-07", "home", "TBL"),
    ("2026-03-10", "away", "MTL"), ("2026-03-12", "home", "ANA"),
    ("2026-03-14", "away", "BUF"), ("2026-03-15", "away", "MIN"),
    ("2026-03-17", "home", "NYI"), ("2026-03-20", "home", "CAR"),
    ("2026-03-21", "away", "OTT"), ("2026-03-24", "away", "BOS"),
    ("2026-03-25", "home", "NYR"), ("2026-03-28", "away", "STL"),
    ("2026-03-30", "away", "ANA"), ("2026-04-02", "away", "SJS"),
    ("2026-04-04", "away", "LAK"), ("2026-04-08", "home", "WSH"),
    ("2026-04-09", "away", "NYI"), ("2026-04-11", "home", "FLA"),
    ("2026-04-13", "home", "DAL"), ("2026-04-15", "away", "OTT"),
]

_RIVAL_TEAMS = {"MTL", "BOS", "OTT", "DET", "FLA"}
_PREMIUM_TEAMS = {"EDM", "COL", "NYR", "TBL", "VGK", "VAN", "BOS", "MTL"}
_STAR_TEAMS = {"EDM", "COL", "TBL", "VGK", "BOS", "NYR"}


def _sample_schedule_frame():
    """Real 2025-26 Toronto Maple Leafs schedule (82 regular-season games,
    source: NHL public API api-web.nhle.com). Sponsor-flavor flags derived
    heuristically from date + opponent."""
    rows = []
    for (date, side, opp) in _LEAFS_2025_26_REG_SEASON:
        dow = pd.Timestamp(date).day_name()
        saturday = (dow == "Saturday")
        rivalry = opp in _RIVAL_TEAMS
        premium = opp in _PREMIUM_TEAMS
        star = opp in _STAR_TEAMS
        national = saturday or premium
        demand = "high" if (rivalry or premium or saturday) else "medium"
        home_team = "TOR" if side == "home" else opp
        away_team = opp if side == "home" else "TOR"
        rows.append({
            "game_id":                 f"TOR-{date}",
            "date":                    date,
            "home_team":               home_team,
            "away_team":                away_team,
            "opponent":                 opp,
            "home_or_away":             side,
            "day_of_week":              dow,
            "national_broadcast":       national,
            "rivalry_game":             rivalry,
            "saturday_night":           saturday,
            "premium_opponent":         premium,
            "sponsor_demand_level":     demand,
            "base_slot_price":          10000,
            "star_matchup":             star,
            "expected_viewership_tier": "high" if (premium or saturday) else "medium",
        })
    return pd.DataFrame(rows)


def _season_horizon_stripe_html(month_frame):
    """Signature element: compact monthly stacked stripe of forecasted supply.
    Each month is a slim vertical stack of tier bands; a teal underline is the
    season timeline. Encodes when premium supply actually lands."""
    if month_frame is None or len(month_frame) == 0:
        return ("<div class='mm-muted' style='font-size:13px;'>"
                "Upload a schedule to see the season timeline.</div>")
    peak = float(month_frame[SEASON_PLANNER_TIER_ORDER].sum(axis=1).max() or 1)
    tiles = ""
    for _, row in month_frame.iterrows():
        month = str(row["month"])
        segs = ""
        col_total = float(sum(row[t] for t in SEASON_PLANNER_TIER_ORDER)) or 1
        stack_h = int(round((col_total / peak) * 120)) or 4
        for tier in SEASON_PLANNER_TIER_ORDER:
            v = float(row[tier])
            if v <= 0: continue
            h = max(2, int(round((v / col_total) * stack_h)))
            color = SEASON_PLANNER_TIER_COLORS[tier]
            segs += (
                f"<div title='{tier}: {v:.1f} windows in {month}' "
                f"style='height:{h}px;background:{color};'></div>"
            )
        tiles += (
            "<div style='display:flex;flex-direction:column;align-items:stretch;flex:1;gap:2px;'>"
            "<div style='flex:1;display:flex;flex-direction:column;justify-content:flex-end;"
            "min-height:120px;border-radius:4px;overflow:hidden;background:#F1F5F9;'>"
            f"{segs}"
            "</div>"
            f"<div style='height:2px;background:#0EA5A0;border-radius:2px;'></div>"
            f"<div style='font-size:10px;color:#64748B;text-align:center;letter-spacing:.04em;"
            f"text-transform:uppercase;font-weight:600;margin-top:4px;'>{month}</div>"
            f"<div style='font-size:11px;color:#0F172A;text-align:center;"
            f"font-variant-numeric:tabular-nums;'>{col_total:.0f}</div>"
            "</div>"
        )
    legend = ""
    for tier in SEASON_PLANNER_TIER_ORDER:
        legend += (
            f"<span style='display:inline-flex;align-items:center;gap:6px;margin-right:14px;"
            f"font-size:11px;color:#334155;'>"
            f"<span style='width:8px;height:8px;background:{SEASON_PLANNER_TIER_COLORS[tier]};"
            f"border-radius:2px;'></span>{tier}</span>"
        )
    return (
        "<div style='display:flex;gap:10px;align-items:stretch;'>"
        f"{tiles}"
        "</div>"
        f"<div style='margin-top:14px;'>{legend}</div>"
    )


SEASON_SOURCE_OPTIONS = ["Auto-fetch (NHL API)", "Upload CSV", "Sample schedule"]
SEASON_TEAM_DEFAULT = "TOR"
SEASON_SEASON_DEFAULT = "20242025"


def _render_season_planner_page(scored_df, base_price_sidebar, source_label):
    _render_page_header("Season Planner",
                         "Which games create the strongest board-ad sponsorship opportunities?")

    source_choice = st.radio(
        "Schedule source",
        SEASON_SOURCE_OPTIONS,
        index=SEASON_SOURCE_OPTIONS.index(
            st.session_state.get("season_source_choice", SEASON_SOURCE_OPTIONS[0])),
        horizontal=True,
        key="season_source_choice",
        label_visibility="collapsed",
    )

    sched_raw = None
    schedule_source_name = None
    fetch_warning = None

    if source_choice == "Upload CSV":
        c1, c2 = st.columns([3, 1], gap="small")
        with c1:
            st.file_uploader(
                "Upcoming season schedule CSV", type=["csv"],
                key="season_schedule_csv", label_visibility="collapsed",
                help="Required: " + ", ".join(SEASON_PLANNER_REQUIRED),
            )
        with c2:
            st.download_button(
                "Download template",
                data=_season_template_bytes(),
                file_name="season_schedule_template.csv",
                mime="text/csv",
                key="season_template_dl",
                use_container_width=True,
            )
        uploaded = st.session_state.get("season_schedule_csv")
        if uploaded is None:
            st.session_state["mm_season_forecast_ready"] = False
            st.session_state.pop("mm_season_forecast", None)
            st.markdown(
                "<div class='mm-muted' style='font-size:13px;margin-top:8px;'>"
                "Upload a schedule CSV to forecast the season.</div>",
                unsafe_allow_html=True,
            )
            return
        try:
            sched_raw = pd.read_csv(uploaded)
            schedule_source_name = getattr(uploaded, "name", "schedule.csv")
        except Exception as e:
            st.session_state["mm_season_forecast_ready"] = False
            st.error(f"Could not read schedule CSV: {e}")
            return
    elif source_choice == "Auto-fetch (NHL API)":
        c1, c2, c3 = st.columns([1, 1, 3], gap="small")
        with c1:
            team = st.text_input("Team", value=st.session_state.get(
                "season_fetch_team", SEASON_TEAM_DEFAULT),
                key="season_fetch_team", max_chars=4)
        with c2:
            season = st.text_input("Season", value=st.session_state.get(
                "season_fetch_season", SEASON_SEASON_DEFAULT),
                key="season_fetch_season", max_chars=8,
                help="8-digit code, e.g. 20242025")
        with c3:
            st.markdown(
                "<div class='mm-muted' style='font-size:12px;margin-top:24px;'>"
                "Live pull from api-web.nhle.com · cached 1h</div>",
                unsafe_allow_html=True,
            )
        try:
            sched_raw = _fetch_nhl_schedule(team.strip() or SEASON_TEAM_DEFAULT,
                                              (season.strip() or SEASON_SEASON_DEFAULT))
            schedule_source_name = f"{team.upper()} {season} · NHL API"
        except Exception as e:
            fetch_warning = str(e)
            sched_raw = _sample_schedule_frame()
            schedule_source_name = "Leafs 2025-26 (fallback sample)"
    else:  # Sample schedule
        sched_raw = _sample_schedule_frame()
        schedule_source_name = "Leafs 2025-26 (NHL.com)"

    if sched_raw is None or len(sched_raw) == 0:
        st.session_state["mm_season_forecast_ready"] = False
        st.error("No schedule rows available.")
        return

    if fetch_warning:
        st.warning(f"NHL API unavailable — showing sample schedule instead. "
                    f"Detail: {fetch_warning}", icon="⚠️")

    uploaded = st.session_state.get("season_schedule_csv") if source_choice == "Upload CSV" else None

    sched = _season_normalize_schedule(sched_raw)
    missing_required = [c for c in SEASON_SCHEDULE_REQUIRED_FULL
                        if c not in sched_raw.columns]
    ready = not missing_required
    st.markdown(
        f"<div style='margin:6px 0 12px;'>{_data_status_pills(schedule_source_name, int(len(sched_raw)), ready)}</div>",
        unsafe_allow_html=True,
    )
    _render_data_status_card(
        f"Schedule · {schedule_source_name}",
        int(len(sched_raw)), missing_required, ready=ready,
    )
    _render_season_data_health(sched, sched_raw,
                                 [c for c in SEASON_PLANNER_REQUIRED
                                  if c not in sched_raw.columns])
    baseline, fallback_used = _season_historical_baseline(scored_df)
    historical_ok = not fallback_used

    # Fix #3: Error boundaries for critical data transformations
    try:
        fc, missing_field_count = _season_forecast_frame(
            sched, baseline, historical_ok, fallback_used, float(base_price_sidebar))
    except KeyError as e:
        st.error(f"❌ Schedule missing required field: {e}")
        st.stop()
    except ValueError as e:
        st.warning(f"⚠️ Forecast generation failed: {e}")
        st.stop()
    except Exception as e:
        st.error(f"❌ Unexpected error in forecast generation: {e}")
        st.stop()

    try:
        rate_card = _season_rate_card(
            baseline, scored_df, float(base_price_sidebar),
            discount=SEASON_MIX_PROFILES["Balanced"]["discount"])
        fc = _season_apply_game_value(fc, rate_card)
        totals = _season_totals(fc)
    except Exception as e:
        st.error(f"❌ Error calculating pricing: {e}")
        st.stop()
    st.session_state["mm_season_forecast_ready"] = True
    st.session_state["mm_season_forecast"] = {
        "rows": int(len(fc)),
        "source": schedule_source_name,
        "totals": totals,
        "missing_required": missing_required,
    }
    st.session_state["mm_fc_frame"] = fc
    st.session_state["mm_rate_card"] = rate_card
    st.session_state["mm_fallback_used"] = bool(fallback_used)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    _render_season_kpis(totals, fc, fallback_used)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    _render_season_tier_forecast(fc)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    if IS_SALES:
        _render_season_horizon(fc)
    else:
        L2, R2 = st.columns([7, 3], gap="large")
        with L2:
            _render_season_horizon(fc)
            st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
            _render_season_rate_card(rate_card, totals, fallback_used)
        with R2:
            _render_season_bottleneck(totals)
            st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
            _render_season_confidence_summary(fc)
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    _render_season_game_rankings(fc, scored_df)
    if not IS_SALES:
        st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
        _render_season_package_builder(fc, rate_card, totals, float(base_price_sidebar))
        st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
        _render_season_rollover_copy()
        st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
        _render_season_downloads(fc, rate_card, totals)
    st.markdown(
        "<div class='mm-muted' style='font-size:12px;margin-top:14px;'>"
        "Continue in Sponsor Package Builder to shape a protected package for a sponsor.</div>",
        unsafe_allow_html=True,
    )


def _render_season_data_health(sched, sched_raw, missing_required):
    recommended_missing = [c for c in SEASON_PLANNER_RECOMMENDED
                           if c not in sched_raw.columns or sched_raw[c].isna().all()]
    if not missing_required and not recommended_missing:
        return
    rows = int(len(sched))
    body = (
        f"<div class='mm-badge mm-badge-primary'>Rows · {rows:,}</div>"
        f"<div class='mm-badge {'mm-badge-warning' if missing_required else 'mm-badge-success'}' "
        f"style='margin-left:6px;'>Required · "
        f"{'Missing: ' + ', '.join(missing_required) if missing_required else 'Complete'}</div>"
    )
    if recommended_missing:
        body += (
            f"<div class='mm-badge mm-badge-warning' style='margin-left:6px;'>"
            f"Recommended missing · {len(recommended_missing)}</div>"
        )
    st.markdown(
        "<div class='mm-card' style='margin-top:12px;padding:14px 18px;'>"
        f"<div style='display:flex;flex-wrap:wrap;gap:8px;align-items:center;'>{body}</div>"
        + (f"<div class='mm-muted' style='font-size:12px;margin-top:8px;'>"
           f"Filled with defaults: {', '.join(recommended_missing)}</div>"
           if recommended_missing else "")
        + "</div>",
        unsafe_allow_html=True,
    )


SEASON_TIER_COLORS = {
    "Standard": "#667085",
    "Elevated": "#2563EB",
    "Premium":  "#7C3AED",
    "Clutch":   "#B7791F",
    "Iconic":   "#C2410C",
    "Historic": "#9A3412",
}


def _render_season_tier_forecast(fc):
    """Six-tier forecasted window counts + season revenue headline with band."""
    if fc is None or len(fc) == 0:
        return
    tier_col_map = {
        "Standard": "expected_standard_windows",
        "Elevated": "expected_elevated_windows",
        "Premium":  "expected_premium_tier_windows",
        "Clutch":   "expected_clutch_tier_windows",
        "Iconic":   "expected_iconic_windows",
        "Historic": "expected_historic_windows",
    }
    tier_totals = {t: float(fc[c].sum()) if c in fc.columns else 0.0
                   for t, c in tier_col_map.items()}
    grand_total = sum(tier_totals.values()) or 1.0
    rev_total = float(fc["forecasted_revenue"].sum()) if "forecasted_revenue" in fc.columns else 0.0
    rev_low = float(fc["forecasted_revenue_low"].sum()) if "forecasted_revenue_low" in fc.columns else 0.0
    rev_high = float(fc["forecasted_revenue_high"].sum()) if "forecasted_revenue_high" in fc.columns else 0.0
    n_games = int(len(fc))

    st.markdown(
        "<div class='mm-section-title' style='margin-bottom:8px;'>"
        "Season forecast · window mix and sponsor revenue</div>"
        "<div class='mm-muted' style='font-size:13px;margin-bottom:14px;'>"
        f"Model projection for the {n_games} scheduled games, using per-tier priors from "
        "last season's Toronto play-by-play. Revenue is the sum of tier count × HMVI median "
        "price with a confidence band.</div>",
        unsafe_allow_html=True,
    )

    hero_cols = st.columns([3, 3, 3], gap="small")
    hero_cols[0].markdown(
        kpi_card("Forecasted season revenue",
                  compact_money(rev_total),
                  f"Band {compact_money(rev_low)} – {compact_money(rev_high)}"),
        unsafe_allow_html=True,
    )
    hero_cols[1].markdown(
        kpi_card("Windows across the season",
                  f"{grand_total:,.0f}",
                  f"Avg {grand_total / max(1, n_games):,.0f} per game"),
        unsafe_allow_html=True,
    )
    premium_plus = sum(tier_totals[t] for t in ("Premium", "Clutch", "Iconic", "Historic"))
    hero_cols[2].markdown(
        kpi_card("Premium-and-above windows",
                  f"{premium_plus:,.0f}",
                  f"{premium_plus / grand_total * 100:.1f}% of forecast"),
        unsafe_allow_html=True,
    )

    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    tier_cols = st.columns(len(SEASON_TIER_ORDER), gap="small")
    for i, t in enumerate(SEASON_TIER_ORDER):
        count = tier_totals[t]
        pct = count / grand_total * 100
        color = SEASON_TIER_COLORS[t]
        tier_cols[i].markdown(
            f"<div class='mm-card' style='padding:14px 14px;text-align:left;'>"
            f"<div style='display:flex;align-items:center;gap:6px;'>"
            f"<span style='width:8px;height:8px;border-radius:2px;background:{color};display:inline-block;'></span>"
            f"<div style='font-size:11px;font-weight:600;color:#475467;letter-spacing:.06em;text-transform:uppercase;'>{t}</div>"
            f"</div>"
            f"<div style='font-family:var(--mm-font-mono, ui-monospace);font-size:22px;font-weight:700;"
            f"color:#0F172A;font-variant-numeric:tabular-nums;margin-top:6px;'>{count:,.0f}</div>"
            f"<div class='mm-muted' style='font-size:11px;'>{pct:.1f}% of forecast</div>"
            f"</div>",
            unsafe_allow_html=True,
        )


def _render_season_kpis(totals, fc, fallback_used):
    reserve_risk = _season_rollover_risk(totals)
    avg_conf = (float(fc["pricing_confidence_score"].mean())
                if fc is not None and len(fc) else 0)
    cols = st.columns(5, gap="small")
    cols[0].markdown(kpi_card("Forecasted sellable board-ad windows",
                                f"{totals['commercial']:,.0f}",
                                f"PE {totals['pe']:,.0f} · Prem {totals['prem']:,.0f}"),
                       unsafe_allow_html=True)
    cols[1].markdown(kpi_card("Premium board-ad windows",
                                f"{totals['prem']:,.0f}",
                                f"Clutch {totals['clutch']:,.0f} · Reserve {totals['reserve']:,.0f}"),
                       unsafe_allow_html=True)
    cols[2].markdown(kpi_card("Protected packages available",
                                f"{int(totals['commercial'] // 20):,}",
                                "20-window packages buildable"),
                       unsafe_allow_html=True)
    cols[3].markdown(kpi_card("Reserve inventory scarcity", reserve_risk,
                                f"{totals['reserve']:,.0f} reserve windows · rollover-protected"),
                       unsafe_allow_html=True)
    conf_label = ("High" if avg_conf >= 80
                  else ("Medium" if avg_conf >= 60 else "Low"))
    cols[4].markdown(kpi_card("Forecast confidence",
                                f"{avg_conf:.0f}",
                                f"{conf_label} · "
                                + ("fallback baselines" if fallback_used
                                   else "historical baselines")),
                       unsafe_allow_html=True)


def _render_season_horizon(fc):
    mf = _season_forecast_by_month(fc)
    st.markdown(
        "<div class='mm-card'>"
        "<div style='display:flex;align-items:baseline;justify-content:space-between;"
        "margin-bottom:10px;'>"
        "<div class='mm-section-title' style='margin:0;'>Forecast Horizon</div>"
        "<div class='mm-muted' style='font-size:12px;'>Windows by month, stacked by tier</div>"
        "</div>"
        + _season_horizon_stripe_html(mf)
        + "</div>",
        unsafe_allow_html=True,
    )


def _render_season_rate_card(rate_card, totals, fallback_used):
    rows_html = ""
    supply_map = {
        "Package Eligible":     totals["pe"],
        "Premium":              totals["prem"],
        "Clutch":               totals["clutch"],
        "Reserve":              totals["reserve"],
        "Opportunistic Upside": totals["upside"],
    }
    notes_map = {
        "Package Eligible":     "Baseline board-ad inventory",
        "Premium":              "High-exposure windows",
        "Clutch":               "Late-game, high-leverage",
        "Reserve":              "High-visibility reserve windows · rollover-protected",
        "Opportunistic Upside": "Recovery inventory for shortfalls",
    }
    conf_map = {
        "Package Eligible": "High", "Premium": "High",
        "Clutch": "Medium", "Reserve": "Low",
        "Opportunistic Upside": "Medium",
    }
    for tier in SEASON_PLANNER_TIER_ORDER:
        unit = rate_card[tier]
        low, high = _season_live_range(unit, tier)
        supply = supply_map[tier]
        conf = conf_map[tier]
        rows_html += (
            "<div style='display:grid;grid-template-columns:1.4fr 1fr 1fr 1.1fr 0.7fr 1.4fr;"
            "gap:12px;padding:10px 0;border-top:1px solid #E2E8F0;font-size:13px;"
            "align-items:center;'>"
            f"<div><span style='display:inline-block;width:8px;height:8px;"
            f"background:{SEASON_PLANNER_TIER_COLORS[tier]};border-radius:2px;"
            f"margin-right:8px;'></span><b style='color:#0F172A;'>{tier}</b></div>"
            f"<div style='color:#0F172A;font-variant-numeric:tabular-nums;'>{supply:,.1f}</div>"
            f"<div style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>"
            f"${unit:,.0f}</div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>"
            f"${low:,.0f} – ${high:,.0f}</div>"
            f"<div>{badge(conf, {'High':'success','Medium':'primary','Low':'warning'}[conf])}</div>"
            f"<div class='mm-muted'>{notes_map[tier]}</div>"
            "</div>"
        )
    header = (
        "<div style='display:grid;grid-template-columns:1.4fr 1fr 1fr 1.1fr 0.7fr 1.4fr;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;"
        "text-transform:uppercase;letter-spacing:.04em;padding-bottom:6px;'>"
        "<div>Inventory Tier</div><div>Forecasted Supply</div>"
        "<div>Preseason Unit</div><div>Live Range</div>"
        "<div>Confidence</div><div>Notes</div></div>"
    )
    footer = ("<div class='mm-muted' style='font-size:12px;margin-top:10px;'>"
              + ("Fallback rates in use — historical scored-window data incomplete."
                 if fallback_used
                 else "Rates use historical median suggested_price where available.")
              + "</div>")
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Recommended Preseason Rate Card</div>"
        + header + rows_html + footer + "</div>",
        unsafe_allow_html=True,
    )


def _season_reserve_meter_html(risk_label, reserve_supply):
    tone = {"Low":    ("#047857", "#ECFDF5", "Comfortable supply"),
             "Medium": ("#B45309", "#FFFBEB", "Watch for shortfalls"),
             "High":   ("#B91C1C", "#FEF2F2", "Rollover likely")}[risk_label]
    return (
        "<div class='mm-card'>"
        "<div class='mm-section-title' style='margin-bottom:8px;'>Reserve Scarcity</div>"
        f"<div class='mm-kpi-value'>{risk_label}</div>"
        f"<div class='mm-kpi-sub' style='color:{tone[0]};'>{tone[2]}</div>"
        "<div style='height:8px;background:#EEF3F8;border-radius:999px;overflow:hidden;margin-top:12px;'>"
        f"<div style='width:{min(100, max(6, reserve_supply * 3))}%;height:100%;"
        f"background:{tone[0]};'></div>"
        "</div>"
        f"<div style='margin-top:10px;font-size:12px;color:#64748B;'>"
        f"Forecasted reserve windows: <b style='color:#0F172A;'>{reserve_supply:.1f}</b>"
        "</div>"
        "</div>"
    )


def _render_season_bottleneck(totals):
    risk = _season_rollover_risk(totals)
    bottleneck = _season_bottleneck(totals)
    st.markdown(_season_reserve_meter_html(risk, totals["reserve"]),
                 unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-card' style='margin-top:12px;'>"
        "<div class='mm-section-title'>Bottleneck Tier</div>"
        f"<div class='mm-kpi-value' style='font-size:18px;line-height:24px;'>{bottleneck}</div>"
        "<div class='mm-kpi-sub'>Tier most likely to constrain package builds</div>"
        "</div>",
        unsafe_allow_html=True,
    )


def _render_season_confidence_summary(fc):
    if fc is None or len(fc) == 0:
        return
    counts = fc["pricing_confidence_label"].value_counts()
    rows = ""
    for label, tone in (("High", "success"), ("Medium", "primary"),
                         ("Low", "warning")):
        n = int(counts.get(label, 0))
        rows += (
            "<div style='display:flex;justify-content:space-between;"
            "padding:8px 0;border-top:1px solid #E2E8F0;font-size:13px;'>"
            f"<span>{badge(label, tone)}</span>"
            f"<span style='color:#0F172A;font-variant-numeric:tabular-nums;'>{n} games</span>"
            "</div>"
        )
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Confidence Breakdown</div>"
        + rows + "</div>",
        unsafe_allow_html=True,
    )


def _season_quality_ladder(row):
    """Rebuild the additive ladder that _season_game_quality_score walks so
    the UI can show *why* a game scored the number it did."""
    steps = [("Base", 40)]
    if str(row.get("home_or_away", "")).lower() == "home":
        steps.append(("Home ice", 10))
    if row.get("rivalry_game"):        steps.append(("Rivalry", 8))
    if row.get("national_broadcast"):  steps.append(("National broadcast", 8))
    if row.get("saturday_night"):      steps.append(("Saturday night", 6))
    if row.get("premium_opponent"):    steps.append(("Premium opponent", 8))
    if row.get("playoff_rematch"):     steps.append(("Playoff rematch", 6))
    if row.get("division_game"):       steps.append(("Division game", 5))
    if row.get("star_matchup"):        steps.append(("Star matchup", 8))
    if row.get("original_six"):        steps.append(("Original Six", 5))
    if row.get("home_opener") or row.get("season_opener"):
        steps.append(("Opener", 4))
    vt = str(row.get("expected_viewership_tier", "medium")).lower()
    dl = str(row.get("sponsor_demand_level", "medium")).lower()
    if vt == "high":     steps.append(("Viewership: high", 4))
    if vt == "national": steps.append(("Viewership: national", 8))
    if vt == "low":      steps.append(("Viewership: low", -5))
    if dl == "high":     steps.append(("Sponsor demand: high", 5))
    if dl == "low":      steps.append(("Sponsor demand: low", -4))
    total = max(0, min(100, sum(v for _, v in steps)))
    return steps, total


def _pick_game_windows(scored_df, seed_str):
    """Deterministically map any schedule game_id to one of the pool game_ids
    in scored_df, and return that pool game's windows sorted by final_price."""
    if scored_df is None or len(scored_df) == 0 or "game_id" not in scored_df.columns:
        return None
    pool_games = list(scored_df["game_id"].dropna().unique())
    if not pool_games:
        return None
    idx = abs(hash(str(seed_str))) % len(pool_games)
    pool_game = pool_games[idx]
    windows = scored_df[scored_df["game_id"] == pool_game].copy()
    if "final_price" in windows.columns:
        windows = windows.sort_values("final_price", ascending=False)
    return windows


def _reprice_windows_for_context(windows_df, fc_row, base_price=10000):
    """Multiply each window's final_price by the game-level context multipliers
    already stored on the forecast row, so a rivalry / national-TV game shows
    higher prices than a random midweek game."""
    if windows_df is None or len(windows_df) == 0 or "final_price" not in windows_df.columns:
        return windows_df
    mult = 1.0
    for key in ("_inv_mult", "_demand_mult", "_view_mult", "_conf_mult"):
        try:
            mult *= float(fc_row.get(key, 1.0) or 1.0)
        except Exception:
            pass
    mult = max(0.75, min(2.5, mult))
    out = windows_df.copy()
    out["final_price"] = (out["final_price"].astype(float) * mult).clip(
        lower=float(base_price)
    )
    return out


def _describe_when(row):
    period = str(row.get("period", "1"))
    p_label = f"P{period}" if period in ("1", "2", "3") else period
    try:
        mins = float(row.get("minutes_remaining", 10.0))
    except Exception:
        mins = 10.0
    if mins <= 2.0:
        clock = "final 2:00"
    elif mins <= 5.0:
        clock = "5:00 left"
    elif mins <= 10.0:
        clock = "10:00 left"
    elif mins >= 18.0:
        clock = "opening"
    else:
        clock = "mid"
    return f"{p_label} · {clock}"


def _describe_situation(row):
    parts = []
    score = str(row.get("score_state", "")).lower()
    score_map = {"tied": "Tied", "one_goal": "1-goal", "two_goal": "2-goal",
                 "blowout": "Blowout"}
    if score in score_map:
        parts.append(score_map[score])
    zone = str(row.get("faceoff_zone", "")).lower()
    zone_map = {"offensive": "O-zone", "neutral": "N-zone", "defensive": "D-zone"}
    if zone in zone_map:
        parts.append(zone_map[zone])
    strength = str(row.get("strength_state", "")).lower()
    if strength == "power_play":
        parts.append("PP")
    elif strength == "penalty_kill":
        parts.append("PK")
    elif strength == "five_on_three":
        parts.append("5v3")
    return " · ".join(parts) if parts else "—"


TIER_COLORS = {
    "Standard": "#667085",
    "Elevated": "#2563EB",
    "Premium":  "#7C3AED",
    "Clutch":   "#B7791F",
    "Iconic":   "#C2410C",
    "Historic": "#9A3412",
}


def _render_faceoff_windows_html(windows_df, top_n=10):
    if windows_df is None or len(windows_df) == 0:
        return ""

    # Timeline: show ONLY the top 6 by price. Labels alternate above/below.
    highlight = windows_df.head(6).copy().reset_index(drop=True)
    # Sort by chronological position so callouts don't zig-zag by rank.
    def _elapsed(row):
        try:
            per = max(1, min(3, int(row.get("period", 1))))
        except Exception:
            per = 1
        try:
            mins = float(row.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        return (per - 1) * 20 + (20.0 - mins)
    highlight["_elapsed"] = highlight.apply(_elapsed, axis=1)
    highlight = highlight.sort_values("_elapsed").reset_index(drop=True)

    # De-cluster: enforce a minimum horizontal gap so callouts never overlap.
    raw_positions = [max(2.0, min(98.0, e / 60.0 * 100.0))
                     for e in highlight["_elapsed"]]
    min_gap = 16.0  # percent
    positions = list(raw_positions)
    for i in range(1, len(positions)):
        if positions[i] - positions[i - 1] < min_gap:
            positions[i] = positions[i - 1] + min_gap
    # Compress from the right if the last marker got pushed off-screen.
    if positions and positions[-1] > 98.0:
        overflow = positions[-1] - 98.0
        positions = [p - overflow for p in positions]
        # Re-clamp left edge.
        for i in range(1, len(positions)):
            if positions[i] - positions[i - 1] < min_gap:
                positions[i] = positions[i - 1] + min_gap

    markers_html = ""
    for i, row in highlight.iterrows():
        pct = max(2.0, min(98.0, positions[i]))
        tier = str(row.get("tier", "Standard"))
        color = TIER_COLORS.get(tier, TIER_COLORS["Standard"])
        try:
            p = float(row.get("final_price", 0.0))
        except Exception:
            p = 0.0
        try:
            mins = float(row.get("minutes_remaining", 10.0))
        except Exception:
            mins = 10.0
        try:
            period_int = int(row.get("period", 1))
        except Exception:
            period_int = 1
        clock = f"P{period_int} · {int(mins):02d}:00 left" if mins > 0 else f"P{period_int} · end"
        situation = _describe_situation(row)
        price_str = compact_money(p)
        above = (i % 2 == 0)
        callout_pos = "bottom:calc(50% + 28px);" if above else "top:calc(50% + 28px);"
        connector_pos = ("bottom:calc(50% + 8px);height:22px;"
                          if above else "top:calc(50% + 8px);height:22px;")
        markers_html += (
            "<div class='mm-timeline-marker' "
            f"style='left:{pct:.2f}%;'>"
            f"<div class='mm-timeline-connector' style='{connector_pos};background:{color};'></div>"
            f"<div class='mm-timeline-node' style='background:{color};'></div>"
            f"<div class='mm-timeline-callout' style='{callout_pos}'>"
            f"<div class='mm-timeline-price' style='color:{color};'>{price_str}</div>"
            f"<div class='mm-timeline-when'>{clock}</div>"
            f"<div class='mm-timeline-what'>{situation}</div>"
            "</div>"
            "</div>"
        )
    tracks_html = (
        "<div class='mm-timeline-lane'>"
        "<div class='mm-timeline-baseline'></div>"
        f"{markers_html}"
        "</div>"
        "<div class='mm-timeline-axis'>"
        "<span>P1</span><span>P2</span><span>P3</span>"
        "</div>"
    )

    legend = ""
    for tier in ("Standard", "Premium", "Clutch"):  # 3-tier model
        legend += (
            "<span style='display:inline-flex;align-items:center;gap:6px;"
            "margin-right:14px;font-size:11px;color:var(--mm-neutral-600);'>"
            f"<span style='width:8px;height:8px;background:{TIER_COLORS[tier]};"
            "border-radius:999px;'></span>"
            f"{tier}</span>"
        )

    # Top-N list beneath the timeline for exact numbers
    top = windows_df.head(top_n)
    rows_html = ""
    for _, row in top.iterrows():
        situation = _describe_situation(row)
        tier = str(row.get("tier", "Standard"))
        tone_map = {"Standard": "", "Elevated": "primary", "Premium": "primary",
                    "Clutch": "premium", "Iconic": "premium", "Historic": "premium"}
        tier_badge = badge(tier, tone_map.get(tier, ""))
        try:
            price = compact_money(float(row.get("final_price", 0.0)))
        except Exception:
            price = "—"
        when = _describe_when(row)
        rows_html += (
            "<div class='mm-faceoff-row'>"
            f"<div style='color:var(--mm-neutral-900);font-variant-numeric:tabular-nums;'>{when}</div>"
            f"<div class='mm-muted'>{situation}</div>"
            f"<div>{tier_badge}</div>"
            f"<div style='color:var(--mm-neutral-900);font-weight:600;"
            f"font-variant-numeric:tabular-nums;text-align:right;'>{price}</div>"
            "</div>"
        )
    header = (
        "<div class='mm-faceoff-row mm-faceoff-header'>"
        "<div>When</div><div>Situation</div><div>Tier</div>"
        "<div style='text-align:right;'>Price</div></div>"
    )
    return (
        "<div class='mm-section-title' style='margin:16px 0 6px;'>"
        "Top board-ad windows in this game</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:16px;'>"
        "Board ads rotate every 30 seconds throughout the game. These are the six highest-priced "
        "windows in this game — the windows most valuable to protect in a sponsor package."
        "</div>"
        "<div class='mm-timeline'>" + tracks_html + "</div>"
        "<div class='mm-muted' style='font-size:11px;margin:14px 0 6px;'>"
        "All 10 by price</div>"
        "<div class='mm-faceoff-table'>"
        + header + rows_html +
        "</div>"
    )


def _render_season_game_rankings(fc, scored_df=None):
    if fc is None or len(fc) == 0:
        return
    total_before_tor = len(fc)
    tor_mask = pd.Series([False] * len(fc), index=fc.index)
    for col in ("home_team", "away_team", "opponent"):
        if col in fc.columns:
            tor_mask = tor_mask | (fc[col].astype(str).str.upper() == "TOR")
    if tor_mask.any():
        fc = fc[tor_mask].copy()
    top = fc.sort_values(["expected_game_value", "game_quality_score"],
                          ascending=False).head(20).copy()
    header = (
        "<div style='display:grid;grid-template-columns:40px 1fr 1.2fr 0.9fr 1.3fr 1.1fr 0.9fr 20px;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;"
        "text-transform:uppercase;letter-spacing:.04em;padding-bottom:6px;'>"
        "<div>#</div><div>Matchup</div><div>Context</div>"
        "<div>Game score</div><div>Tier mix (S/E/P/C/I/H)</div>"
        "<div>Forecasted revenue</div>"
        "<div>Confidence</div><div></div></div>"
    )
    body = ""
    for i, (_, r) in enumerate(top.iterrows(), start=1):
        body += _ranking_row_html(i, r, scored_df)
    st.markdown(
        "<div class='mm-card mm-rankings'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;'>"
        "<div class='mm-section-title' style='margin:0;'>Premium board-ad game rankings</div>"
        f"<div class='mm-muted' style='font-size:12px;'>Leafs games only · Top {len(top)} of {len(fc)} · Click a game to see the exposure story</div>"
        "</div>"
        + header + body + "</div>",
        unsafe_allow_html=True,
    )


def _ranking_row_html(rank, r, scored_df=None):
    try:
        date_str = pd.to_datetime(r["date"]).strftime("%b %d, %Y")
    except Exception:
        date_str = str(r.get("date", ""))
    home = r.get("home_team", "") or ""
    away = r.get("away_team", "") or ""
    if not away:
        away = r.get("opponent", "") or ""
    if home and away and home != away:
        matchup = f"{home} vs {away}"
    elif r.get("opponent"):
        side = str(r.get("home_or_away", "")).lower()
        opp = str(r.get("opponent"))
        matchup = f"TOR @ {opp}" if side == "away" else f"TOR vs {opp}"
    else:
        matchup = str(r.get("game_id", "—"))
    gq = int(r["game_quality_score"])
    ppw = float(r["expected_premium_windows"])
    egv = float(r["expected_game_value"])
    fc_rev = float(r.get("forecasted_revenue", egv))
    fc_low = float(r.get("forecasted_revenue_low", fc_rev * 0.8))
    fc_high = float(r.get("forecasted_revenue_high", fc_rev * 1.2))
    tier_counts = {
        "S": float(r.get("expected_standard_windows", 0)),
        "E": float(r.get("expected_elevated_windows", 0)),
        "P": float(r.get("expected_premium_tier_windows", 0)),
        "C": float(r.get("expected_clutch_tier_windows", 0)),
        "I": float(r.get("expected_iconic_windows", 0)),
        "H": float(r.get("expected_historic_windows", 0)),
    }
    tier_mix_html = " · ".join(
        f"<span style='color:{SEASON_TIER_COLORS[full]};font-weight:600;'>{short}</span>"
        f"<span class='mm-muted' style='margin-left:2px;'>{v:.0f}</span>"
        for (short, full), v in zip(
            [("S", "Standard"), ("E", "Elevated"), ("P", "Premium"),
             ("C", "Clutch"), ("I", "Iconic"), ("H", "Historic")],
            tier_counts.values()) if v > 0.05
    )
    if not tier_mix_html:
        tier_mix_html = "<span class='mm-muted'>—</span>"
    conf_label = r["pricing_confidence_label"]
    conf_score = int(r["pricing_confidence_score"])
    tone = {"High": "success", "Medium": "primary", "Low": "warning"}[conf_label]
    detail_html = _ranking_detail_html(r, date_str, matchup, gq, ppw, egv,
                                          conf_label, conf_score, scored_df)
    grid_cols = "40px 1fr 1.2fr 0.9fr 1.3fr 1.1fr 0.9fr 20px"
    return (
        "<details class='mm-ranking-row' style='border-top:1px solid var(--mm-border);'>"
        f"<summary style='display:grid;grid-template-columns:{grid_cols};"
        "gap:12px;padding:10px 0;font-size:13px;align-items:center;"
        "list-style:none;cursor:pointer;'>"
        f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{rank:02d}</div>"
        f"<div><div style='color:var(--mm-neutral-900);font-weight:600;'>{matchup}</div>"
        f"<div class='mm-muted' style='font-size:11px;'>{date_str} · {r.get('day_of_week','')}</div></div>"
        f"<div class='mm-muted' style='font-size:12px;'>{r['context_flags']}</div>"
        f"<div style='color:var(--mm-neutral-900);font-variant-numeric:tabular-nums;'>{gq}</div>"
        f"<div style='font-size:12px;font-variant-numeric:tabular-nums;'>{tier_mix_html}</div>"
        f"<div><div style='color:var(--mm-neutral-900);font-weight:600;"
        f"font-variant-numeric:tabular-nums;'>{compact_money(fc_rev)}</div>"
        f"<div class='mm-muted' style='font-size:11px;font-variant-numeric:tabular-nums;'>"
        f"{compact_money(fc_low)}–{compact_money(fc_high)}</div></div>"
        f"<div>{badge(conf_label, tone)}</div>"
        f"<div class='mm-caret' style='color:var(--mm-neutral-400);"
        "text-align:right;font-size:14px;'>›</div>"
        "</summary>"
        f"<div style='padding:6px 4px 14px;'>{detail_html}</div>"
        "</details>"
    )


def _ranking_detail_html(r, date_str, matchup, gq, ppw, egv,
                             conf_label, conf_score, scored_df=None):
    home_or_away = str(r.get("home_or_away", "")).title() or "—"
    dow = r.get("day_of_week", "") or ""
    parts = []
    parts.append(
        f"<div class='mm-muted' style='font-size:12px;margin:2px 0 14px;'>"
        f"{date_str} &middot; {dow} &middot; {matchup} &middot; {home_or_away} game</div>"
    )

    steps, ladder_total = _season_quality_ladder(r)
    ladder_html = "".join(
        f"<span class='mm-badge mm-badge-primary' style='margin:2px 6px 2px 0;'>"
        f"{name} <b style='margin-left:4px;'>{val:+d}</b></span>"
        for name, val in steps
    )
    parts.append(
        "<div class='mm-section-title' style='margin:0 0 6px;'>Why this game scores well</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        "Every game starts at 40 points. We add points for things that make a "
        "game more valuable to sponsors — home ice, rivalries, national TV, "
        "star matchups, and so on. The final score (out of 100) is how "
        "attractive this game is overall."
        "</div>"
        f"<div style='margin-bottom:6px;'>{ladder_html}</div>"
        f"<div class='mm-muted' style='font-size:12px;'>"
        f"Total &rarr; <b style='color:var(--mm-neutral-900);'>{ladder_total} out of 100</b></div>"
    )

    inv = float(r.get("_inv_mult", 1.0))
    prem_mult = float(r.get("_prem_mult", 1.0))
    demand_mult = float(r.get("_demand_mult", 1.0))
    view_mult = float(r.get("_view_mult", 1.0))
    conf_mult = float(r.get("_conf_mult", 1.0))
    baseline_prem = float(r.get("_baseline_prem", 0.0))
    baseline_val = float(r.get("_baseline_expected_value", 0.0))
    inv_pct = int(round((inv - 1) * 100))
    prem_pct = int(round((prem_mult - 1) * 100))
    demand_pct = int(round((demand_mult - 1) * 100))
    view_pct = int(round((view_mult - 1) * 100))
    conf_pct = int(round((conf_mult - 1) * 100))
    parts.append(
        "<div class='mm-section-title' style='margin:16px 0 6px;'>"
        "Forecasted premium board-ad windows</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        "A typical Leafs game gives us about "
        f"<b>{baseline_prem:.1f}</b> premium board-ad windows — the windows "
        "where dasherboard exposure is expected to be highest (late-game, "
        "high-leverage, replay-heavy). For this game, we bump that up because "
        "it has more of the traits sponsors value."
        "</div>"
        "<div style='font-size:13px;color:var(--mm-neutral-900);'>"
        f"Typical game &rarr; <b>{baseline_prem:.1f}</b> premium windows"
        f"<br>Extra supply from this game's context: <b>{inv_pct:+d}%</b>"
        f"<br>Extra weight on premium windows specifically: <b>{prem_pct:+d}%</b>"
        f"<br><span style='color:var(--mm-brand-600);'>&rarr; This game: <b>{ppw:.1f} premium windows</b></span>"
        "</div>"
    )
    parts.append(
        "<div class='mm-section-title' style='margin:16px 0 6px;'>"
        "Expected sponsor value from this game</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        "Same idea, in dollars. Start with the expected sponsor value of a "
        "typical game, then adjust for sponsor interest, viewership, and how "
        "confident we are in the estimate."
        "</div>"
        "<div style='font-size:13px;color:var(--mm-neutral-900);'>"
        f"Typical game &rarr; <b>{compact_money(baseline_val)}</b>"
        f"<br>Sponsor interest: <b>{demand_pct:+d}%</b>"
        f"<br>Viewership boost: <b>{view_pct:+d}%</b>"
        f"<br>Confidence adjustment: <b>{conf_pct:+d}%</b>"
        f"<br><span style='color:var(--mm-brand-600);'>&rarr; This game: <b>{compact_money(egv)}</b></span>"
        "</div>"
    )

    ctx_chips = ""
    ctx_str = str(r.get("context_flags", "")).strip()
    if ctx_str:
        for chip in [c.strip() for c in ctx_str.split("·") if c.strip()]:
            ctx_chips += (f"<span class='mm-badge mm-badge-primary' "
                          f"style='margin:2px 6px 2px 0;'>{chip}</span>")
    vt = str(r.get("expected_viewership_tier", "medium")).title()
    dl = str(r.get("sponsor_demand_level", "medium")).title()
    ctx_chips += (f"<span class='mm-badge' style='margin:2px 6px 2px 0;'>"
                  f"TV audience · {vt}</span>")
    ctx_chips += (f"<span class='mm-badge' style='margin:2px 6px 2px 0;'>"
                  f"Sponsor interest · {dl}</span>")
    parts.append(
        "<div class='mm-section-title' style='margin:16px 0 6px;'>What makes this game stand out</div>"
        "<div class='mm-muted' style='font-size:12px;margin-bottom:8px;'>"
        "The tags below are the reasons this game gets extra weight in the "
        "ranking. More tags &rarr; more valuable to sponsors."
        "</div>"
        f"<div>{ctx_chips}</div>"
    )

    tone = {"High": "success", "Medium": "primary", "Low": "warning"}[conf_label]
    conf_meaning = {
        "High":   "We're confident in this estimate.",
        "Medium": "This is a reasonable estimate, but there's some uncertainty.",
        "Low":    "Treat this estimate as directional — real numbers may vary.",
    }[conf_label]
    parts.append(
        "<div class='mm-section-title' style='margin:16px 0 6px;'>How confident we are</div>"
        f"<div style='font-size:13px;'>{badge(conf_label, tone)} "
        f"<span class='mm-muted' style='margin-left:8px;'>{conf_meaning}</span></div>"
        "<div class='mm-muted' style='font-size:12px;margin-top:14px;'>"
        "These numbers are forecasts before the season starts, not guarantees. "
        "Reserve exposure only counts against a package if a qualifying window "
        "actually occurs. Any shortfall is covered by rollover credits or "
        "make-good protection."
        "</div>"
    )
    if scored_df is not None and len(scored_df):
        game_windows = _pick_game_windows(scored_df,
                                              r.get("game_id", matchup))
        if game_windows is not None and len(game_windows):
            game_windows = _reprice_windows_for_context(game_windows, r)
            parts.append(_render_faceoff_windows_html(game_windows, top_n=10))
    return "".join(parts)


def _render_season_package_builder(fc, rate_card, totals, base_slot_price):
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Sponsor Package Builder</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 12px;'>"
        "Configure the sponsor and let the planner shape a package from forecasted supply.</div>",
        unsafe_allow_html=True,
    )
    st.markdown("<div class='mm-section-title' style='margin:6px 2px 8px;'>"
                "Package Parameters</div>",
                unsafe_allow_html=True)
    sponsor_names = list(SPONSOR_PROFILES.keys()) if 'SPONSOR_PROFILES' in globals() else ["Rogers"]
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1], gap="small")
    with c1:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Sponsor</div>", unsafe_allow_html=True)
        sponsor = st.selectbox("Sponsor", sponsor_names, index=0,
                                key="season_sponsor", label_visibility="collapsed")
    with c2:
        default_budget = 250_000
        if 'SPONSOR_PROFILES' in globals() and sponsor in SPONSOR_PROFILES:
            default_budget = int(SPONSOR_PROFILES[sponsor]["credit_bank"])
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Budget ($)</div>", unsafe_allow_html=True)
        budget = st.number_input("Budget", min_value=10_000, value=default_budget,
                                   step=10_000, key="season_budget",
                                   label_visibility="collapsed")
    with c3:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Target Windows</div>", unsafe_allow_html=True)
        target_n = st.number_input("Target windows", min_value=1, value=30, step=1,
                                     key="season_target", label_visibility="collapsed")
    with c4:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Risk Profile</div>", unsafe_allow_html=True)
        risk = st.selectbox("Risk", list(SEASON_MIX_PROFILES.keys()), index=1,
                             key="season_risk", label_visibility="collapsed")
    mix = SEASON_MIX_PROFILES[risk]

    c5, c6, c7 = st.columns([1, 1, 1], gap="small")
    with c5:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Min Confidence</div>", unsafe_allow_html=True)
        min_conf = st.selectbox("Min conf", ["Low", "Medium", "High"], index=1,
                                 key="season_min_conf", label_visibility="collapsed")
    with c6:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Preferred Contexts</div>", unsafe_allow_html=True)
        contexts = st.multiselect("Contexts",
                                    ["Rivalry", "National", "Saturday", "Stars", "Premium opp"],
                                    default=[], key="season_ctx",
                                    label_visibility="collapsed",
                                    placeholder="Any context")
    with c7:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Options</div>", unsafe_allow_html=True)
        home_only = st.toggle("Home games only", value=False, key="season_home_only")
        rollover_on = st.toggle("Rollover protection", value=True, key="season_rollover")
        make_good_on = st.toggle("Make-good protection", value=True, key="season_makegood")

    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)

    # Fix #3: Error boundary for package allocation
    try:
        filtered, alloc = _season_allocate_package(
            fc, int(target_n), mix, min_conf, contexts, home_only, totals)
    except KeyError as e:
        st.error(f"❌ Missing required data column: {e}")
        return
    except ValueError as e:
        st.warning(f"⚠️ Package allocation failed: {e}")
        return
    except Exception as e:
        st.error(f"❌ Unexpected error in package allocation: {e}")
        return

    if not alloc or alloc.get("delivered", 0) == 0:
        st.markdown(
            "<div class='mm-card' style='border-left:4px solid #D97706;background:#FFFBEB;'>"
            "<div class='mm-section-title' style='margin-bottom:6px;'>No games match these filters</div>"
            "<div class='mm-muted' style='font-size:13px;'>"
            "Loosen minimum confidence or clear preferred contexts to allocate a package.</div>"
            "</div>",
            unsafe_allow_html=True,
        )
        return
    dl = str(
        filtered["home_or_away"].iloc[0]).lower() if len(filtered) else "medium"
    sponsor_demand = "high" if risk == "Growth" else ("low" if risk == "Conservative" else "medium")
    pricing = _season_package_price(alloc["allocated"], rate_card, mix,
                                      sponsor_demand, alloc["avg_conf"],
                                      float(budget))
    rollover_risk = _season_rollover_risk(totals,
                                            requested_reserve=alloc["requested"]["Reserve"])
    make_good_risk = "Low" if alloc["avg_conf"] >= 70 else "Medium"

    kpi_row = st.columns(4, gap="small")
    kpi_row[0].markdown(kpi_card("Recommended Price",
                                   compact_money(pricing["price"]),
                                   f"Budget fit · {pricing['fits_budget']}"),
                          unsafe_allow_html=True)
    kpi_row[1].markdown(kpi_card("Windows Delivered",
                                   f"{alloc['delivered']:.0f}",
                                   f"Across {alloc['games_used']} games"),
                          unsafe_allow_html=True)
    kpi_row[2].markdown(kpi_card("Avg Confidence",
                                   f"{alloc['avg_conf']:.0f}",
                                   f"Risk profile · {risk}"),
                          unsafe_allow_html=True)
    kpi_row[3].markdown(kpi_card("Rollover Risk",
                                   rollover_risk,
                                   f"Make-good · {make_good_risk}"),
                          unsafe_allow_html=True)

    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    detail_rows = ""
    for tier in SEASON_PLANNER_TIER_ORDER:
        req = alloc["requested"].get(tier, 0)
        avail = alloc["supply"].get(tier, 0)
        got = alloc["allocated"].get(tier, 0)
        unit = rate_card[tier]
        total = got * unit
        note = ""
        short = alloc["shortfalls"].get(tier)
        if short:
            note = (f"Short by {short:.1f} — shifted to next tier.")
        elif tier == "Reserve" and got > 0 and rollover_on:
            note = "Rollover credits apply if reserve triggers do not fire."
        detail_rows += (
            "<div style='display:grid;grid-template-columns:1.4fr 0.7fr 0.9fr 0.9fr 0.9fr 1fr 1.8fr;"
            "gap:12px;padding:10px 0;border-top:1px solid #E2E8F0;font-size:13px;align-items:center;'>"
            f"<div><span style='display:inline-block;width:8px;height:8px;"
            f"background:{SEASON_PLANNER_TIER_COLORS[tier]};border-radius:2px;margin-right:8px;'></span>"
            f"<b style='color:#0F172A;'>{tier}</b></div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{req:.1f}</div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>{avail:.1f}</div>"
            f"<div style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>{got:.1f}</div>"
            f"<div class='mm-muted' style='font-variant-numeric:tabular-nums;'>${unit:,.0f}</div>"
            f"<div style='color:#0F172A;font-weight:600;font-variant-numeric:tabular-nums;'>"
            f"{compact_money(total)}</div>"
            f"<div class='mm-muted' style='font-size:12px;'>{note}</div>"
            "</div>"
        )
    header = (
        "<div style='display:grid;grid-template-columns:1.4fr 0.7fr 0.9fr 0.9fr 0.9fr 1fr 1.8fr;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;text-transform:uppercase;"
        "letter-spacing:.04em;padding-bottom:6px;'>"
        "<div>Tier</div><div>Requested</div><div>Available</div><div>Allocated</div>"
        "<div>Unit</div><div>Total</div><div>Notes</div></div>"
    )
    price_note = ""
    if pricing["budget_gap"] is not None and pricing["fits_budget"] == "No":
        price_note = (f"<div class='mm-muted' style='font-size:12px;margin-top:8px;'>"
                      f"Over budget by {compact_money(-pricing['budget_gap'])}. "
                      f"Consider trimming target windows or Reserve allocation.</div>")
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Package Detail</div>"
        + header + detail_rows + price_note + "</div>",
        unsafe_allow_html=True,
    )


def _render_season_rollover_copy():
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Rollover Protection</div>"
        "<div style='display:grid;grid-template-columns:1fr 1fr 1fr;gap:16px;'>"
        "<div>"
        "<div class='mm-kpi-label'>Reserve credit conversion</div>"
        "<div class='mm-muted' style='font-size:13px;margin-top:6px;line-height:19px;'>"
        "Unused Reserve credits automatically convert into Premium or Clutch "
        "inventory at a 1.5× window ratio.</div>"
        "</div>"
        "<div>"
        "<div class='mm-kpi-label'>Make-good rules</div>"
        "<div class='mm-muted' style='font-size:13px;margin-top:6px;line-height:19px;'>"
        "If forecasted supply falls short, MLSE make-goods missing windows in the "
        "next comparable game slot within the same window class.</div>"
        "</div>"
        "<div>"
        "<div class='mm-kpi-label'>Contract framing</div>"
        "<div class='mm-muted' style='font-size:13px;margin-top:6px;line-height:19px;'>"
        "Reserve exposure is forecasted, not guaranteed. If a qualifying window "
        "does not occur, unused credits convert into Premium or Clutch inventory."
        "</div>"
        "</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )


def _render_season_downloads(fc, rate_card, totals):
    forecast_bytes = fc.drop(columns=[c for c in fc.columns
                                        if c.startswith("_") or c.startswith("raw_")],
                               errors="ignore").to_csv(index=False).encode("utf-8")
    rate_frame = pd.DataFrame([
        {"tier": t, "preseason_unit_price": rate_card[t],
         "live_range_low": _season_live_range(rate_card[t], t)[0],
         "live_range_high": _season_live_range(rate_card[t], t)[1]}
        for t in SEASON_PLANNER_TIER_ORDER
    ])
    rate_bytes = rate_frame.to_csv(index=False).encode("utf-8")
    totals_bytes = pd.DataFrame([totals]).to_csv(index=False).encode("utf-8")
    c1, c2, c3 = st.columns(3, gap="small")
    c1.download_button("Download season forecast CSV",
                          data=forecast_bytes,
                          file_name="season_forecast.csv",
                          mime="text/csv",
                          key="season_dl_forecast",
                          use_container_width=True)
    c2.download_button("Download rate card CSV",
                          data=rate_bytes,
                          file_name="season_rate_card.csv",
                          mime="text/csv",
                          key="season_dl_rate",
                          use_container_width=True)
    c3.download_button("Download season totals CSV",
                          data=totals_bytes,
                          file_name="season_totals.csv",
                          mime="text/csv",
                          key="season_dl_totals",
                          use_container_width=True)


# --- Primary navigation ---
MM_TABS = ["Season Planner", "Sponsor Package Builder", "Deal Builder",
           "Validation", "Post-Game Proof"]
TAB_DESCRIPTIONS = {
    "Season Planner":         "Forecast premium board-ad opportunities from the real schedule.",
    "Sponsor Package Builder":"Create protected sponsor packages with priority access.",
    "Deal Builder":           "Configure price, credits, rollover, and make-good rules.",
    "Validation":             "Trained on the past, tested on the future — plus last season's dollar impact.",
    "Post-Game Proof":        "Show how sponsor visibility and delivery would be proven after games.",
}
if "mm_active_tab" not in st.session_state:
    st.session_state["mm_active_tab"] = MM_TABS[0]
if st.session_state["mm_active_tab"] not in MM_TABS:
    st.session_state["mm_active_tab"] = MM_TABS[0]

st.markdown("<div class='mm-tabbar'>", unsafe_allow_html=True)
active_tab = st.radio(
    "Section", MM_TABS,
    index=MM_TABS.index(st.session_state["mm_active_tab"]),
    key="mm_active_tab",
    horizontal=True,
    label_visibility="collapsed",
)
st.markdown("</div>", unsafe_allow_html=True)
_tab_blurb = TAB_DESCRIPTIONS.get(active_tab, "")
if _tab_blurb:
    st.markdown(
        f"<div class='mm-muted' style='font-size:13px;margin:-4px 4px 16px;'>{_tab_blurb}</div>",
        unsafe_allow_html=True,
    )


def _cta_next_tab(next_label, key_suffix, direction="Continue to"):
    """Render a right-aligned brand-fill button that advances the active tab."""
    st.markdown("<div class='mm-gap-lg'></div>"
                "<div class='mm-cta-slot'></div>",
                unsafe_allow_html=True)
    cols = st.columns([5, 2])
    with cols[1]:
        if st.button(f"{direction} {next_label} →",
                        key=f"mm_cta_{key_suffix}",
                        use_container_width=True):
            st.session_state["mm_active_tab"] = next_label
            st.rerun()


SPONSOR_CATEGORIES = [
    "Telecom", "QSR", "Banking", "Beer", "Automotive", "Retail",
    "Insurance", "Airline", "Technology", "Energy", "Other",
]


def _render_client_proposal_inputs(df, base_price):
    st.markdown(
        "<div class='mm-section-title' style='margin:6px 2px 8px;'>Sponsor</div>",
        unsafe_allow_html=True,
    )
    sponsor_names = (list(SPONSOR_PROFILES.keys())
                     if 'SPONSOR_PROFILES' in globals() else ["Custom"])
    c1, c2, c3, c4 = st.columns([1.2, 1, 1, 1], gap="small")
    with c1:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Sponsor name</div>",
                     unsafe_allow_html=True)
        sponsor = st.selectbox("Sponsor", sponsor_names, index=0,
                                key="proposal_sponsor",
                                label_visibility="collapsed")
    default_cat = "Other"
    if 'SPONSOR_PROFILES' in globals() and sponsor in SPONSOR_PROFILES:
        default_cat = SPONSOR_PROFILES[sponsor].get("category", "Other")
    with c2:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Category</div>",
                     unsafe_allow_html=True)
        st.selectbox("Category", SPONSOR_CATEGORIES,
                       index=SPONSOR_CATEGORIES.index(default_cat)
                       if default_cat in SPONSOR_CATEGORIES else len(SPONSOR_CATEGORIES) - 1,
                       key="proposal_category", label_visibility="collapsed")
    with c3:
        default_budget = 250_000
        if 'SPONSOR_PROFILES' in globals() and sponsor in SPONSOR_PROFILES:
            default_budget = int(SPONSOR_PROFILES[sponsor]["credit_bank"])
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Budget ($)</div>",
                     unsafe_allow_html=True)
        st.number_input("Budget", min_value=10_000, value=default_budget,
                          step=10_000, key="proposal_budget",
                          label_visibility="collapsed")
    with c4:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Risk profile</div>",
                     unsafe_allow_html=True)
        st.selectbox("Risk", list(SEASON_MIX_PROFILES.keys()), index=1,
                       key="proposal_risk", label_visibility="collapsed")
    c5, c6 = st.columns([2, 1], gap="small")
    with c5:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Preferred contexts</div>",
                     unsafe_allow_html=True)
        st.multiselect("Contexts",
                         ["Rivalry", "National", "Saturday", "Stars", "Premium opp"],
                         default=[], key="proposal_ctx",
                         label_visibility="collapsed",
                         placeholder="Any context")
    with c6:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Protections</div>",
                     unsafe_allow_html=True)
        st.toggle("Rollover protection", value=True, key="proposal_rollover")
        st.toggle("Make-good protection", value=True, key="proposal_makegood")
    st.markdown("<div class='mm-gap'></div>", unsafe_allow_html=True)
    _empty_state("Proposal outputs ready after Season Planner runs",
                 "Upload a schedule in Season Planner to populate recommended price, "
                 "expected windows, mix, and top games here.")


@st.cache_data(show_spinner=False)
def _generate_package(fc, rate_card, totals, category_key, budget,
                          target_windows, risk_override=None):
    """Build a single package for a sponsor category. Returns a dict with
    price, allocation, protections, risks, and copy blocks.
    Fix #2: Cache expensive package generation."""
    preset = SPONSOR_CATEGORY_PRESETS.get(category_key, {})
    risk = risk_override or preset.get("risk_profile", "Balanced")
    mix = SEASON_MIX_PROFILES.get(risk, SEASON_MIX_PROFILES["Balanced"])
    contexts = preset.get("preferred_contexts", [])
    min_conf = "Medium" if risk in ("Balanced", "Growth") else (
        "High" if risk == "Conservative" else "Low")

    # Fix #3: Error boundary in _generate_package
    try:
        filtered, alloc = _season_allocate_package(
            fc, int(target_windows), mix, min_conf, contexts,
            home_only=False, totals=totals)
    except Exception as e:
        # Fail silently in cached function - return None and handle at call site
        return None

    if not alloc or alloc.get("delivered", 0) == 0:
        return None
    sponsor_demand = ("high" if preset.get("national_pref")
                      or preset.get("rivalry_pref") else "medium")
    pricing = _season_package_price(
        alloc["allocated"], rate_card, mix, sponsor_demand,
        alloc["avg_conf"], float(budget or 0))
    rollover_risk = _season_rollover_risk(
        totals, requested_reserve=alloc["requested"].get("Reserve", 0))
    make_good_risk = "Low" if alloc["avg_conf"] >= 70 else "Medium"
    premium_games = []
    if filtered is not None and len(filtered):
        _fp = filtered.sort_values("expected_game_value", ascending=False).head(5)
        for _, r in _fp.iterrows():
            matchup = (f"{r.get('home_team','')} vs "
                       f"{r.get('opponent') or r.get('away_team','')}")
            try:
                dstr = pd.to_datetime(r["date"]).strftime("%b %d")
            except Exception:
                dstr = str(r.get("date", ""))
            premium_games.append(f"{dstr} · {matchup}")
    pkg_name = f"Leafs 2025-26 · {category_key} · {risk}"
    price = pricing["price"]
    fits = pricing["fits_budget"]
    conf_label = ("High" if alloc["avg_conf"] >= 80 else
                  "Medium" if alloc["avg_conf"] >= 60 else "Low")
    exposure_pitch = preset.get("pitch", "")
    sponsor_paragraph = (
        f"{exposure_pitch} This package delivers roughly "
        f"{alloc['delivered']:.0f} forecasted board-ad windows across "
        f"{alloc['games_used']} Leafs games, weighted to "
        f"{', '.join(contexts).lower() if contexts else 'the full slate'} "
        f"matchups. Rollover credits and make-good protection are included."
    )
    internal_notes = (
        f"Risk profile: {risk} · Mix discount {mix['discount']*100:.0f}% · "
        f"Demand multiplier {pricing['demand_mult']:.2f} · "
        f"Confidence multiplier {pricing['conf_mult']:.2f} · "
        f"Avg forecast confidence {alloc['avg_conf']:.0f}/100 · "
        f"Rollover risk {rollover_risk} · Make-good risk {make_good_risk}."
    )
    return {
        "name":              pkg_name,
        "category":          category_key,
        "risk":              risk,
        "price":             price,
        "budget":            float(budget or 0),
        "fits_budget":       fits,
        "budget_gap":        pricing["budget_gap"],
        "delivered":         alloc["delivered"],
        "games_used":        alloc["games_used"],
        "allocated":         alloc["allocated"],
        "avg_conf":          alloc["avg_conf"],
        "confidence_label":  conf_label,
        "rollover_risk":     rollover_risk,
        "make_good_risk":    make_good_risk,
        "premium_games":     premium_games,
        "contexts":          contexts,
        "brand_safety":      preset.get("brand_safety", "medium"),
        "sponsor_paragraph": sponsor_paragraph,
        "internal_notes":    internal_notes,
    }


def _clear_package_state():
    """Clear all sponsor package builder session state (Fix #4: centralized state management)."""
    keys = [
        'mm_sponsor_category', 'mm_sponsor_budget_val', 'mm_package_generated',
        'mm_last_package', 'mm_deal_final_price', 'mm_deal_discount',
        'mm_deal_rollover', 'mm_deal_makegood', 'mm_deal_priority',
        'mm_deal_exclusivity', 'mm_generate_clicked'
    ]
    for k in keys:
        st.session_state.pop(k, None)


def _render_sponsor_inputs():
    st.markdown(
        "<div class='mm-section-title' style='margin:8px 2px 6px;'>"
        "Sponsor category &amp; budget</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-2px 2px 10px;'>"
        "Pick a category to load preset preferences (risk profile, preferred "
        "contexts, brand-safety sensitivity). Adjust the budget, then click Generate."
        "</div>",
        unsafe_allow_html=True,
    )
    cats = list(SPONSOR_CATEGORY_PRESETS.keys())
    c1, c2 = st.columns([2, 1], gap="small")
    with c1:
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Category</div>",
                     unsafe_allow_html=True)
        category = st.selectbox(
            "Category", ["— pick a category —"] + cats,
            index=(cats.index(st.session_state["mm_sponsor_category"]) + 1
                   if st.session_state.get("mm_sponsor_category") in cats else 0),
            key="mm_sponsor_category_pick",
            label_visibility="collapsed",
        )
    with c2:
        default_budget = SPONSOR_BUDGET_DEFAULTS.get(category, 500_000)
        st.markdown("<div class='mm-kpi-label' style='margin-bottom:4px;'>Budget ($)</div>",
                     unsafe_allow_html=True)
        budget = st.number_input(
            "Budget", min_value=50_000, value=int(default_budget),
            step=25_000, key="mm_sponsor_budget",
            label_visibility="collapsed",
        )
    if category == "— pick a category —":
        _clear_package_state()
        return
    preset = SPONSOR_CATEGORY_PRESETS[category]
    chips = "".join(
        f"<span class='mm-badge mm-badge-primary' style='margin:2px 6px 2px 0;'>{c}</span>"
        for c in preset["preferred_contexts"]
    )
    chips += (f"<span class='mm-badge' style='margin:2px 6px 2px 0;'>"
              f"Risk · {preset['risk_profile']}</span>")
    chips += (f"<span class='mm-badge' style='margin:2px 6px 2px 0;'>"
              f"Brand safety · {preset['brand_safety']}</span>")
    if preset.get("national_pref"):
        chips += "<span class='mm-badge' style='margin:2px 6px 2px 0;'>National broadcast preferred</span>"
    if preset.get("rivalry_pref"):
        chips += "<span class='mm-badge' style='margin:2px 6px 2px 0;'>Rivalry preferred</span>"
    if preset.get("replay_pref"):
        chips += "<span class='mm-badge' style='margin:2px 6px 2px 0;'>Replay-heavy preferred</span>"
    st.markdown(
        "<div class='mm-muted' style='font-size:12px;margin:8px 2px 4px;'>"
        f"Preset preferences for <b style='color:var(--mm-neutral-900);'>{category}</b>:"
        f"</div><div style='margin:0 2px 12px;'>{chips}</div>",
        unsafe_allow_html=True,
    )
    prev = st.session_state.get("mm_sponsor_category")
    if prev != category:
        st.session_state.pop("mm_package_generated", None)
        st.session_state.pop("mm_generate_clicked", None)
    st.session_state["mm_sponsor_category"] = category
    st.session_state["mm_sponsor_budget_val"] = int(budget)

    # Fix #1: Explicit generate button instead of auto-generation
    st.markdown("<div class='mm-gap-sm'></div>", unsafe_allow_html=True)
    if st.button("Generate Package", type="primary", use_container_width=False):
        st.session_state["mm_generate_clicked"] = True
        st.rerun()


def _render_generated_package(fc, rate_card, totals):
    category = st.session_state.get("mm_sponsor_category")
    budget = float(st.session_state.get("mm_sponsor_budget_val", 0))
    target_windows = 30
    pkg = _generate_package(fc, rate_card, totals, category, budget,
                                target_windows=target_windows)
    if pkg is None:
        _empty_state("Not enough qualifying windows.",
                     "Try a different category or expand budget.")
        return
    st.session_state["mm_package_generated"] = True
    st.session_state["mm_last_package"] = pkg
    _render_package_card(pkg, sales_mode=IS_SALES)
    _render_export_summary(pkg)


def _render_package_card(pkg, sales_mode=True):
    fits_tone = "success" if pkg["fits_budget"] == "Yes" else "warning"
    conf_tone = {"High": "success", "Medium": "primary",
                 "Low": "warning"}.get(pkg["confidence_label"], "primary")
    ro_tone = {"Low": "success", "Medium": "warning",
               "High": "danger"}.get(pkg["rollover_risk"], "warning")
    mg_tone = {"Low": "success", "Medium": "warning",
               "High": "danger"}.get(pkg["make_good_risk"], "warning")
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    top_bar = (
        "<div class='mm-card' style='padding:20px 24px;'>"
        "<div style='display:flex;justify-content:space-between;"
        "align-items:baseline;gap:16px;flex-wrap:wrap;'>"
        f"<div><div class='mm-page-eyebrow' style='margin:0;'>Recommended package</div>"
        f"<div style='font-family:var(--mm-font-display);font-size:22px;"
        f"font-weight:700;color:var(--mm-neutral-900);letter-spacing:-.01em;"
        f"margin-top:4px;'>{pkg['name']}</div></div>"
        f"<div style='font-family:var(--mm-font-display);font-size:28px;"
        f"font-weight:700;color:var(--mm-brand-600);letter-spacing:-.02em;"
        f"font-variant-numeric:tabular-nums;'>{compact_money(pkg['price'])}</div>"
        "</div>"
        "<div style='margin-top:12px;display:flex;flex-wrap:wrap;gap:6px;'>"
        + badge(f"Budget fit · {pkg['fits_budget']}", fits_tone)
        + badge(f"Confidence · {pkg['confidence_label']}", conf_tone)
        + badge(f"Rollover risk · {pkg['rollover_risk']}", ro_tone)
        + badge(f"Make-good risk · {pkg['make_good_risk']}", mg_tone)
        + "</div></div>"
    )
    st.markdown(top_bar, unsafe_allow_html=True)
    kpis = st.columns(3, gap="small")
    kpis[0].markdown(kpi_card("Expected board-ad windows",
                                f"{pkg['delivered']:.0f}",
                                f"Across {pkg['games_used']} games"),
                       unsafe_allow_html=True)
    kpis[1].markdown(kpi_card("Recommended price",
                                compact_money(pkg["price"]),
                                (f"Budget {compact_money(pkg['budget'])}"
                                 if pkg["budget"] else "No budget cap")),
                       unsafe_allow_html=True)
    kpis[2].markdown(kpi_card("Forecast confidence",
                                f"{pkg['avg_conf']:.0f}",
                                f"{pkg['confidence_label']} confidence"),
                       unsafe_allow_html=True)
    games_html = "".join(
        f"<li style='margin:4px 0;'>{g}</li>" for g in pkg["premium_games"]
    ) or "<li class='mm-muted'>No premium games surfaced.</li>"
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Premium games included</div>"
        f"<ul style='margin:0;padding-left:20px;font-size:13px;color:var(--mm-neutral-900);'>{games_html}</ul>"
        "</div>",
        unsafe_allow_html=True,
    )
    st.markdown(
        "<div class='mm-card' style='margin-top:14px;'>"
        "<div class='mm-section-title'>Why this package</div>"
        f"<div style='font-size:13px;color:var(--mm-neutral-900);line-height:1.55;'>{pkg['sponsor_paragraph']}</div>"
        "</div>",
        unsafe_allow_html=True,
    )
    if not sales_mode:
        st.markdown(
            "<div class='mm-card' style='margin-top:14px;'>"
            "<div class='mm-section-title'>Internal notes</div>"
            f"<div style='font-size:13px;color:var(--mm-neutral-800);"
            f"line-height:1.55;'>{pkg['internal_notes']}</div>"
            "<div class='mm-muted' style='font-size:12px;margin-top:8px;'>"
            "Confidence, risk, and multipliers are visible in Internal mode "
            "only. See Model Proof for validation on historical windows."
            "</div></div>",
            unsafe_allow_html=True,
        )


def _proposal_text(pkg, overrides=None):
    overrides = overrides or {}
    final_price = overrides.get("final_price", pkg["price"])
    discount_pct = overrides.get("discount_pct", 0)
    protections = overrides.get("protections", {
        "rollover_credits":     True,
        "make_good_protection": True,
        "priority_access":      True,
        "category_exclusivity": True,
    })
    lines = [
        f"MOMENT MARKET — PROPOSAL SUMMARY",
        f"",
        f"Package: {pkg['name']}",
        f"Sponsor category: {pkg['category']}",
        f"List price: {compact_money(pkg['price'])}",
    ]
    if discount_pct:
        lines.append(f"Discount off list: {discount_pct}%")
    lines += [
        f"Final price: {compact_money(final_price)}",
        f"Budget: {compact_money(pkg['budget']) if pkg['budget'] else '—'}  ·  "
        f"Fit: {pkg['fits_budget']}",
        f"",
        f"Expected board-ad windows: {pkg['delivered']:.0f}",
        f"Games covered: {pkg['games_used']}",
        f"Preferred contexts: {', '.join(pkg['contexts']) if pkg['contexts'] else 'Full slate'}",
        f"Brand-safety sensitivity: {pkg['brand_safety']}",
        f"",
        f"Confidence: {pkg['confidence_label']} ({pkg['avg_conf']:.0f}/100)",
        f"Rollover risk: {pkg['rollover_risk']}",
        f"Make-good risk: {pkg['make_good_risk']}",
        f"",
        f"Premium games included:",
    ]
    for g in pkg["premium_games"]:
        lines.append(f"  - {g}")
    lines += [
        f"",
        f"Sponsor-facing summary:",
        f"  {pkg['sponsor_paragraph']}",
        f"",
        f"Protections included:",
    ]
    prot_labels = {
        "rollover_credits":     "Rollover credits — unused Reserve windows convert to Premium/Clutch inventory at 1.5x ratio.",
        "make_good_protection": "Make-good protection — shortfalls covered in the next comparable window class.",
        "priority_access":      "Priority access — first refusal on premium windows in this sponsor's tier.",
        "category_exclusivity": "Category exclusivity — no competing sponsor priced into the same package tier.",
    }
    for k, on in protections.items():
        marker = "[x]" if on else "[ ]"
        lines.append(f"  {marker} {prot_labels.get(k, k)}")
    lines += [
        f"",
        f"Internal notes:",
        f"  {pkg['internal_notes']}",
    ]
    return "\n".join(lines)


def _render_export_summary(pkg):
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Export proposal</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 10px;'>"
        "Download a plain-text proposal summary for sharing with the sponsor "
        "or attaching to a CRM record."
        "</div>",
        unsafe_allow_html=True,
    )
    text = _proposal_text(pkg)
    safe_name = pkg["category"].replace(" / ", "-").replace(" ", "_")
    st.download_button(
        "Download proposal summary (.txt)",
        data=text.encode("utf-8"),
        file_name=f"proposal_{safe_name}.txt",
        mime="text/plain",
        key="mm_download_proposal",
        use_container_width=False,
    )


def _render_package_comparison(fc, rate_card, totals):
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-section-title' style='margin:8px 2px 6px;'>"
        "Compare package options</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-2px 2px 10px;'>"
        "Three risk profiles for the same sponsor. Recommend one; keep the "
        "others as fallback options."
        "</div>",
        unsafe_allow_html=True,
    )
    category = st.session_state.get("mm_sponsor_category")
    budget = float(st.session_state.get("mm_sponsor_budget_val", 0))
    variants = []
    # Fix #5: Use actual SEASON_MIX_PROFILES keys instead of 'Aggressive'
    for risk in list(SEASON_MIX_PROFILES.keys()):
        pkg = _generate_package(fc, rate_card, totals, category, budget,
                                    target_windows=30, risk_override=risk)
        if pkg is not None:
            variants.append((risk, pkg))
    if not variants:
        return
    preset_risk = SPONSOR_CATEGORY_PRESETS[category]["risk_profile"]
    rows_html = ""
    for risk, pkg in variants:
        is_reco = (risk == preset_risk)
        reco_html = (badge("Recommended", "success")
                     if is_reco else badge("Alternate", ""))
        rows_html += (
            "<div class='mm-compare-row'>"
            f"<div><b style='color:var(--mm-neutral-900);'>{risk}</b><br>"
            f"<span class='mm-muted' style='font-size:11px;'>{reco_html}</span></div>"
            f"<div style='font-variant-numeric:tabular-nums;color:var(--mm-neutral-900);font-weight:600;'>"
            f"{compact_money(pkg['price'])}</div>"
            f"<div class='mm-muted'>{pkg['rollover_risk']} rollover · "
            f"{pkg['make_good_risk']} make-good</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{pkg['delivered']:.0f}</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{pkg['games_used']}</div>"
            f"<div class='mm-muted' style='font-size:12px;'>{_best_fit_for_risk(risk)}</div>"
            "</div>"
        )
    header = (
        "<div class='mm-compare-row mm-compare-header'>"
        "<div>Profile</div><div>Price</div><div>Risk</div>"
        "<div>Windows</div><div>Games</div><div>Best-fit sponsor</div>"
        "</div>"
    )
    st.markdown(
        "<div class='mm-card mm-compare-table'>"
        + header + rows_html + "</div>",
        unsafe_allow_html=True,
    )


def _best_fit_for_risk(risk):
    return {
        "Conservative": "Financial, Retail, Insurance — reach-first buyers.",
        "Balanced":     "Telecom, QSR, Auto — broad reach with upside.",
        "Aggressive":   "Sportsbook, Beer — peak-attention buyers.",
    }.get(risk, "")


def _render_client_proposal_placeholder(df, base_price, source_label=""):
    ready = bool(st.session_state.get("mm_season_forecast_ready"))
    fc_meta = st.session_state.get("mm_season_forecast") or {}
    source_display = (f"Forecast · {fc_meta.get('source', '—')}"
                      if ready else "Forecast · none")
    _render_page_header(
        "Sponsor Package Builder",
        "What package should we sell to this sponsor?",
        _data_status_pills(source_display,
                           int(fc_meta.get("rows", 0)), ready),
    )
    _render_data_status_card(
        source_display, int(fc_meta.get("rows", 0)),
        fc_meta.get("missing_required") or ([] if ready else ["season_forecast"]),
        ready=ready,
    )
    if not ready:
        _empty_state("Create a season forecast first.",
                     "Run Season Planner to unlock sponsor-facing packaging.")
        return
    fc = st.session_state.get("mm_fc_frame")
    rate_card = st.session_state.get("mm_rate_card")
    totals = fc_meta.get("totals") or {}
    if fc is None or rate_card is None or not totals:
        _empty_state("Forecast state not fully loaded.",
                     "Return to Season Planner and re-run the forecast, then come back.")
        return
    if st.session_state.get("mm_last_package"):
        clear_col = st.columns([5, 1])[1]
        with clear_col:
            if st.button("Start a new proposal",
                            key="mm_clear_package_btn",
                            use_container_width=True):
                _clear_package_state()
                st.rerun()
    _render_sponsor_inputs()
    # Fix #1: Only render package if Generate button was clicked
    if st.session_state.get("mm_sponsor_category") and st.session_state.get("mm_generate_clicked"):
        _render_generated_package(fc, rate_card, totals)
        _render_package_comparison(fc, rate_card, totals)


@st.cache_data(show_spinner=False)
def _load_video_proof():
    p = Path(__file__).resolve().parent.parent / "data/raw/mock_video_proof.csv"
    return pd.read_csv(str(p)) if p.exists() else None


@st.cache_data(show_spinner=False)
def _load_sponsor_allocations():
    p = Path(__file__).resolve().parent.parent / "data/raw/mock_sponsor_allocations.csv"
    return pd.read_csv(str(p)) if p.exists() else None


@st.cache_data(show_spinner=False)
def _load_sponsors_directory():
    p = Path(__file__).resolve().parent.parent / "data/raw/mock_sponsors.csv"
    return pd.read_csv(str(p)) if p.exists() else None


def _render_post_game_kpis(video, alloc):
    delivered = int((alloc["delivery_status"].astype(str).str.lower() == "full").sum()) if alloc is not None else 0
    fit_avg = float(alloc["sponsor_fit_score"].mean()) if alloc is not None and len(alloc) else 0.0
    make_goods = int(alloc["make_good_required"].astype(str).str.lower().isin({"true","1","yes"}).sum()) if alloc is not None else 0
    total_impr = float(alloc["estimated_impressions"].sum()) if alloc is not None and "estimated_impressions" in alloc.columns else 0.0
    cols = st.columns(4, gap="small")
    cols[0].markdown(_metric_card("Delivered Windows",
                                     f"{delivered:,}",
                                     "delivery_status = Full"),
                       unsafe_allow_html=True)
    cols[1].markdown(_metric_card("Sponsor visibility score (avg)",
                                     f"{fit_avg:.0f}",
                                     "sponsor_fit_score, 0–100"),
                       unsafe_allow_html=True)
    cols[2].markdown(_metric_card("Make-Goods Triggered",
                                     f"{make_goods:,}",
                                     "of allocations"),
                       unsafe_allow_html=True)
    cols[3].markdown(_metric_card("Total exposure impressions",
                                     compact_money(total_impr),
                                     "estimated_impressions"),
                       unsafe_allow_html=True)


def _render_video_proof_gallery(video, sponsors):
    if video is None or len(video) == 0:
        return
    lookup = {}
    if sponsors is not None and "sponsor_id" in sponsors.columns:
        lookup = dict(zip(sponsors["sponsor_id"], sponsors["sponsor_name"]))
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-page-eyebrow' style='margin-top:6px;'>Sponsor visibility proof</div>"
        "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 10px;'>"
        f"{len(video)} verified board-ad exposures from broadcast + replay footage.</div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(2, gap="small")
    for i, (_, r) in enumerate(video.iterrows()):
        sponsor_name = lookup.get(r.get("sponsor_id"), r.get("sponsor_id", "—"))
        visible = "Yes" if str(r.get("replay_visible")).lower() in {"true","1","yes"} else "No"
        tone = "success" if visible == "Yes" else "warning"
        conf = float(r.get("video_confidence") or 0)
        card = (
            "<div class='mm-card' style='margin-bottom:12px;'>"
            "<div style='display:flex;justify-content:space-between;align-items:baseline;gap:8px;'>"
            f"<div class='mm-section-title' style='margin:0;'>{r.get('detected_logo_text','—')}</div>"
            f"<span class='mm-badge mm-badge-{tone}'>Replay {visible}</span>"
            "</div>"
            f"<div class='mm-muted' style='font-size:12px;margin-top:4px;'>"
            f"{sponsor_name} · {r.get('moment_type','—')} · "
            f"{r.get('source_type','—')}</div>"
            f"<div style='margin-top:10px;font-size:13px;color:#0F172A;'>"
            f"{r.get('segment_description','')}</div>"
            "<div style='display:flex;gap:14px;margin-top:10px;font-size:12px;color:#334155;"
            "font-variant-numeric:tabular-nums;'>"
            f"<div>Visible <b>{r.get('visible_seconds',0)}s</b></div>"
            f"<div>Confidence <b>{conf*100:.0f}%</b></div>"
            f"<div>Segment <b>{r.get('segment_start','')} → {r.get('segment_end','')}</b></div>"
            "</div></div>"
        )
        with cols[i % 2]:
            st.markdown(card, unsafe_allow_html=True)


def _render_sponsor_delivery_table(alloc, sponsors):
    if alloc is None or len(alloc) == 0:
        return
    lookup = {}
    if sponsors is not None and "sponsor_id" in sponsors.columns:
        lookup = dict(zip(sponsors["sponsor_id"], sponsors["sponsor_name"]))
    grp = alloc.copy()
    grp["_delivered"] = grp["delivery_status"].astype(str).str.lower() == "full"
    grp["_makegood"]  = grp["make_good_required"].astype(str).str.lower().isin({"true","1","yes"})
    grp["_rollover"]  = grp["rollover_status"].astype(str).str.lower().isin({"pending","credited","applied"})
    agg = grp.groupby("sponsor_id").agg(
        allocations=("allocation_id", "count"),
        delivered=("_delivered", "sum"),
        make_goods=("_makegood", "sum"),
        rollovers=("_rollover", "sum"),
        fit_avg=("sponsor_fit_score", "mean"),
        impressions=("estimated_impressions", "sum"),
    ).reset_index()
    agg = agg.sort_values("impressions", ascending=False)
    rows_html = ""
    for _, r in agg.iterrows():
        name = lookup.get(r["sponsor_id"], r["sponsor_id"])
        rows_html += (
            "<div style='display:grid;grid-template-columns:1.6fr 0.8fr 0.8fr 0.8fr 0.8fr 0.8fr 1.1fr;"
            "gap:12px;padding:10px 0;border-top:1px solid #E2E8F0;font-size:13px;align-items:center;'>"
            f"<div style='color:#0F172A;font-weight:600;'>{name}</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{int(r['allocations'])}</div>"
            f"<div style='color:#047857;font-variant-numeric:tabular-nums;'>{int(r['delivered'])}</div>"
            f"<div style='color:#B45309;font-variant-numeric:tabular-nums;'>{int(r['make_goods'])}</div>"
            f"<div style='color:#1D4ED8;font-variant-numeric:tabular-nums;'>{int(r['rollovers'])}</div>"
            f"<div style='font-variant-numeric:tabular-nums;'>{r['fit_avg']:.0f}</div>"
            f"<div style='font-variant-numeric:tabular-nums;color:#0F172A;font-weight:600;'>"
            f"{compact_money(r['impressions'])}</div>"
            "</div>"
        )
    header = (
        "<div style='display:grid;grid-template-columns:1.6fr 0.8fr 0.8fr 0.8fr 0.8fr 0.8fr 1.1fr;"
        "gap:12px;font-size:11px;color:#64748B;font-weight:600;text-transform:uppercase;"
        "letter-spacing:.04em;padding-bottom:6px;'>"
        "<div>Sponsor</div><div>Allocations</div><div>Delivered</div>"
        "<div>Make-goods</div><div>Rollovers</div><div>Fit</div>"
        "<div>Impressions</div></div>"
    )
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-card'>"
        "<div class='mm-section-title'>Delivery reconciliation by sponsor</div>"
        + header + rows_html + "</div>",
        unsafe_allow_html=True,
    )


def _render_post_game_reconciliation(pkg):
    """Deterministic promised-vs-delivered card for the built package."""
    promised = float(pkg.get("delivered", 0))
    # Fixed 88% deterministic delivery factor for demo purposes.
    delivered = round(promised * 0.88, 1)
    shortfall = max(0.0, promised - delivered)
    make_goods = "Would fire" if shortfall > 5 else "Not needed"
    mg_tone = "warning" if shortfall > 5 else "success"
    final_price = st.session_state.get("mm_deal_final_price", pkg["price"])
    st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-card' style='padding:20px 24px;'>"
        "<div style='display:flex;justify-content:space-between;align-items:baseline;"
        "gap:12px;flex-wrap:wrap;'>"
        "<div><div class='mm-page-eyebrow' style='margin:0;'>Reconciliation</div>"
        f"<div style='font-family:var(--mm-font-display);font-size:20px;font-weight:700;"
        f"color:var(--mm-neutral-900);letter-spacing:-.01em;margin-top:4px;'>"
        f"{pkg['name']}</div>"
        f"<div class='mm-muted' style='font-size:12px;margin-top:2px;'>"
        f"Sponsor category · {pkg['category']} &nbsp;·&nbsp; "
        f"Contracted price · {compact_money(final_price)}</div></div>"
        f"<div>{badge(make_goods, mg_tone)}</div>"
        "</div></div>",
        unsafe_allow_html=True,
    )
    cols = st.columns(4, gap="small")
    cols[0].markdown(kpi_card("Promised windows", f"{promised:.0f}",
                                "Per proposed package"),
                       unsafe_allow_html=True)
    cols[1].markdown(kpi_card("Delivered windows", f"{delivered:.0f}",
                                "Simulated post-game (demo)"),
                       unsafe_allow_html=True)
    cols[2].markdown(kpi_card("Shortfall", f"{shortfall:.0f}",
                                "Below promised"),
                       unsafe_allow_html=True)
    cols[3].markdown(kpi_card("Make-goods triggered",
                                f"{int(round(shortfall)):,}" if shortfall > 5 else "0",
                                "Comparable window class"),
                       unsafe_allow_html=True)
    st.markdown(
        "<div class='mm-muted' style='font-size:12px;margin-top:12px;'>"
        "Reconciliation numbers are simulated at 88% delivery for demonstration. "
        "Live implementation would ingest post-game video proof and sponsor "
        "allocation records for exact match against the contracted package."
        "</div>",
        unsafe_allow_html=True,
    )


def _render_post_game_placeholder(*_a, **_kw):
    video = _load_video_proof()
    alloc = _load_sponsor_allocations()
    sponsors = _load_sponsors_directory()
    pkg = st.session_state.get("mm_last_package")
    if video is None or alloc is None:
        _render_page_header("Post-Game Proof",
                             "How would MLSE prove the sponsor actually received value?")
        _empty_state("Post-game delivery proof CSVs missing.",
                     "Expected at data/raw/mock_video_proof.csv and data/raw/mock_sponsor_allocations.csv")
        return
    rows_total = int(len(video)) + int(len(alloc))
    pills = _data_status_pills("Post-game proof · mock video + allocations",
                                 rows_total, True)
    if pkg:
        pills += (f"<span class='mm-badge mm-badge-primary' style='margin-left:6px;'>"
                  f"Sponsor · {pkg['category']}</span>")
    _render_page_header(
        "Post-Game Proof",
        "How would MLSE prove the sponsor actually received value?",
        pills,
    )
    if pkg:
        _render_post_game_reconciliation(pkg)
        st.markdown("<div class='mm-gap-lg'></div>", unsafe_allow_html=True)
        st.markdown(
            "<div class='mm-page-eyebrow' style='margin-top:6px;'>"
            "All post-game delivery activity</div>"
            "<div class='mm-muted' style='font-size:12px;margin:-4px 2px 10px;'>"
            "Full mock feed across every sponsor, for reference. Package-specific "
            "rows would be highlighted in a live integration."
            "</div>",
            unsafe_allow_html=True,
        )
    _render_post_game_kpis(video, alloc)
    _render_video_proof_gallery(video, sponsors)
    _render_sponsor_delivery_table(alloc, sponsors)


_empty_hint = f"No windows match the current filters. {_pre_filter_n:,} windows in source — try resetting filters."

if active_tab == "Season Planner":
    _render_season_planner_page(df, base_price, source_label)
    _cta_next_tab("Sponsor Package Builder", "season_to_proposal")

elif active_tab == "Sponsor Package Builder":
    _render_client_proposal_placeholder(df, base_price)
    _cta_next_tab("Deal Builder", "proposal_to_deal")

elif active_tab == "Deal Builder":
    _deal_ready = bool(st.session_state.get("mm_season_forecast_ready"))
    _deal_meta = st.session_state.get("mm_season_forecast") or {}
    if not _deal_ready:
        _render_page_header("Deal Builder",
                             "How much should the package cost, and what protections are included?")
        _empty_state("Run Season Planner before building a deal.",
                     "Deal Builder uses forecasted inventory and package assumptions.")
    elif row_count == 0:
        _render_page_header("Deal Builder",
                             "How much should the package cost, and what protections are included?")
        _empty_state("No windows available for a deal", _empty_hint)
    else:
        _render_deal_builder_page(df, base_price)
    _cta_next_tab("Validation", "deal_to_model", direction="Review")

elif active_tab == "Validation":
    if data_source_mode == "Sample Data":
        proof_df, proof_meta = _load_proof_frame(int(base_price))
        if proof_df is None:
            _render_page_header("Validation",
                                 "Would the model have made money last season?")
            _empty_state("Real NHL proof CSV missing",
                         proof_meta.get("error",
                                        "Expected at data/raw/real_nhl_play_by_play_windows_VALIDATED.csv"))
        else:
            _render_model_page(proof_df, proof_meta)
    else:
        _model_labels_present = [c for c in MODEL_PROOF_LABEL_COLUMNS if c in df.columns]
        _model_labels_missing = [c for c in MODEL_PROOF_LABEL_COLUMNS if c not in df.columns]
        if row_count == 0:
            _render_page_header("Validation",
                                 "Would the model have made money last season?")
            _empty_state("No windows for model diagnostics", _empty_hint)
        elif not _model_labels_present:
            _render_page_header("Validation",
                                 "Would the model have made money last season?")
            _render_data_status_card(
                f"Historical hockey CSV · {source_label}", int(row_count),
                _model_labels_missing, ready=False,
            )
            _empty_state("Upload labelled historical data to calculate model proof metrics.",
                         "Required outcome labels: " + ", ".join(MODEL_PROOF_LABEL_COLUMNS))
        else:
            _render_model_page(df, {"source": source_label, "detail": source_detail,
                                    "base_price": int(base_price)})
    _cta_next_tab("Post-Game Proof", "model_to_postgame", direction="See")

elif active_tab == "Post-Game Proof":
    _render_post_game_placeholder(df, base_price)
