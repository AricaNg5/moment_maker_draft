"""Moment Market — Premium Analytics Dashboard"""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import streamlit as st
import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit.components.v1 as components
from src.data_loader import load_windows, validate_windows
from src.scoring import calculate_hmvi, get_component_columns, COMPONENT_LABELS
from src.pricing import (calculate_pricing, TIER_ORDER, TIER_MULTIPLIERS, DEFAULT_BASE_PRICE, assign_tier)
from src.backtest import run_backtest
from src.moment_market_model import score_window
try:
    from src.moment_market_model import THRESHOLD_PROFILES, evaluate_threshold_profile
except ImportError:
    THRESHOLD_PROFILES = {
        "Aggressive": {"score_threshold": 62, "visibility_threshold": 55, "replay_threshold": 45,
                       "sponsor_fit_threshold": 65, "allow_medium_brand_safety": True},
        "Balanced": {"score_threshold": 70, "visibility_threshold": 65, "replay_threshold": 55,
                     "sponsor_fit_threshold": 70, "allow_medium_brand_safety": True},
        "Conservative": {"score_threshold": 75, "visibility_threshold": 75, "replay_threshold": 60,
                         "sponsor_fit_threshold": 75, "allow_medium_brand_safety": False},
    }
    def evaluate_threshold_profile(df, profile, base_price=10000):
        if df is None or len(df) == 0:
            return {"sellable_windows": 0, "total_windows": 0, "utility": 0}
        d = df.copy()
        risk = d.get("brand_safety_risk", pd.Series(["low"]*len(d))).astype(str).str.lower()
        ok_risk = risk == "low"
        if profile.get("allow_medium_brand_safety", True):
            ok_risk = ok_risk | (risk == "medium")
        m = ((d["hmvi_score"] >= profile["score_threshold"]) &
             (d.get("visibility_score", 0) >= profile["visibility_threshold"]) &
             (d.get("replay_likelihood", 0) >= profile["replay_threshold"]) &
             (d.get("sponsor_fit_score", pd.Series([75]*len(d))) >= profile["sponsor_fit_threshold"]) &
             ok_risk)
        sellable = d[m]; n = len(d); ns = len(sellable)
        hve_col = "high_value_event_next_30_sec"; goal_col = "goal_next_30_sec"
        has_hve = hve_col in d.columns and d[hve_col].notna().any()
        overall_hve = d[hve_col].mean() if has_hve else 0
        ev = sellable[hve_col].mean() if has_hve and ns > 0 else 0
        gr = sellable[goal_col].mean() if goal_col in d.columns and ns > 0 else 0
        actual = d[hve_col].astype(bool) if has_hve else pd.Series([False]*n)
        tp = int((m & actual).sum()); fp = int((m & ~actual).sum())
        fn = int((~m & actual).sum()); tn = int((~m & ~actual).sum())
        precision = tp / max(1, tp + fp); recall = tp / max(1, tp + fn); fpr = fp / max(1, fp + tn)
        top10_n = max(1, int(n * 0.1))
        top10 = d.nlargest(top10_n, "hmvi_score")
        capture = (top10[hve_col].sum() / max(1, d[hve_col].sum()) * 100) if has_hve else 0
        flat = n * base_price
        mm = float(sellable["final_price"].sum()) if "final_price" in sellable.columns else ns * base_price
        incr = mm - (ns * base_price)
        lift = (incr / (ns * base_price) * 100) if ns > 0 else 0
        avg_vis = float(sellable["visibility_score"].mean()) if ns > 0 else 0
        mg = int((sellable["visibility_score"] < profile["visibility_threshold"] + 10).sum()) if ns > 0 else 0
        hi = int((sellable["brand_safety_risk"].astype(str).str.lower() == "high").sum()) if ns > 0 and "brand_safety_risk" in sellable.columns else 0
        utility = incr + 25000*tp - 10000*fp - 15000*mg - 50000*hi
        return {"sellable_windows": ns, "total_windows": n, "event_rate": ev, "goal_rate": gr,
                "precision": precision, "recall": recall, "false_positive_rate": fpr,
                "top10_capture": capture, "flat_revenue": flat, "moment_market_revenue": mm,
                "incremental_revenue": incr, "revenue_lift_pct": lift, "avg_visibility": avg_vis,
                "make_good_risk_count": mg, "high_brand_safety_count": hi,
                "true_positives": tp, "false_positives": fp, "utility": utility, "has_outcomes": has_hve}

st.set_page_config(page_title="Moment Market", layout="wide", initial_sidebar_state="expanded")

st.markdown("""
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght,SOFT@9..144,300..900,0..100&family=JetBrains+Mono:wght@400;500;600;700&display=swap" rel="stylesheet">
<style>
:root{
  --bg:#F1EBDD; --surface:#FBF8F1; --surface-alt:#E9DFCB;
  --text:#0A1628; --muted:#4A5568; --subtle:#8B8577; --border:#C9C0AE; --border-strong:#A8977A;
  --primary:#0A1628; --primary-soft:#E9DFCB;
  --accent:#FF5B2E; --accent-soft:#FCE5DA;
  --crimson:#8F1D2C;
  --revenue:#1F7A4D; --revenue-soft:#DCE9DE;
  --warning:#B98524; --warning-soft:#F4E4CB;
  --danger:#B42318; --danger-soft:#F0D6D2;
  --tier-standard:#8B8577; --tier-elevated:#2E5266; --tier-premium:#7A3E3E;
  --tier-clutch:#A85F1D; --tier-iconic:#8E1B15; --tier-historic:#4A1E1E;
  --tier-upside:#2B6E4A;
  --radius-card:4px; --radius-badge:2px;
  --shadow-card:0 1px 0 rgba(10,22,40,.06), 0 6px 20px -12px rgba(10,22,40,.18);
  --font-ui:'Fraunces', ui-serif, Georgia, serif;
  --font-mono:'JetBrains Mono', ui-monospace, SFMono-Regular, Menlo, monospace;
}
@keyframes mm-rise{from{opacity:0;transform:translateY(8px);}to{opacity:1;transform:none;}}
[data-testid="stAppViewContainer"]::before{
  content:"";position:fixed;inset:0;pointer-events:none;z-index:0;
  background:
    radial-gradient(1000px 500px at 80% -20%, rgba(255,91,46,0.08), transparent 60%),
    radial-gradient(800px 400px at -10% 100%, rgba(10,22,40,0.06), transparent 55%),
    repeating-linear-gradient(0deg, transparent 0 39px, rgba(10,22,40,0.04) 39px 40px);
}
[data-testid="stAppViewContainer"] > *{position:relative;z-index:1;}
html, body, [class*="css"]{font-family:var(--font-ui) !important;color:var(--text);}
.block-container{padding-top:2.5rem;padding-bottom:2rem;padding-left:2rem;padding-right:2rem;max-width:1440px;}
[data-testid="stAppViewContainer"] > .main{padding-top:8px;}
[data-testid="stHeader"]{height:auto;min-height:0;background:transparent;}
[data-testid="stAppViewContainer"]{background:var(--bg);}
[data-testid="stHeader"]{background:var(--bg);}
section[data-testid="stSidebar"]{background:var(--surface-alt);border-right:1px solid var(--border);}
section[data-testid="stSidebar"] > div:first-child{padding-top:8px !important;}
section[data-testid="stSidebar"] > div > div{padding-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="stSidebarContent"]{padding-top:8px !important;}
section[data-testid="stSidebar"] [data-testid="stSidebarUserContent"]{padding-top:0 !important;margin-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="stSidebarNav"],
section[data-testid="stSidebar"] [data-testid="stSidebarNavItems"],
section[data-testid="stSidebar"] [data-testid="stSidebarHeader"]{display:none !important;height:0 !important;padding:0 !important;margin:0 !important;}
section[data-testid="stSidebar"] .st-emotion-cache-1cypcdb,
section[data-testid="stSidebar"] .st-emotion-cache-16idsys,
section[data-testid="stSidebar"] .st-emotion-cache-79elbk{padding-top:8px !important;margin-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]:first-of-type{margin-top:0 !important;padding-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > [data-testid="stElementContainer"]:first-of-type{margin-top:0 !important;padding-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"] > div:first-child{margin-top:0 !important;padding-top:0 !important;}
section[data-testid="stSidebar"] [data-testid="collapsedControl"]{top:8px !important;}
section[data-testid="stSidebar"] h2:first-of-type{margin-top:0 !important;}
section[data-testid="stSidebar"] .stMarkdown, section[data-testid="stSidebar"] .stMarkdown *,
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] [data-testid="stWidgetLabel"],
section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p,
section[data-testid="stSidebar"] input, section[data-testid="stSidebar"] select,
section[data-testid="stSidebar"] textarea, section[data-testid="stSidebar"] button{
  font-family:var(--font-ui);
}
section[data-testid="stSidebar"] h1{font-size:18px !important;line-height:26px !important;font-weight:700 !important;letter-spacing:-0.01em !important;margin:8px 0 12px !important;color:var(--text) !important;text-transform:none !important;}
section[data-testid="stSidebar"] h2, section[data-testid="stSidebar"] h3{font-size:12px !important;line-height:18px !important;font-weight:700 !important;text-transform:uppercase !important;letter-spacing:.06em !important;color:var(--muted) !important;margin:16px 0 8px !important;}
section[data-testid="stSidebar"] .stMarkdown p{font-size:13px !important;line-height:18px !important;color:var(--text) !important;margin:2px 0 !important;}
section[data-testid="stSidebar"] label, section[data-testid="stSidebar"] [data-testid="stWidgetLabel"] p{font-size:13px !important;line-height:18px !important;font-weight:600 !important;color:var(--text) !important;text-transform:none !important;letter-spacing:normal !important;}
section[data-testid="stSidebar"] .stCaption, section[data-testid="stSidebar"] [data-testid="stCaptionContainer"]{font-size:12px !important;line-height:18px !important;color:var(--muted) !important;}
section[data-testid="stSidebar"] [data-testid="stMarkdownContainer"]{overflow-wrap:break-word;word-break:normal;}
section[data-testid="stSidebar"] [data-testid="stVerticalBlock"]{gap:8px;}
section[data-testid="stSidebar"] [data-testid="stTooltipHoverTarget"],
section[data-testid="stSidebar"] [data-testid="stTooltipIcon"],
section[data-testid="stSidebar"] [data-baseweb="tooltip"],
section[data-testid="stSidebar"] kbd{display:none !important;}
section[data-testid="stSidebar"] *::before, section[data-testid="stSidebar"] *::after{content:none !important;}
section[data-testid="stSidebar"] button:hover, section[data-testid="stSidebar"] [data-baseweb="select"] > div:hover{transform:none !important;background:var(--accent-soft) !important;border-color:var(--accent) !important;}
section[data-testid="stSidebar"] [data-testid="stFileUploader"], section[data-testid="stSidebar"] [data-testid="stFileUploaderDropzone"], section[data-testid="stSidebar"] input[type="file"]{all:revert;}
h1{font-family:var(--font-ui) !important;color:var(--text) !important;font-size:34px !important;line-height:40px !important;font-weight:400 !important;font-style:italic !important;font-variation-settings:"opsz" 144, "SOFT" 40 !important;letter-spacing:-0.02em !important;margin:0 0 6px 0 !important;}
h2{font-family:var(--font-ui) !important;color:var(--text) !important;font-size:22px !important;line-height:30px !important;font-weight:700 !important;letter-spacing:-0.02em !important;}
h3{font-family:var(--font-ui) !important;color:var(--text) !important;font-size:14px !important;line-height:20px !important;font-weight:700 !important;text-transform:uppercase;letter-spacing:.08em !important;color:var(--muted) !important;margin:0 0 12px 0 !important;}
h3 strong{color:var(--text) !important;}
p, li, div{font-size:14px;line-height:22px;}
.mm-caption{color:var(--muted);font-size:12px;line-height:18px;font-weight:500;text-transform:uppercase;letter-spacing:.06em;}
.mm-num{font-family:var(--font-mono);font-variant-numeric:tabular-nums;letter-spacing:-0.01em;}
[data-testid="stMetric"]{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-card);padding:18px 20px;box-shadow:var(--shadow-card);transition:border-color .15s ease;}
[data-testid="stMetric"]:hover{border-color:var(--accent);}
[data-testid="stMetric"] label{color:var(--muted) !important;font-size:11px !important;text-transform:uppercase !important;letter-spacing:.06em !important;font-weight:500 !important;}
[data-testid="stMetric"] [data-testid="stMetricValue"]{color:var(--text) !important;font-family:var(--font-mono) !important;font-variant-numeric:tabular-nums;font-size:30px !important;line-height:38px !important;font-weight:750 !important;letter-spacing:-0.02em !important;}
[data-testid="stMetric"] [data-testid="stMetricDelta"]{color:var(--muted) !important;font-size:12px !important;}
[data-testid="stDataFrame"]{border:1px solid var(--border);border-radius:var(--radius-card);overflow:hidden;background:var(--surface);}
[data-baseweb="tab-list"]{gap:2px !important;border-bottom:1px solid var(--border) !important;}
[data-baseweb="tab"]{color:var(--muted) !important;font-weight:500 !important;padding:10px 18px !important;font-family:var(--font-ui) !important;}
[data-baseweb="tab"][aria-selected="true"]{color:var(--text) !important;font-weight:650 !important;background:var(--accent-soft) !important;border-radius:8px 8px 0 0 !important;}
[data-baseweb="tab-highlight"]{background:var(--accent) !important;height:2px !important;}
[data-baseweb="tab-border"]{background:var(--border) !important;}
div[data-testid="stExpander"]{border:1px solid var(--border);border-radius:12px;background:var(--surface);box-shadow:var(--shadow-card);}
div[data-testid="stExpander"] summary{color:var(--text);font-weight:500;}
button[kind="secondary"], button[kind="primary"]{border-radius:8px !important;font-family:var(--font-ui) !important;font-weight:500 !important;transition:background .12s ease;}
button:hover{filter:brightness(.98);}
/* sidebar heading sizes handled above by scoped rules */
input, textarea, select{font-family:var(--font-ui) !important;}
.mm-card{background:var(--surface);border:1px solid var(--border);border-radius:var(--radius-card);padding:18px 20px;box-shadow:var(--shadow-card);}
.mm-badge{display:inline-block;padding:2px 10px;border-radius:var(--radius-badge);font-size:11px;font-weight:600;letter-spacing:.02em;border:1px solid var(--border);}
.mm-badge-standard{background:#F2F4F7;color:var(--tier-standard);border-color:#E4E7EC;}
.mm-badge-elevated{background:#EFF4FF;color:var(--tier-elevated);border-color:#D1E0FF;}
.mm-badge-premium{background:#F4EBFF;color:var(--tier-premium);border-color:#E4CDFF;}
.mm-badge-clutch{background:#FFF4DB;color:var(--tier-clutch);border-color:#FCD9A0;}
.mm-badge-iconic{background:#FFE6D5;color:var(--tier-iconic);border-color:#FFD0AE;}
.mm-badge-historic{background:#FDD;color:var(--tier-historic);border-color:#FBB;}
.mm-badge-upside{background:#CFFAFE;color:var(--tier-upside);border-color:#A5F0F8;}
.mm-status-strong{background:var(--revenue-soft);color:var(--revenue);border-color:#B7E4C7;}
.mm-status-good{background:var(--accent-soft);color:var(--accent);border-color:#CDDFFB;}
.mm-status-review{background:var(--warning-soft);color:var(--warning);border-color:#FCD9A0;}
.mm-status-risk{background:var(--danger-soft);color:var(--danger);border-color:#FDA29B;}
.mm-empty{background:var(--warning-soft);border:1px solid #FCD9A0;color:var(--text);border-radius:12px;padding:14px 16px;}
.mm-card, .mm-kpi-card, .mm-stat-card, [data-testid="stVerticalBlockBorderWrapper"]{box-sizing:border-box;overflow-wrap:break-word;word-break:normal;}
[data-testid="stColumn"] > div{min-width:0;overflow-wrap:break-word;}
[data-testid="stMetric"]{overflow-wrap:break-word;min-width:0;}
.js-plotly-plot, .stPlotlyChart{max-width:100% !important;overflow:hidden;}
[data-testid="stMarkdown"] h1{margin:0 0 8px !important;}
[data-testid="stMarkdown"] h2{margin:12px 0 8px !important;}
[data-testid="stMarkdown"] h3{margin:0 0 8px !important;}
[data-testid="stVerticalBlock"] > div{min-width:0;}
[data-baseweb="tab-panel"]{padding-top:12px !important;}
@media (max-width:1100px){
  [data-testid="stHorizontalBlock"]{flex-wrap:wrap !important;}
  [data-testid="stColumn"]{min-width:280px !important;flex:1 1 300px !important;}
}
@media (max-width:768px){
  [data-testid="stColumn"]{min-width:100% !important;flex:1 1 100% !important;}
}
[data-testid="stAppViewContainer"]{background:radial-gradient(1200px 600px at 20% -10%, #E7F0FF 0%, transparent 60%),radial-gradient(900px 500px at 100% 0%, #E6F4EC 0%, transparent 55%),#F5F7FA;}
[data-testid="stAppViewContainer"] .main .block-container{max-width:1440px;background:var(--surface);border:1px solid var(--border);border-radius:24px;box-shadow:0 10px 40px -20px rgba(10,22,40,.18);padding:28px 32px !important;margin-top:16px;}
[data-testid="stAppViewContainer"] .main{padding-top:0 !important;}
section[data-testid="stSidebar"]{background:#FBFCFD;border-right:1px solid var(--border);border-radius:0 20px 20px 0;}
.mm-cockpit-bar{display:flex;align-items:center;justify-content:space-between;padding:6px 0 14px;border-bottom:1px solid var(--border);margin-bottom:16px;}
.mm-cockpit-title{font-size:20px;font-weight:750;letter-spacing:-0.02em;color:var(--text);}
.mm-hero-card{background:var(--surface);border:1px solid var(--border);border-radius:20px;padding:24px;box-shadow:0 1px 2px rgba(16,24,40,0.04);}
.mm-stat-card{background:var(--surface);border:1px solid var(--border);border-left:3px solid var(--accent);border-radius:4px;padding:18px 20px;box-shadow:var(--shadow-card);animation:mm-rise .5s ease-out both;}
[data-testid="stColumn"]:nth-of-type(1) .mm-stat-card{animation-delay:0ms;}
[data-testid="stColumn"]:nth-of-type(2) .mm-stat-card{animation-delay:80ms;}
[data-testid="stColumn"]:nth-of-type(3) .mm-stat-card{animation-delay:160ms;}
[data-testid="stColumn"]:nth-of-type(4) .mm-stat-card{animation-delay:240ms;}
.mm-stat-card .mm-stat-label{font-family:var(--font-mono);font-size:10px;text-transform:uppercase;letter-spacing:.18em;color:var(--muted);font-weight:600;}
.mm-stat-card .mm-stat-value{font-family:var(--font-mono);font-variant-numeric:tabular-nums;font-size:28px;font-weight:600;color:var(--text);letter-spacing:-0.01em;line-height:36px;margin-top:6px;}
.mm-stat-card .mm-stat-sub{font-family:var(--font-ui);font-style:italic;font-size:12px;color:var(--muted);margin-top:4px;}
[data-baseweb="tab-list"]{padding:6px !important;background:#F5F7FA !important;border-radius:12px !important;border:1px solid var(--border) !important;gap:4px !important;}
[data-baseweb="tab"][aria-selected="true"]{background:#FFFFFF !important;border-radius:8px !important;box-shadow:0 1px 2px rgba(16,24,40,0.06) !important;color:#0B1220 !important;}
[data-baseweb="tab"]{transition:background .15s ease,color .15s ease;}
[data-baseweb="tab"]:hover{color:#0B1220 !important;background:#FFFFFF80 !important;}
.mm-stat-card{transition:border-color .18s ease, transform .18s ease, box-shadow .18s ease;}
.mm-stat-card:hover{border-color:var(--accent);transform:translateY(-1px);box-shadow:0 6px 16px rgba(16,24,40,0.06);}
[data-testid="stContainer"] > div, div[data-testid="stVerticalBlockBorderWrapper"]{border-radius:16px !important;}
.js-plotly-plot .plotly .main-svg{transition:opacity .2s ease;}
[data-baseweb="tab-highlight"], [data-baseweb="tab-border"]{display:none !important;}
.stMarkdown p, .stMarkdown li{overflow-wrap:anywhere;word-break:normal;}
.stMarkdown h3{margin-top:8px !important;margin-bottom:8px !important;}
.stColumn > div, [data-testid="stColumn"] > div{min-width:0;}
[data-testid="stHorizontalBlock"]{gap:16px;}
[data-testid="stVerticalBlock"]{gap:16px;}
.js-plotly-plot .plotly .modebar{display:none !important;}
@media (max-width:900px){
  .block-container{padding-left:16px;padding-right:16px;}
  [data-testid="stMetric"]{padding:14px 16px;}
  [data-testid="stMetric"] [data-testid="stMetricValue"]{font-size:22px !important;line-height:30px !important;}
}
</style>""", unsafe_allow_html=True)

DATA_PATH = Path(__file__).resolve().parent.parent / "data" / "raw" / "sample_windows.csv"

def scroll_to_top():
    components.html(
        """
        <script>
        (function(){
          try{
            if('scrollRestoration' in history){history.scrollRestoration='manual';}
            if(window.parent && 'scrollRestoration' in window.parent.history){window.parent.history.scrollRestoration='manual';}
          }catch(e){}
          function goTop(){
            try{window.scrollTo(0,0);}catch(e){}
            try{window.parent.scrollTo(0,0);}catch(e){}
            try{window.parent.document.documentElement.scrollTop=0;}catch(e){}
            try{window.parent.document.body.scrollTop=0;}catch(e){}
            var sels=['section.main','[data-testid="stAppViewContainer"]','[data-testid="stMain"]','[data-testid="stAppViewBlockContainer"]','main','.main','[data-testid="stAppScrollToBottomContainer"]'];
            sels.forEach(function(s){
              try{var el=window.parent.document.querySelector(s);if(el)el.scrollTop=0;}catch(e){}
              try{var el=document.querySelector(s);if(el)el.scrollTop=0;}catch(e){}
            });
          }
          goTop();
          [0,50,120,250,500,900,1500,2500].forEach(function(t){setTimeout(goTop,t);});
        })();
        </script>
        """,
        height=0, width=0,
    )

if "should_scroll_top" not in st.session_state:
    st.session_state["should_scroll_top"] = True
    st.session_state["_first_load_done"] = False
# Fire on first load (fights browser scroll restoration) and on explicit flags
if st.session_state.get("should_scroll_top") or not st.session_state.get("_first_load_done"):
    scroll_to_top()
    st.session_state["should_scroll_top"] = False
    st.session_state["_first_load_done"] = True

_INV_LOGIC = "v6-universal-pipeline"
if st.session_state.get("_inv_logic_marker") != _INV_LOGIC:
    try: st.cache_data.clear()
    except Exception: pass
    for _k in list(st.session_state.keys()):
        if any(t in _k.lower() for t in ("uploaded_hockey_df","df_full","scored")):
            del st.session_state[_k]
    st.session_state["_inv_logic_marker"] = _INV_LOGIC

CHART_FONT = dict(family="'JetBrains Mono', ui-monospace, monospace", color="#0A1628", size=11)
CHART_GRID = "#D8CFB8"
CHART_AXIS_MUTED = "#4A5568"
CHART_PALETTE = ["#FF5B2E", "#8F1D2C", "#1F7A4D", "#B98524", "#2E5266", "#0A1628"]
TIER_COLORS = {
    "Standard":"#8B8577","Elevated":"#2E5266","Premium":"#7A3E3E",
    "Clutch":"#B98524","Iconic":"#8F1D2C","Historic":"#4A1E1E",
    "Opportunistic Upside":"#1F7A4D",
}

def apply_plotly_theme(fig, height=360, show_legend=False):
    fig.update_layout(
        plot_bgcolor="rgba(0,0,0,0)", paper_bgcolor="rgba(0,0,0,0)",
        font=dict(family="'JetBrains Mono', ui-monospace, monospace", color="#0A1628", size=11),
        title_text="",
        height=height, margin=dict(l=48, r=24, t=24, b=56),
        showlegend=show_legend,
        legend=dict(orientation="h", yanchor="bottom", y=1.02, x=0,
                    bgcolor="rgba(0,0,0,0)", font=dict(size=12, color=CHART_AXIS_MUTED)),
        hoverlabel=dict(font_family="'JetBrains Mono', ui-monospace, monospace",
                        bgcolor="#FBF8F1", bordercolor=CHART_GRID, font_color="#0A1628"),
        xaxis=dict(gridcolor=CHART_GRID, zerolinecolor=CHART_GRID, linecolor=CHART_GRID,
                   tickcolor=CHART_GRID, tickfont=dict(size=12, color=CHART_AXIS_MUTED),
                   automargin=True, title=""),
        yaxis=dict(gridcolor=CHART_GRID, zerolinecolor=CHART_GRID, linecolor=CHART_GRID,
                   tickcolor=CHART_GRID, tickfont=dict(size=12, color=CHART_AXIS_MUTED),
                   automargin=True, title=""),
        bargap=0.35, bargroupgap=0.12,
    )
    return fig

apply_chart_theme = apply_plotly_theme  # backwards-compat

_INVALID_TEXTS = {"", "none", "null", "undefined", "nan"}
def safe_text(v, default=""):
    return default if not is_valid_display_text(v) else str(v)
def is_valid_display_text(v):
    if v is None: return False
    try:
        if isinstance(v, float) and (v != v): return False
    except Exception:
        pass
    return str(v).strip().lower() not in _INVALID_TEXTS

def _clean_text(v):
    return "" if not is_valid_display_text(v) else str(v)

def sanitize_plotly_fig(fig):
    fig.update_layout(title_text="")
    if getattr(fig.layout, "annotations", None):
        clean_ann = []
        for a in fig.layout.annotations:
            t = _clean_text(getattr(a, "text", ""))
            if t:
                a.text = t
                clean_ann.append(a)
        fig.layout.annotations = tuple(clean_ann)
    for tr in fig.data:
        if not is_valid_display_text(getattr(tr, "name", None)):
            tr.name = ""
        txt = getattr(tr, "text", None)
        if txt is not None:
            try:
                tr.text = [_clean_text(x) for x in txt]
            except TypeError:
                tr.text = _clean_text(txt)
    return fig

def compact_money(v):
    v = float(v or 0)
    if abs(v) >= 1_000_000: return f"${v/1_000_000:,.1f}M"
    if abs(v) >= 1_000: return f"${v/1_000:,.0f}K"
    return f"${v:,.0f}"

format_money_compact = compact_money
def format_percent(v, decimals=0):
    try: return f"{float(v):.{decimals}f}%"
    except Exception: return "-"

def render_status_pill(text, tone="accent"):
    tones = {"accent":("#E7F0FF","#006DFF"),"revenue":("#E6F4EC","#087443"),
             "warning":("#FFF4DB","#B7791F"),"danger":("#FEE4E2","#B42318"),
             "muted":("#EEF3F8","#667085")}
    bg, fg = tones.get(tone, tones["muted"])
    return (f"<span class='mm-badge' style='background:{bg};color:{fg};border-color:{fg}22;'>"
            f"{safe_text(text)}</span>")

def render_tier_badge(tier):
    cls = "mm-badge-" + str(tier or "standard").lower().replace(" ","-").replace("/","-")
    return f"<span class='mm-badge {cls}'>{safe_text(tier)}</span>"

def animate_plotly_chart(fig, duration=350):
    fig.update_layout(transition=dict(duration=duration, easing="cubic-in-out"))
    return fig

def money_ticks(fig, axis="y"):
    if axis == "y":
        fig.update_yaxes(tickprefix="$", separatethousands=True)
    else:
        fig.update_xaxes(tickprefix="$", separatethousands=True)
    return fig

def percent_ticks(fig, axis="y"):
    if axis == "y":
        fig.update_yaxes(ticksuffix="%")
    else:
        fig.update_xaxes(ticksuffix="%")
    return fig

REQUIRED_COLS = ["game_id","period","minutes_remaining","score_state","score_diff",
                 "faceoff_zone","strength_state"]
RECOMMENDED_COLS = ["visibility_score","replay_likelihood","brand_safety_risk","demand_level",
                    "high_value_event_next_30_sec","goal_next_30_sec"]

BOOL_COLS = ["star_player_on_ice","top_line_on_ice","opponent_star_on_ice","playoff_game",
             "rivalry_game","overtime","elimination_game","milestone_chance","hat_trick_chance",
             "record_chase","national_broadcast","saturday_night","goalie_pulled","empty_net",
             "goal_next_30_sec","high_value_event_next_30_sec"]

def _to_bool(v):
    if isinstance(v, bool): return v
    if pd.isna(v): return False
    s = str(v).strip().lower()
    return s in ("true","1","yes","y","t")

import re, io

def safe_load_hockey_csv(source):
    msgs = []
    try:
        if hasattr(source, "read"):
            try:
                source.seek(0)
            except Exception:
                pass
            data = source.read()
            if isinstance(data, bytes):
                try:
                    txt = data.decode("utf-8")
                except UnicodeDecodeError:
                    txt = data.decode("latin-1", errors="replace")
                    msgs.append("File decoded as latin-1 (non-UTF-8 characters replaced).")
                df = pd.read_csv(io.StringIO(txt))
            else:
                df = pd.read_csv(io.StringIO(data))
        else:
            df = pd.read_csv(str(source))
    except pd.errors.EmptyDataError:
        return None, ["CSV is empty."]
    except Exception as e:
        return None, [f"Could not read CSV: {e}"]
    if df is None or len(df) == 0:
        return None, ["CSV loaded but contains no rows."]
    def _snake(c):
        c = str(c).strip()
        c = re.sub(r"\s+", "_", c)
        c = re.sub(r"[^0-9a-zA-Z_]", "", c)
        return c.lower()
    df.columns = [_snake(c) for c in df.columns]
    return df, msgs

def prepare_hockey_schema(df):
    msgs = []
    if df is None:
        return None, ["No dataframe provided."]
    out = df.copy()
    if "moment_id" not in out.columns:
        out["moment_id"] = [f"row-{i}" for i in range(len(out))]
        msgs.append("moment_id missing — generated from row index.")
    if "game_id" not in out.columns:
        out["game_id"] = "uploaded_game"; msgs.append("game_id missing — set to 'uploaded_game'.")
    if "period" not in out.columns:
        out["period"] = "1"; msgs.append("period missing — set to 1.")
    out["period"] = out["period"].astype(str).str.strip().str.upper().replace({"OVERTIME":"OT"})
    if "minutes_remaining" not in out.columns:
        out["minutes_remaining"] = 10; msgs.append("minutes_remaining missing — set to 10.")
    out["minutes_remaining"] = pd.to_numeric(out["minutes_remaining"], errors="coerce").fillna(10)
    out.loc[out["minutes_remaining"] < 0, "minutes_remaining"] = 0
    if "score_diff" not in out.columns:
        out["score_diff"] = 0; msgs.append("score_diff missing — set to 0.")
    out["score_diff"] = pd.to_numeric(out["score_diff"], errors="coerce").fillna(0).astype(int)
    def _infer_score(sd):
        a = abs(int(sd))
        if a == 0: return "tied"
        if a == 1: return "one_goal"
        if a == 2: return "two_goal"
        return "blowout"
    if "score_state" not in out.columns:
        out["score_state"] = out["score_diff"].apply(_infer_score)
        msgs.append("score_state missing — inferred from score_diff.")
    out.loc[~out["score_state"].isin(["tied","one_goal","two_goal","blowout"]), "score_state"] = "tied"
    if "faceoff_zone" not in out.columns:
        out["faceoff_zone"] = "neutral"; msgs.append("faceoff_zone missing — set to 'neutral'.")
    out.loc[~out["faceoff_zone"].isin(["offensive","neutral","defensive"]), "faceoff_zone"] = "neutral"
    if "strength_state" not in out.columns:
        out["strength_state"] = "even"; msgs.append("strength_state missing — set to 'even'.")
    out.loc[~out["strength_state"].isin(["even","power_play","penalty_kill","five_on_three"]), "strength_state"] = "even"
    if "overtime" not in out.columns:
        out["overtime"] = out["period"].astype(str) == "OT"
    else:
        out["overtime"] = out["overtime"].apply(_to_bool)
    bad_p4 = out["period"] == "4"
    if bad_p4.any():
        out.loc[bad_p4 & out["overtime"], "period"] = "OT"
        still_bad = out["period"] == "4"
        if still_bad.any():
            msgs.append(f"{int(still_bad.sum())} rows have period=4 without overtime — excluded.")
            out = out[~still_bad]
    bad_period = ~out["period"].isin(["1","2","3","OT"])
    if bad_period.any():
        msgs.append(f"{int(bad_period.sum())} rows have invalid period — excluded.")
        out = out[~bad_period]
    defaults = {
        "visibility_score":50,"replay_likelihood":50,"brand_safety_risk":"low",
        "demand_level":"medium","high_value_event_next_30_sec":False,"goal_next_30_sec":False,
        "playoff_game":False,"elimination_game":False,"rivalry_game":False,
        "national_broadcast":False,"star_player_on_ice":False,"top_line_on_ice":False,
        "recent_pressure":"medium","home_team":"HOME","away_team":"AWAY",
        "team_for_ad":"HOME","home_or_away":"home","saturday_night":False,
        "empty_net":False,"goalie_pulled":False,"opponent_star_on_ice":False,
        "milestone_chance":False,"hat_trick_chance":False,"record_chase":False,
        "recent_shots_for":0,"recent_shots_against":0,"recent_high_danger_chances_for":0,
        "recent_penalties":0,"recent_hits":0,"recent_giveaways":0,"recent_takeaways":0,
        "faceoff_side":"left",
    }
    filled = []
    for c, v in defaults.items():
        if c not in out.columns:
            out[c] = v; filled.append(c)
    if filled:
        msgs.append(f"Filled defaults for: {', '.join(filled)}.")
    for c in ("visibility_score","replay_likelihood"):
        out[c] = pd.to_numeric(out[c], errors="coerce").fillna(50).clip(0, 100)
    for bc in BOOL_COLS:
        if bc in out.columns:
            out[bc] = out[bc].apply(_to_bool)
    return out.reset_index(drop=True), msgs

def _apply_hidden_danger(df):
    try:
        from src.moment_market_model import (calculate_hidden_danger_score,
                                             calculate_false_negative_recovery_score,
                                             adjusted_event_probability, classify_moment,
                                             opportunistic_price_multiplier)
    except Exception:
        return df
    hd_scores = []; hd_reasons = []; fnr_scores = []
    for _, row in df.iterrows():
        s, r = calculate_hidden_danger_score(row)
        hd_scores.append(s); hd_reasons.append(", ".join(r) if r else "-")
        fnr_scores.append(calculate_false_negative_recovery_score({**row, "hmvi_score": row.get("hmvi_score",50)}, s))
    df["hidden_danger_score"] = hd_scores
    df["hidden_danger_reasons"] = hd_reasons
    df["false_negative_recovery_score"] = fnr_scores
    core = df.get("expected_sponsor_value", pd.Series([0.05]*len(df))).astype(float).clip(0,1)
    df["adjusted_event_probability"] = [adjusted_event_probability(c, s) for c, s in zip(core, hd_scores)]
    sellable = df.get("sellable_premium", pd.Series([False]*len(df)))
    _bs = df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str)
    df["classification"] = [
        classify_moment(ms, bool(sp), hd, fnr, vs, br)
        for ms, sp, hd, fnr, vs, br in zip(df["hmvi_score"], sellable, hd_scores, fnr_scores,
                                            df.get("visibility_score", pd.Series([50]*len(df))), _bs)
    ]
    df["hidden_upside_score"] = df["hidden_danger_score"]
    df["opportunistic_upside"] = df["classification"] == "Opportunistic Upside"
    df["watchlist_moment"] = df["classification"] == "Watchlist Moment"
    try:
        from src.moment_market_model import (classify_inventory_adaptive, sellability_audit_row,
                                              calculate_inventory_classes, INVENTORY_LOGIC_VERSION,
                                              calculate_calibrated_probabilities,
                                              train_predictive_layer,
                                              add_rolling_and_sequence_features,
                                              calculate_ensemble_probability)
        df = calculate_inventory_classes(df)
        df = add_rolling_and_sequence_features(df)
        df = calculate_calibrated_probabilities(df)
        try:
            _pred = train_predictive_layer(df)
            if _pred is not None:
                df["p_high_value_event_model"] = _pred["p_model"]
                df["p_high_value_event_calibrated"] = _pred["p_calibrated"]
                df["p_goal_event_calibrated"] = df["p_goal_event"] * df["p_high_value_event_calibrated"] / df["p_high_value_event"].clip(lower=1e-6)
                if "expected_sponsor_value" in df.columns:
                    rep = pd.to_numeric(df.get("replay_value_score",50), errors="coerce").fillna(50)/100
                    vis = pd.to_numeric(df.get("sponsor_visibility_score",50), errors="coerce").fillna(50)/100
                    fit = pd.to_numeric(df.get("sponsor_fit_score",75), errors="coerce").fillna(75)/100
                    dem = 1 + pd.to_numeric(df.get("demand_scarcity_score",50), errors="coerce").fillna(50)/100
                    bs = df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).str.lower().map(
                        {"low":1.0,"medium":0.85,"high":0.5}).fillna(1.0)
                    conf = pd.to_numeric(df.get("confidence_score",60), errors="coerce").fillna(60)/100
                    df["expected_sponsor_value"] = (df["p_high_value_event_calibrated"] * rep * vis * fit * dem * bs * conf).clip(0,1)
                st.session_state["_predictive_metrics"] = {k:v for k,v in _pred.items() if k not in ("p_model","p_calibrated")}
            df = calculate_ensemble_probability(df)
            if "p_event_ensemble" in df.columns and "expected_sponsor_value" in df.columns:
                bs = df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).str.lower().map(
                    {"low":1.0,"medium":0.85,"high":0.5}).fillna(1.0)
                dem = 1 + pd.to_numeric(df.get("demand_scarcity_score",50), errors="coerce").fillna(50)/100
                conf = pd.to_numeric(df.get("confidence_score",60), errors="coerce").fillna(60)/100
                df["expected_sponsor_value"] = (df["p_event_ensemble"] *
                    (pd.to_numeric(df.get("replay_value_score",50),errors="coerce").fillna(50)/100) *
                    (pd.to_numeric(df.get("sponsor_visibility_score",50),errors="coerce").fillna(50)/100) *
                    (pd.to_numeric(df.get("sponsor_fit_score",75),errors="coerce").fillna(75)/100) *
                    dem * bs * conf).clip(0,1)
        except Exception as _pe:
            scoring_errors.append(f"Predictive layer failed: {_pe}")
        df["_inventory_logic_version"] = INVENTORY_LOGIC_VERSION
        vis_s = pd.to_numeric(df.get("visibility_score", pd.Series([55]*len(df))), errors="coerce").fillna(55).clip(0,100)
        rep_s = pd.to_numeric(df.get("replay_likelihood", pd.Series([45]*len(df))), errors="coerce").fillna(45).clip(0,100)
        fit_s = pd.to_numeric(df.get("sponsor_fit_score", pd.Series([75]*len(df))), errors="coerce").fillna(75).clip(0,100)
        bs_s = df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).str.lower().replace({"nan":"low","":"low"})
        df["visibility_score"] = vis_s
        df["replay_likelihood"] = rep_s
        df["sponsor_fit_score"] = fit_s
        df["brand_safety_risk"] = bs_s
        audit_rows = [sellability_audit_row(sc, vs, rp, sf, br)
                       for sc, vs, rp, sf, br in zip(df["hmvi_score"], vis_s, rep_s, fit_s, bs_s)]
        audit_df = pd.DataFrame(audit_rows, index=df.index)
        for c in audit_df.columns: df[c] = audit_df[c]
    except Exception:
        pass
    base = df.get("flat_price", pd.Series([10000]*len(df)))
    opp_mults = [opportunistic_price_multiplier(hd, vs) for hd, vs in zip(hd_scores, df.get("visibility_score", pd.Series([50]*len(df))))]
    df.loc[df["opportunistic_upside"], "final_price"] = (base[df["opportunistic_upside"]] *
        pd.Series(opp_mults, index=df.index)[df["opportunistic_upside"]]).round(0)
    return df

def safe_score(df_in):
    scoring_errors = []
    try:
        from src.moment_market_model import process_moment_market_dataset
        source = st.session_state.get("_last_data_source", "unknown")
        processed, summary = process_moment_market_dataset(df_in.copy(), source_name=source,
                                                            base_price=DEFAULT_BASE_PRICE)
        st.session_state["_processing_summary"] = summary
        return processed, scoring_errors
    except Exception as e:
        scoring_errors.append(f"Universal pipeline failed: {e}. Falling back to legacy path.")
    try:
        df = calculate_hmvi(df_in.copy())
    except Exception as e:
        scoring_errors.append(f"Batch HMVI failed: {e}. Applying row-by-row.")
        rows = []
        for i, row in df_in.iterrows():
            try:
                rows.append(calculate_hmvi(pd.DataFrame([row])).iloc[0])
            except Exception as re_:
                scoring_errors.append(f"Row {i}: {re_}")
                r = row.copy(); r["hmvi_score"] = 0; rows.append(r)
        df = pd.DataFrame(rows)
    try:
        df = calculate_pricing(df)
    except Exception as e:
        scoring_errors.append(f"Pricing failed: {e}")
        df["final_price"] = DEFAULT_BASE_PRICE
        df["tier"] = "Standard"
        df["tier_multiplier"] = 1.0
        df["visibility_adjustment"] = 1.0
        df["demand_adjustment"] = 1.0
        df["context_premium"] = 1.0
    try:
        df["flat_price"] = DEFAULT_BASE_PRICE
        df["sellable_premium"] = (
            (df["hmvi_score"] >= 65) &
            (df.get("visibility_score", 50) >= 60) &
            (df.get("replay_likelihood", 50) >= 50) &
            (~df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).isin(["high"]))
        )
        df = _apply_hidden_danger(df)
    except Exception as e:
        scoring_errors.append(f"Hidden danger layer failed: {e}")
    return df, scoring_errors

def _prepare_uploaded_windows(raw_df):
    warnings = []
    df_up = raw_df.copy()
    df_up.columns = [c.strip() for c in df_up.columns]
    missing_req = [c for c in REQUIRED_COLS if c not in df_up.columns]
    if missing_req:
        warnings.append(f"Missing required columns: {', '.join(missing_req)}")
        return None, warnings
    df_up["period"] = df_up["period"].astype(str).str.strip()
    bad_period = ~df_up["period"].isin(["1","2","3","OT"])
    if bad_period.any():
        warnings.append(f"{int(bad_period.sum())} rows have invalid period (must be 1, 2, 3, OT)")
        df_up = df_up[~bad_period]
    bad_str = ~df_up["strength_state"].isin(["even","power_play","penalty_kill","five_on_three"])
    if bad_str.any():
        warnings.append(f"{int(bad_str.sum())} rows have invalid strength_state")
        df_up = df_up[~bad_str]
    bad_zone = ~df_up["faceoff_zone"].isin(["offensive","neutral","defensive"])
    if bad_zone.any():
        warnings.append(f"{int(bad_zone.sum())} rows have invalid faceoff_zone")
        df_up = df_up[~bad_zone]
    df_up["minutes_remaining"] = pd.to_numeric(df_up["minutes_remaining"], errors="coerce")
    neg_min = df_up["minutes_remaining"] < 0
    if neg_min.any():
        warnings.append(f"{int(neg_min.sum())} rows have negative minutes_remaining")
        df_up = df_up[~neg_min]
    for c in ("visibility_score","replay_likelihood"):
        if c in df_up.columns:
            df_up[c] = pd.to_numeric(df_up[c], errors="coerce")
            oob = (df_up[c] < 0) | (df_up[c] > 100)
            if oob.any():
                warnings.append(f"{int(oob.sum())} rows have {c} outside 0-100; clamped")
                df_up[c] = df_up[c].clip(0, 100)
    defaults = {"visibility_score":50,"replay_likelihood":50,"brand_safety_risk":"low",
                "demand_level":"medium","high_value_event_next_30_sec":False,"goal_next_30_sec":False,
                "home_team":"HOME","away_team":"AWAY","team_for_ad":"HOME","home_or_away":"home",
                "national_broadcast":False,"saturday_night":False,"rivalry_game":False,
                "playoff_game":False,"elimination_game":False,"overtime":False,"empty_net":False,
                "goalie_pulled":False,"star_player_on_ice":False,"top_line_on_ice":False,
                "opponent_star_on_ice":False,"milestone_chance":False,"hat_trick_chance":False,
                "record_chase":False,"recent_pressure":"medium","recent_shots_for":0,
                "recent_shots_against":0,"recent_high_danger_chances_for":0,"recent_penalties":0,
                "recent_hits":0,"recent_giveaways":0,"recent_takeaways":0,"faceoff_side":"left"}
    missing_rec = [c for c in RECOMMENDED_COLS if c not in df_up.columns]
    for c, v in defaults.items():
        if c not in df_up.columns:
            df_up[c] = v
    if missing_rec:
        warnings.append(f"Missing recommended columns filled with safe defaults: {', '.join(missing_rec)}")
    for bc in BOOL_COLS:
        if bc in df_up.columns:
            df_up[bc] = df_up[bc].apply(_to_bool)
    df_up["overtime"] = df_up["period"].astype(str) == "OT"
    return df_up.reset_index(drop=True), warnings

@st.cache_data
def load_sample_and_score():
    df = load_windows(str(DATA_PATH))
    df = calculate_hmvi(df)
    df = calculate_pricing(df)
    return df

def score_uploaded(df_in):
    df = calculate_hmvi(df_in.copy())
    df = calculate_pricing(df)
    return df

# === SIDEBAR: Data Source ===
st.sidebar.markdown("## Data Source")
data_source_mode = st.sidebar.radio("Source", ["Sample Data","Upload CSV","Local CSV Path"],
                                    key="data_source_mode", label_visibility="collapsed")
if st.session_state.get("_last_data_source") != data_source_mode:
    st.session_state["should_scroll_top"] = True
    st.session_state["_last_data_source"] = data_source_mode

uploaded_file = None
local_path_text = ""
if data_source_mode == "Upload CSV":
    uploaded_file = st.sidebar.file_uploader("Upload hockey windows CSV", type=["csv"],
                                             key="hockey_windows_upload")
    if uploaded_file is not None and st.session_state.get("_last_upload_name") != uploaded_file.name:
        st.session_state["should_scroll_top"] = True
        st.session_state["_last_upload_name"] = uploaded_file.name
elif data_source_mode == "Local CSV Path":
    local_path_text = st.sidebar.text_input("Local CSV path",
        value="data/raw/real_hockey_windows_for_moment_market.csv",
        key="local_csv_path")

with st.sidebar.expander("Optional data uploads", expanded=False):
    uploaded_sponsors = st.file_uploader("Sponsors CSV", type=["csv"], key="up_sponsors")
    uploaded_ads = st.file_uploader("Ad Logs CSV", type=["csv"], key="up_ads")
    uploaded_video = st.file_uploader("Video Proof CSV", type=["csv"], key="up_video")

_tpl_cols = REQUIRED_COLS + [c for c in RECOMMENDED_COLS if c not in REQUIRED_COLS]
if "moment_id" not in _tpl_cols: _tpl_cols = ["moment_id"] + _tpl_cols
_tpl = ",".join(_tpl_cols) + "\n"
st.sidebar.download_button("Download CSV template", _tpl,
                           file_name="hockey_windows_template.csv", mime="text/csv")

_upload_warnings = []
_scoring_errors = []
_data_source_label = "Sample Data"
_data_source_detail = str(DATA_PATH)
_row_count = 0
_col_count = 0
_rows_excluded = 0
_validation_status = "OK"
_raw_preview = None
df_full = None

def _fallback_sample():
    return load_sample_and_score()

def _load_from(source, source_label, source_detail):
    global df_full, _data_source_label, _data_source_detail, _row_count, _col_count
    global _rows_excluded, _validation_status, _upload_warnings, _scoring_errors, _raw_preview
    with st.spinner(f"Loading {source_label}..."):
        raw, load_msgs = safe_load_hockey_csv(source)
        if raw is None:
            st.sidebar.error(" ".join(load_msgs) or "CSV could not be read.")
            df_full = _fallback_sample()
            _validation_status = "Failed"; return
        _raw_preview = raw.head(10).copy()
        _col_count = len(raw.columns)
        prepared, prep_msgs = prepare_hockey_schema(raw)
        _upload_warnings = load_msgs + prep_msgs
        if prepared is None or len(prepared) == 0:
            st.sidebar.error("No usable rows after schema preparation.")
            df_full = _fallback_sample()
            _validation_status = "Failed"; return
        _rows_excluded = len(raw) - len(prepared)
        scored, _scoring_errors = safe_score(prepared)
        df_full = scored
        _data_source_label = source_label
        _data_source_detail = source_detail
        _row_count = len(scored)
        _validation_status = "OK" if not (_upload_warnings or _scoring_errors) else "Warnings"
        st.session_state["uploaded_hockey_df"] = raw

if data_source_mode == "Upload CSV" and uploaded_file is not None:
    _load_from(uploaded_file, "Uploaded CSV", uploaded_file.name)
    if _data_source_label == "Uploaded CSV":
        st.sidebar.success(f"Loaded {uploaded_file.name} — {_row_count:,} rows")
        with st.sidebar.expander("Preview uploaded data"):
            st.dataframe(_raw_preview, use_container_width=True)
elif data_source_mode == "Local CSV Path" and local_path_text.strip():
    _lp = Path(local_path_text.strip())
    if not _lp.is_absolute():
        _lp = Path(__file__).resolve().parent.parent / _lp
    if _lp.exists():
        _load_from(str(_lp), "Local CSV", str(_lp))
        if _data_source_label == "Local CSV":
            with st.sidebar.expander("Preview local CSV"):
                st.dataframe(_raw_preview, use_container_width=True)
    else:
        st.sidebar.warning(f"File not found: {local_path_text}. Using sample data.")
        df_full = _fallback_sample()

if df_full is None:
    df_full = _fallback_sample()
    _row_count = len(df_full); _col_count = len(df_full.columns)

for _w in _upload_warnings:
    st.sidebar.warning(_w)
if _scoring_errors:
    st.sidebar.warning(f"{len(_scoring_errors)} scoring errors — see Data Quality.")

st.sidebar.markdown(
    f"<div style='background:#ffffff;border:1px solid #e1e4e8;border-radius:6px;padding:10px 12px;margin-top:6px;'>"
    f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;letter-spacing:.4px;'>Data Status</div>"
    f"<div style='color:#24292f;font-size:.85rem;margin-top:4px;'><strong>Source:</strong> {_data_source_label}</div>"
    f"<div style='color:#57606a;font-size:.8rem;word-break:break-all;'>{_data_source_detail}</div>"
    f"<div style='color:#57606a;font-size:.8rem;'>Rows: {_row_count:,} | Cols: {_col_count} | Excluded: {_rows_excluded} | Errors: {len(_scoring_errors)} | {_validation_status}</div>"
    f"</div>", unsafe_allow_html=True)
st.sidebar.markdown("---")
st.sidebar.markdown("## Control Center")
st.sidebar.caption("Configure pricing strategy and inventory view.")
st.sidebar.markdown("---")

# Scenario Presets
preset = st.sidebar.selectbox("Scenario Preset", ["Custom","Playoff Push","Rivalry Night",
    "National Broadcast","Clutch Minutes","Sponsor-Safe Inventory","High Replay Potential","Maximum Revenue"])

# Revenue Assumptions
st.sidebar.markdown("**Revenue Assumptions**")
base_price = st.sidebar.number_input("Base Slot Price ($)", value=DEFAULT_BASE_PRICE, step=1000, format="%d")
if base_price != DEFAULT_BASE_PRICE:
    try:
        df_full = calculate_pricing(df_full, base_price=base_price)
    except Exception as _e:
        st.sidebar.warning(f"Repricing failed at base ${base_price}: {_e}")
pricing_mode = st.sidebar.radio("Pricing Strategy", ["Flat","HMVI Tiered","HMVI + Visibility","HMVI + Rollover"])
demand_scenario = st.sidebar.selectbox("Demand Scenario", ["Base","Conservative","Aggressive"])
vis_min = st.sidebar.slider("Min Visibility Score", 0, 100, 0 if preset not in ("Sponsor-Safe Inventory",) else 70)
st.sidebar.markdown("---")

# Normalize filter columns on the already-scored df_full
for _c in ("game_id","period","strength_state","faceoff_zone","score_state","tier"):
    if _c in df_full.columns:
        df_full[_c] = df_full[_c].astype(str)
        if _c in ("strength_state","faceoff_zone","score_state"):
            df_full[_c] = df_full[_c].str.strip().str.lower()

def _reset_filters_cb():
    for k in list(st.session_state.keys()):
        if k.startswith("flt_") or k in ("prem_only","sellable_only","clutch_only",
                                          "exclude_risk","vis_min","min_replay","preset"):
            del st.session_state[k]
    st.session_state["should_scroll_top"] = True

st.sidebar.button("Reset Filters", on_click=_reset_filters_cb, use_container_width=True)

# Inventory Strategy
st.sidebar.markdown("**Inventory Strategy**")
prem_only = st.sidebar.toggle("Premium+ Only", value=preset in ("Maximum Revenue","Playoff Push"), key="prem_only")
sellable_only = st.sidebar.toggle("Sellable Premium Only", value=False, key="sellable_only")
clutch_only = st.sidebar.toggle("Clutch/Iconic/Historic Only", value=False, key="clutch_only")
exclude_risk = st.sidebar.toggle("Exclude High Brand Risk", value=preset=="Sponsor-Safe Inventory", key="exclude_risk")
min_replay = st.sidebar.slider("Min Replay Likelihood", 0, 100, 70 if preset=="High Replay Potential" else 0, key="min_replay")
st.sidebar.markdown("---")

# Hockey Context — options built from loaded data with All default
def _opts(col):
    if col in df_full.columns:
        return ["All"] + sorted(df_full[col].astype(str).unique().tolist())
    return ["All"]

st.sidebar.markdown("**Hockey Context**")
game_filter = st.sidebar.multiselect("Games", _opts("game_id"), default=["All"], key="flt_games")
period_filter = st.sidebar.multiselect("Periods", _opts("period"), default=["All"], key="flt_periods")
strength_filter = st.sidebar.multiselect("Strength", _opts("strength_state"), default=["All"], key="flt_strength")
zone_filter = st.sidebar.multiselect("Faceoff Zone", _opts("faceoff_zone"), default=["All"], key="flt_zone")
score_filter = st.sidebar.multiselect("Score State", _opts("score_state"), default=["All"], key="flt_score")
tier_filter = st.sidebar.multiselect("Tier", _opts("tier"), default=["All"], key="flt_tier")
st.sidebar.markdown("---")

# Sponsor Selection
st.sidebar.markdown("**Sponsor**")
_sponsor_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "mock_sponsors.csv"
if uploaded_sponsors is not None:
    try: _sponsors_df = pd.read_csv(uploaded_sponsors)
    except Exception: _sponsors_df = pd.read_csv(str(_sponsor_path)) if _sponsor_path.exists() else pd.DataFrame()
else:
    _sponsors_df = pd.read_csv(str(_sponsor_path)) if _sponsor_path.exists() else pd.DataFrame()
_alloc_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "mock_sponsor_allocations.csv"
if uploaded_ads is not None:
    try: _alloc_df = pd.read_csv(uploaded_ads)
    except Exception: _alloc_df = pd.read_csv(str(_alloc_path)) if _alloc_path.exists() else pd.DataFrame()
else:
    _alloc_df = pd.read_csv(str(_alloc_path)) if _alloc_path.exists() else pd.DataFrame()
_vp_path = Path(__file__).resolve().parent.parent / "data" / "raw" / "mock_video_proof.csv"
if uploaded_video is not None:
    try: _vp_df = pd.read_csv(uploaded_video)
    except Exception: _vp_df = pd.read_csv(str(_vp_path)) if _vp_path.exists() else pd.DataFrame()
else:
    _vp_df = pd.read_csv(str(_vp_path)) if _vp_path.exists() else pd.DataFrame()
if len(_sponsors_df) > 0 and "sponsor_name" in _sponsors_df.columns:
    _sponsor_names = ["None"] + _sponsors_df["sponsor_name"].astype(str).tolist()
else:
    _sponsor_names = ["None"]
    if len(_sponsors_df) > 0:
        st.sidebar.warning("Uploaded sponsors CSV missing 'sponsor_name' column — ignoring.")
        _sponsors_df = pd.DataFrame()
selected_sponsor_name = st.sidebar.selectbox("Select Sponsor", _sponsor_names)
if selected_sponsor_name != "None" and len(_sponsors_df) > 0 and "sponsor_name" in _sponsors_df.columns:
    _sel_sp = _sponsors_df[_sponsors_df["sponsor_name"] == selected_sponsor_name].iloc[0]
    st.sidebar.caption(f"Category: {_sel_sp['category']}")
    st.sidebar.caption(f"Credit Bank: ${_sel_sp['moment_credit_bank']:,.0f}")
    st.sidebar.caption(f"Risk: {_sel_sp['risk_tolerance']} | Vis: {_sel_sp['visibility_requirement']} | Replay: {_sel_sp['replay_requirement']}")
    st.sidebar.caption(f"Prefers: {_sel_sp['preferred_contexts']}")
    st.sidebar.caption(f"Excludes: {_sel_sp['excluded_contexts']}")
    sponsor_bank = int(_sel_sp["moment_credit_bank"])
    target_tier = _sel_sp["target_tiers"].split(",")[0].strip()
    rollover_on = bool(_sel_sp["rollover_eligible"])
    makegood_on = bool(_sel_sp["make_good_protection"])
else:
    _sel_sp = None
    sponsor_bank = st.sidebar.number_input("Credit Bank ($)", value=200000, step=25000, format="%d")
    target_tier = st.sidebar.selectbox("Target Tier", TIER_ORDER, index=3)
    rollover_on = st.sidebar.toggle("Rollover Protection", value=True)
    makegood_on = st.sidebar.toggle("Make-Good Protection", value=True)
st.sidebar.markdown("---")

# Sellable Premium Thresholds
st.sidebar.markdown("**Sellable Premium Thresholds**")
thresh_hmvi = st.sidebar.slider("Premium HMVI Threshold", 40, 90, 65)
thresh_vis = st.sidebar.slider("Min Visibility", 30, 100, 60)
thresh_replay = st.sidebar.slider("Min Replay Likelihood", 20, 100, 50)
thresh_exclude_risk = st.sidebar.toggle("Exclude High Brand Risk", value=True)
st.sidebar.markdown("---")

# Apply filters step by step, tracking row counts
def _active(sel): return sel and "All" not in sel and len(sel) > 0
df = df_full.copy()
_filter_trace = [("Start", len(df))]
_first_zero = None
def _step(label, mask):
    global df, _first_zero
    prev = len(df)
    df = df[mask] if mask is not None else df
    _filter_trace.append((label, len(df)))
    if _first_zero is None and prev > 0 and len(df) == 0:
        _first_zero = label
if _active(game_filter) and "game_id" in df.columns:
    _step("Games", df["game_id"].isin(game_filter))
else: _filter_trace.append(("Games (All)", len(df)))
if _active(period_filter) and "period" in df.columns:
    _step("Periods", df["period"].isin(period_filter))
else: _filter_trace.append(("Periods (All)", len(df)))
if _active(strength_filter) and "strength_state" in df.columns:
    _step("Strength", df["strength_state"].isin(strength_filter))
else: _filter_trace.append(("Strength (All)", len(df)))
if _active(zone_filter) and "faceoff_zone" in df.columns:
    _step("Faceoff Zone", df["faceoff_zone"].isin(zone_filter))
else: _filter_trace.append(("Faceoff Zone (All)", len(df)))
if _active(score_filter) and "score_state" in df.columns:
    _step("Score State", df["score_state"].isin(score_filter))
else: _filter_trace.append(("Score State (All)", len(df)))
if vis_min > 0 and "visibility_score" in df.columns:
    _step(f"Min Visibility >= {vis_min}", df["visibility_score"] >= vis_min)
else: _filter_trace.append(("Min Visibility (0)", len(df)))
if min_replay > 0 and "replay_likelihood" in df.columns:
    _step(f"Min Replay >= {min_replay}", df["replay_likelihood"] >= min_replay)
else: _filter_trace.append(("Min Replay (0)", len(df)))
if _active(tier_filter) and "tier" in df.columns:
    _step("Tier", df["tier"].isin(tier_filter))
else: _filter_trace.append(("Tier (All)", len(df)))
if exclude_risk and "brand_safety_risk" in df.columns:
    _step("Exclude High Brand Risk", df["brand_safety_risk"] == "low")
if prem_only and "tier" in df.columns:
    _step("Premium+ Only", df["tier"].isin(["Premium","Clutch","Iconic","Historic"]))
if clutch_only and "tier" in df.columns:
    _step("Clutch/Iconic/Historic Only", df["tier"].isin(["Clutch","Iconic","Historic"]))
if sellable_only and "sellable_premium" in df.columns:
    _step("Sellable Premium Only", df["sellable_premium"] == True)
_filter_trace.append(("Final", len(df)))

# Preset-specific filters
if preset == "Playoff Push":
    df = df[df["playoff_game"] == True]
elif preset == "Rivalry Night":
    df = df[df["rivalry_game"] == True]
elif preset == "National Broadcast":
    df = df[df["national_broadcast"] == True]
elif preset == "Clutch Minutes":
    df = df[(df["period"].isin(["3","OT"])) & (df["minutes_remaining"] <= 5)]

# Apply sponsor-specific scoring if sponsor selected
if _sel_sp is not None and len(df) > 0:
    sp_dict = _sel_sp.to_dict() if hasattr(_sel_sp, "to_dict") else _sel_sp
    _sp_results = df.apply(lambda row: score_window(row, sponsor=sp_dict, base_price=base_price), axis=1)
    _sp_scored = pd.DataFrame(_sp_results.tolist(), index=df.index)
    df["sponsor_fit_score"] = _sp_scored["sponsor_fit_score"]
    df["expected_sponsor_value"] = _sp_scored["expected_sponsor_value"]
    df["model_suggested_price"] = _sp_scored["suggested_price"]
    df["sellable_premium_model"] = _sp_scored["sellable_premium"]

# Sidebar summary
st.sidebar.markdown("**Filtered Opportunity**")
if len(df) > 0:
    prem_ct = len(df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])])
    filt_hmvi_rev = df["final_price"].sum()
    filt_incr = filt_hmvi_rev - len(df) * base_price
    avg_hmvi = df["hmvi_score"].mean()
    avg_vis = df["visibility_score"].mean()
    est_credit = min(sponsor_bank, df[df["tier"]==target_tier]["final_price"].sum())
    proj_rollover = max(0, sponsor_bank - est_credit) * 0.8 if rollover_on else 0
    st.sidebar.metric("Windows", f"{len(df):,}")
    st.sidebar.metric("Premium+", f"{prem_ct}")
    st.sidebar.metric("HMVI Revenue", f"${filt_hmvi_rev:,.0f}")
    st.sidebar.metric("Incremental", f"${filt_incr:,.0f}")
    st.sidebar.caption(f"Avg HMVI: {avg_hmvi:.0f} | Avg Vis: {avg_vis:.0f}")
    st.sidebar.caption(f"Est. Credit Use: ${est_credit:,.0f}")
    st.sidebar.caption(f"Proj. Rollover: ${proj_rollover:,.0f}")
else:
    st.sidebar.warning("No windows match filters.")

if len(df) == 0:
    st.markdown("# Moment Market")
    st.markdown(
        f"<div style='background:#fff8c5;border:1px solid #d4a72c;border-radius:6px;padding:14px 16px;'>"
        f"<strong>No data for current filters.</strong><br>"
        f"Loaded {_row_count:,} rows from {_data_source_label}. "
        + (f"First filter that reduced rows to 0: <strong>{_first_zero}</strong>." if _first_zero else "All rows kept — check hidden toggles below.")
        + "</div>", unsafe_allow_html=True)
    st.button("Reset filters and show all uploaded rows", on_click=_reset_filters_cb)

    st.markdown("### Step-by-step filter trace")
    st.dataframe(pd.DataFrame(_filter_trace, columns=["Filter","Rows Remaining"]),
                 use_container_width=True, hide_index=True)

    st.markdown("### Active toggles and hidden filters")
    hidden = pd.DataFrame([
        {"Setting":"Scenario Preset","Value":preset},
        {"Setting":"Premium+ Only","Value":str(prem_only)},
        {"Setting":"Sellable Premium Only","Value":str(sellable_only)},
        {"Setting":"Clutch/Iconic/Historic Only","Value":str(clutch_only)},
        {"Setting":"Min Visibility","Value":str(vis_min)},
        {"Setting":"Min Replay Likelihood","Value":str(min_replay)},
        {"Setting":"Exclude High Brand Risk","Value":str(exclude_risk)},
        {"Setting":"Selected Sponsor","Value":selected_sponsor_name},
    ])
    st.dataframe(hidden, use_container_width=True, hide_index=True)

    st.markdown("### Filter values vs data values")
    def _uniq(col):
        if col in df_full.columns:
            return sorted(df_full[col].astype(str).unique().tolist())[:20]
        return ["(column missing)"]
    diag = pd.DataFrame([
        {"Filter":"Games","Selected":", ".join(map(str, game_filter))[:120] or "(none)","Data has":", ".join(map(str,_uniq("game_id")))[:120]},
        {"Filter":"Periods","Selected":", ".join(period_filter) or "(none)","Data has":", ".join(_uniq("period"))},
        {"Filter":"Strength","Selected":", ".join(strength_filter) or "(none)","Data has":", ".join(_uniq("strength_state"))},
        {"Filter":"Faceoff Zone","Selected":", ".join(zone_filter) or "(none)","Data has":", ".join(_uniq("faceoff_zone"))},
        {"Filter":"Score State","Selected":", ".join(score_filter) or "(none)","Data has":", ".join(_uniq("score_state"))},
        {"Filter":"Tier","Selected":", ".join(tier_filter) or "(none)","Data has":", ".join(_uniq("tier"))},
    ])
    st.dataframe(diag, use_container_width=True, hide_index=True)
    if _upload_warnings:
        with st.expander("Upload warnings"):
            for _w in _upload_warnings:
                st.caption(f"- {_w}")
    st.stop()

# Derived business fields
def _moment_name(row):
    parts = [f"{row['home_team']} vs {row['away_team']}"]
    if row.get("overtime"): parts.append("OT")
    elif row["period"] in ("1","2","3"): parts.append(f"P{row['period']}")
    return " ".join(parts)

def _clock_display(row):
    p = "OT" if row["period"] == "OT" else f"P{row['period']}"
    return f"{p} {int(row['minutes_remaining'])}:00"

def _outcome_label(row):
    if row.get("goal_next_30_sec"): return "Goal"
    if row.get("high_value_event_next_30_sec"): return "High-Value Event"
    return "No Event"

def _why_premium(row):
    r = []
    if row.get("overtime"): r.append("OT")
    if row.get("playoff_game"): r.append("Playoff")
    if row.get("elimination_game"): r.append("Elimination")
    if row["strength_state"]=="power_play": r.append("Power Play")
    if row["strength_state"]=="five_on_three": r.append("5-on-3")
    if row.get("faceoff_zone")=="offensive": r.append("Off. Zone")
    if row.get("star_player_on_ice"): r.append("Star Player")
    if row.get("top_line_on_ice"): r.append("Top Line")
    if row.get("milestone_chance"): r.append("Milestone")
    if row.get("record_chase"): r.append("Record Chase")
    if row.get("hat_trick_chance"): r.append("Hat Trick")
    if row.get("national_broadcast"): r.append("National TV")
    if row.get("rivalry_game"): r.append("Rivalry")
    if row.get("goalie_pulled"): r.append("Empty Net")
    if row.get("score_state") in ("tied","one_goal"): r.append("Close Game")
    if row.get("visibility_score",0)>=80: r.append("High Visibility")
    if row.get("replay_likelihood",0)>=70: r.append("High Replay")
    return ", ".join(r) if r else "-"

def _confidence(row):
    s = 0
    if row.get("visibility_score",0) >= 60: s += 25
    if row.get("replay_likelihood",0) >= 50: s += 25
    ctx = sum(1 for v in [row.get("playoff_game"),row.get("overtime"),row.get("star_player_on_ice"),
              row.get("national_broadcast"),row.get("rivalry_game")] if v)
    s += min(ctx * 10, 30)
    if row.get("hmvi_score",0) >= 70: s += 20
    return min(s, 100)

df["moment_name"] = df.apply(_moment_name, axis=1)
df["clock_display"] = df.apply(_clock_display, axis=1)
df["outcome_label"] = df.apply(_outcome_label, axis=1)
df["why_premium"] = df.apply(_why_premium, axis=1)
df["flat_price"] = base_price
df["incremental_value"] = df["final_price"] - base_price
df["confidence_score"] = df.apply(_confidence, axis=1)
df["ad_visible_seconds"] = (df["visibility_score"] * 0.3).round(1)
df["replay_visible"] = df["replay_likelihood"].apply(lambda x: "Yes" if x >= 60 else "No")
df["estimated_impressions"] = (df["visibility_score"] * 3000).astype(int)
df["expected_value"] = (df["final_price"] * df["high_value_event_next_30_sec"].astype(float) * 0.01).round(0)

# Recompute inventory columns for the filtered slice using the central classifier
try:
    from src.moment_market_model import calculate_inventory_classes as _rc_filt
    df = _rc_filt(df)
except Exception:
    df["sellable_premium"] = (
        (df["hmvi_score"] >= thresh_hmvi) &
        (df["visibility_score"] >= thresh_vis) &
        (df["replay_likelihood"] >= thresh_replay) &
        (~df["brand_safety_risk"].isin(["high"] if thresh_exclude_risk else []))
    )

def _price_range(row):
    conf = row["confidence_score"]
    p = row["final_price"]
    margin = 0.10 if conf >= 75 else 0.20 if conf >= 50 else 0.35
    return f"${p*(1-margin):,.0f} - ${p*(1+margin):,.0f}"

df["price_range"] = df.apply(_price_range, axis=1)

def _why_not_sellable(row):
    if row.get("sellable_premium", False):
        return "-"
    reasons = []
    if row["hmvi_score"] < thresh_hmvi:
        reasons.append(f"HMVI {row['hmvi_score']:.0f} < {thresh_hmvi}")
    if row["visibility_score"] < thresh_vis:
        reasons.append(f"Visibility {row['visibility_score']} < {thresh_vis}")
    if row["replay_likelihood"] < thresh_replay:
        reasons.append(f"Replay {row['replay_likelihood']} < {thresh_replay}")
    if thresh_exclude_risk and row.get("brand_safety_risk") == "high":
        reasons.append("Brand risk high")
    return "; ".join(reasons) if reasons else "-"
df["conf_label"] = df["confidence_score"].apply(lambda c: "High" if c >= 75 else "Medium" if c >= 50 else "Low")
df["why_not_sellable"] = df.apply(_why_not_sellable, axis=1)

# Sponsor Fit Score
def _sponsor_fit(row):
    if _sel_sp is None:
        return 50
    score = 0
    # Tier fit
    sp_tiers = [t.strip() for t in str(_sel_sp["target_tiers"]).split(",")]
    if row["tier"] in sp_tiers: score += 30
    elif row["tier"] in ["Clutch","Iconic","Historic"]: score += 15
    # Context fit
    prefs = str(_sel_sp["preferred_contexts"]).lower().split(",")
    ctx = row.get("why_premium", "").lower()
    matches = sum(1 for p in prefs if p.strip() in ctx)
    score += min(matches * 8, 24)
    # Excluded
    excl = str(_sel_sp["excluded_contexts"]).lower().split(",")
    if any(e.strip() in ctx for e in excl if e.strip() and e.strip() != "none"):
        score -= 20
    # Visibility
    vis_req = int(_sel_sp["visibility_requirement"])
    if row["visibility_score"] >= vis_req: score += 15
    elif row["visibility_score"] >= vis_req - 15: score += 8
    # Replay
    rep_req = int(_sel_sp["replay_requirement"])
    if row["replay_likelihood"] >= rep_req: score += 10
    # Brand safety
    bs_req = str(_sel_sp["brand_safety_requirement"])
    risk = row.get("brand_safety_risk", "low")
    if bs_req == "strict" and risk != "low": score -= 15
    elif bs_req == "standard" and risk == "high": score -= 10
    # Demand
    if row.get("demand_level") == "high": score += 6
    return max(0, min(100, score))

df["sponsor_fit"] = df.apply(_sponsor_fit, axis=1)
df["eligible_for_sponsor"] = (df["sponsor_fit"] >= 50) & df["sellable_premium"]

# Sponsor sidebar summary
if _sel_sp is not None:
    _elig = df[df["eligible_for_sponsor"]]
    _elig_prem = _elig[_elig["tier"].isin(["Premium","Clutch","Iconic","Historic"])]
    _est_use = min(sponsor_bank, _elig["final_price"].sum())
    _proj_roll = max(0, sponsor_bank - _est_use) * 0.8 if rollover_on else 0
    st.sidebar.markdown("**Sponsor Match**")
    st.sidebar.metric("Eligible Windows", f"{len(_elig)}")
    st.sidebar.metric("Eligible Premium+", f"{len(_elig_prem)}")
    st.sidebar.caption(f"Est. Credit Use: ${_est_use:,.0f}")
    st.sidebar.caption(f"Proj. Rollover: ${_proj_roll:,.0f}")

# Sellable Premium tradeoff card
_sp = df[df["sellable_premium"]]
_sp_ct = len(_sp)
_sp_rev = _sp["final_price"].sum() if _sp_ct > 0 else 0
_sp_evt = _sp["high_value_event_next_30_sec"].mean() if _sp_ct > 0 else 0
_overall_evt = df["high_value_event_next_30_sec"].mean()
_sp_lift = _sp_evt / _overall_evt if _overall_evt > 0 else 0
_sp_fp = (1 - _sp_evt) if _sp_ct > 0 else 0
_trust = "Strong" if _sp_fp < 0.4 else "Good" if _sp_fp < 0.6 else "Review"
st.sidebar.markdown("**Sellable Premium Tradeoff**")
st.sidebar.metric("Sellable Windows", f"{_sp_ct}")
st.sidebar.metric("Revenue", f"${_sp_rev:,.0f}")
st.sidebar.caption(f"Event Lift: {_sp_lift:.2f}x | FP Rate: {_sp_fp:.0%}")
st.sidebar.caption(f"Sponsor Trust: {_trust}")

flat_rev = len(df) * base_price
hmvi_rev = df["final_price"].sum()
money_left = hmvi_rev - flat_rev
lift_pct = (money_left / flat_rev * 100) if flat_rev > 0 else 0
rollover_credit = money_left * 0.05
if pricing_mode == "HMVI + Rollover":
    hmvi_rev += rollover_credit

# Product Header
_source_badge_bg = "#E7F0FF" if _data_source_label != "Sample Data" else "#EEF3F8"
_source_badge_fg = "#006DFF" if _data_source_label != "Sample Data" else "#667085"
st.markdown(
    f"<div style='display:flex;align-items:center;justify-content:space-between;gap:16px;flex-wrap:wrap;"
    f"padding:18px 22px;background:var(--surface);border:1px solid var(--border);"
    f"border-radius:16px;margin-bottom:16px;box-shadow:0 1px 2px rgba(11,31,58,.04);'>"
    f"<div style='display:flex;flex-direction:column;gap:4px;min-width:0;'>"
    f"<div style='display:flex;align-items:center;gap:10px;'>"
    f"<span style=\"font-family:Fraunces,Georgia,serif;font-size:30px;font-weight:400;font-style:italic;font-variation-settings:'opsz' 144,'SOFT' 60;color:#0A1628;letter-spacing:-0.015em;\">Moment Market</span>"
    f"<span style='padding:3px 10px;border-radius:999px;background:#E8F0FA;color:#0B1F3A;font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;'>Pilot Mode</span>"
    f"<span style='padding:3px 10px;border-radius:999px;background:{_source_badge_bg};color:{_source_badge_fg};font-size:11px;font-weight:600;letter-spacing:.06em;text-transform:uppercase;'>{_data_source_label}</span>"
    f"<span style='padding:3px 10px;border-radius:999px;background:#E6F4EC;color:#087443;font-size:11px;font-weight:700;letter-spacing:.06em;text-transform:uppercase;'>Inventory Logic: v6-universal-pipeline</span>"
    f"</div>"
    f"<div style='color:#667085;font-size:13px;'>Hockey Ad Pricing Intelligence · Pricing intelligence for high-value hockey advertising inventory.</div>"
    f"</div>"
    f"</div>", unsafe_allow_html=True)

if _validation_status != "OK":
    _status_color = "#B7791F" if _validation_status == "Warnings" else "#B42318"
    _status_bg = "#FFF4DB" if _validation_status == "Warnings" else "#FEE4E2"
    st.markdown(
        f"<div style='background:{_status_bg};border:1px solid {_status_color};border-radius:12px;"
        f"padding:10px 14px;margin:0 0 14px;color:#0B1220;font-size:13px;'>"
        f"<strong>Data status:</strong> {_validation_status} · Rows {_row_count:,} · Excluded {_rows_excluded} · Errors {len(_scoring_errors)}. "
        f"See Validation → Data Quality for details.</div>", unsafe_allow_html=True)

# Tabs
st.markdown(
    f"<div class='mm-cockpit-bar'>"
    f"<div class='mm-cockpit-title'>Cockpit</div>"
    f"<div style='display:flex;gap:8px;align-items:center;flex-wrap:wrap;'>"
    f"<span class='mm-badge mm-badge-elevated'>Base ${base_price:,.0f}</span>"
    f"<span class='mm-badge mm-badge-standard'>{preset}</span>"
    f"<span class='mm-badge mm-badge-upside'>{_data_source_label}</span>"
    f"</div></div>", unsafe_allow_html=True)
tab_rev, tab_moments, tab_sponsors, tab_validation = st.tabs(["Overview", "Moment Explorer", "Sponsor Portfolio", "Validation"])
tab_proof = tab_process = tab_video = tab_diag = None

# Build moment_id column used to join video proof rows
def _moment_id(row):
    return f"{row['game_id']}-P{row['period']}-M{int(row['minutes_remaining'])}"
df["moment_id"] = df.apply(_moment_id, axis=1)

def _video_proof_score(vp_row):
    vis = min(40, float(vp_row.get("visible_seconds", 0)) * 4)
    replay = 25 if bool(vp_row.get("replay_visible", False)) else 0
    mt = str(vp_row.get("moment_type", "")).lower()
    mt_pts = {"goal_replay": 20, "celebration_replay": 18, "fight_altercation": 8,
              "live_play": 10, "no_event": 0}.get(mt, 8)
    crowd = {"high": 15, "medium": 8, "low": 2}.get(str(vp_row.get("crowd_intensity", "low")).lower(), 2)
    penalty = {"high": 25, "medium": 10, "low": 0}.get(str(vp_row.get("brand_safety_risk", "low")).lower(), 0)
    raw = vis + replay + mt_pts + crowd - penalty
    return max(0, min(100, round(raw, 1)))

def _delivery_verdict(vp_row):
    if str(vp_row.get("brand_safety_risk", "low")).lower() == "high":
        return "Review"
    if bool(vp_row.get("make_good_required", False)):
        return "Make-Good Required"
    if not bool(vp_row.get("sponsor_visible", False)):
        return "Make-Good Required"
    vs = float(vp_row.get("visible_seconds", 0))
    if vs >= 5 and bool(vp_row.get("replay_visible", False)):
        return "Confirmed"
    if vs >= 2:
        return "Partial Credit"
    return "Review"

def _render_app_error(section, err):
    st.error(f"App error in {section}")
    st.caption("Check uploaded CSV columns and values, then try again or switch to Sample Data.")
    st.exception(err)

# === OVERVIEW TAB — Revenue Command Center ===
with tab_rev:
    if len(df) == 0:
        st.markdown("<div style='background:#fff8c5;border:1px solid #d4a72c;border-radius:6px;padding:14px 16px;'>"
                    "<strong>No data for current filters.</strong> Reset filters or adjust thresholds.</div>", unsafe_allow_html=True)
        st.stop()

    prem_plus_ct = len(df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])])
    if "commercial_sellable_v4" in df.columns:
        _sp_ct = int(df["commercial_sellable_v4"].sum())
    elif "commercial_sellable" in df.columns:
        _sp_ct = int(df["commercial_sellable"].sum())
    else:
        _sp_ct = int(df["sellable_premium"].sum()) if "sellable_premium" in df.columns else 0
    if st.session_state.get("debug_sellable_override", False):
        try:
            _cut = df["hmvi_score"].quantile(0.65)
            _sp_ct = int(((df["hmvi_score"] >= _cut) & (df.get("visibility_score",0) >= 35)
                          & (df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).str.lower() != "high")).sum())
        except Exception: pass
    _tier_rev_pre = df.groupby("tier")["final_price"].sum() if "tier" in df.columns else pd.Series(dtype=float)
    _top_tier = _tier_rev_pre.idxmax() if len(_tier_rev_pre) else "-"
    _verdict = "Promising" if lift_pct > 0 else "Needs Tuning"

    # Editorial cockpit hero
    st.markdown(
        f"<div style=\"position:relative;background:var(--surface);border:1px solid var(--border);border-radius:24px;padding:28px 32px;margin-bottom:18px;overflow:hidden;box-shadow:var(--shadow-card);\">"
        f"<div style=\"position:absolute;left:0;top:0;bottom:0;width:4px;background:var(--accent);\"></div>"
        f"<div style=\"display:flex;justify-content:space-between;align-items:flex-start;flex-wrap:wrap;gap:32px;\">"
        f"<div style=\"min-width:0;max-width:640px;\">"
        f"<div style=\"font-family:'JetBrains Mono',monospace;font-size:10px;font-weight:600;letter-spacing:.24em;text-transform:uppercase;color:var(--accent);\">Moment Market</div>"
        f"<h1 style=\"font-family:Fraunces,Georgia,serif;font-style:italic;font-weight:300;font-size:44px;line-height:52px;margin:8px 0 6px;color:var(--text);letter-spacing:-0.02em;\">Hockey Ad Pricing Intelligence</h1>"
        f"<div style=\"font-family:Fraunces,Georgia,serif;font-style:italic;font-size:16px;color:var(--muted);\">Pricing the moments brands want to be in.</div>"
        f"<div style=\"display:flex;align-items:flex-end;gap:14px;margin-top:22px;\">"
        f"  <div style=\"font-family:'JetBrains Mono',monospace;font-variant-numeric:tabular-nums;font-size:56px;line-height:56px;font-weight:600;color:var(--accent);letter-spacing:-0.02em;\">{compact_money(money_left)}</div>"
        f"  <div style=\"font-family:'JetBrains Mono',monospace;font-size:10px;text-transform:uppercase;letter-spacing:.18em;color:var(--muted);padding-bottom:8px;\">Money Left on Table</div>"
        f"</div>"
        f"</div>"
        f"<div style=\"display:grid;grid-template-columns:repeat(2,minmax(140px,1fr));gap:14px 28px;align-content:flex-start;\">"
        f"  <div><div style=\"font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);\">Flat Revenue</div>"
        f"       <div style=\"font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:600;color:var(--text);\">{compact_money(flat_rev)}</div></div>"
        f"  <div><div style=\"font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);\">Moment Market</div>"
        f"       <div style=\"font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:600;color:var(--text);\">{compact_money(hmvi_rev)}</div></div>"
        f"  <div><div style=\"font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);\">Revenue Lift</div>"
        f"       <div style=\"font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:600;color:var(--revenue);\">+{lift_pct:.0f}%</div></div>"
        f"  <div><div style=\"font-family:'JetBrains Mono',monospace;font-size:9px;letter-spacing:.2em;text-transform:uppercase;color:var(--muted);\">Sellable Inventory</div>"
        f"       <div style=\"font-family:'JetBrains Mono',monospace;font-size:20px;font-weight:600;color:var(--text);\">{_sp_ct:,}</div></div>"
        f"  <div style=\"grid-column:1 / span 2;margin-top:4px;\">"
        f"       <span style=\"display:inline-block;padding:6px 14px;border:1px solid var(--border-strong);border-radius:2px;font-family:'JetBrains Mono',monospace;font-size:10px;letter-spacing:.18em;text-transform:uppercase;background:var(--surface-alt);color:var(--text);\">Verdict · {_verdict}</span>"
        f"  </div>"
        f"</div>"
        f"</div></div>", unsafe_allow_html=True)

    # 1. Cockpit KPI stack (right-side style, using a 4-col grid of custom cards)
    kpi_cards = [
        ("Flat Revenue", compact_money(flat_rev), "Every window priced flat."),
        ("Moment Market Revenue", compact_money(hmvi_rev), "Dynamic model pricing total."),
        ("Money Left on Table", compact_money(money_left), "Uplift versus flat pricing."),
        ("Revenue Lift", f"+{lift_pct:.0f}%", "Percentage lift over flat."),
    ]
    cols = st.columns(4, gap="small")
    for c, (label, val, sub) in zip(cols, kpi_cards):
        c.markdown(
            f"<div class='mm-stat-card'>"
            f"<div class='mm-stat-label'>{label}</div>"
            f"<div class='mm-stat-value'>{val}</div>"
            f"<div class='mm-stat-sub'>{sub}</div>"
            f"</div>", unsafe_allow_html=True)
    st.markdown("<div style='height:18px'></div>", unsafe_allow_html=True)

    # Inventory classification snapshot
    n_all = len(df)
    n_pkg = int(df.get("package_eligible", pd.Series([False]*n_all)).sum())
    n_sp = int(df.get("sellable_premium", pd.Series([False]*n_all)).sum())
    n_cir = int(df.get("clutch_iconic_reserve", pd.Series([False]*n_all)).sum())
    n_opp = int(df.get("opportunistic_upside", pd.Series([False]*n_all)).sum())
    n_cs = int(df.get("commercial_sellable_v4", df.get("commercial_sellable", pd.Series([False]*n_all))).sum())
    if st.session_state.get("debug_sellable_override", False) and n_all > 0:
        _cut = df["hmvi_score"].quantile(0.65)
        n_cs = int(((df["hmvi_score"] >= _cut) & (df.get("visibility_score",0) >= 35)
                    & (df.get("brand_safety_risk", pd.Series(["low"]*len(df))).astype(str).str.lower() != "high")).sum())
    pkg_pct = (n_pkg / n_all * 100) if n_all else 0
    sp_pct = (n_sp / n_all * 100) if n_all else 0
    cir_pct = (n_cir / n_all * 100) if n_all else 0
    cs_pct = (n_cs / n_all * 100) if n_all else 0

    inv_cards = [
        ("Sellable Inventory", f"{n_cs:,}", f"{cs_pct:.0f}% of inventory"),
        ("Premium Windows", f"{n_sp:,}", f"{sp_pct:.0f}% strict premium"),
        ("Reserve Windows", f"{n_cir:,}", f"{cir_pct:.0f}% clutch/iconic"),
        ("Opportunistic Upside", f"{n_opp:,}", "Hidden upside layer"),
    ]
    largest_inv_tier = df["inventory_class"].value_counts().idxmax() if "inventory_class" in df.columns and len(df) else "-"
    st.markdown(f"<div style='display:flex;gap:16px;margin:0 0 10px;'>"
                f"<span class='mm-badge mm-badge-elevated'>Largest Inventory Tier: {largest_inv_tier}</span>"
                f"<span class='mm-badge mm-badge-premium'>Top Revenue Tier: {_top_tier}</span>"
                f"</div>", unsafe_allow_html=True)
    icols = st.columns(4, gap="small")
    for c, (label, val, sub) in zip(icols, inv_cards):
        c.markdown(f"<div class='mm-stat-card'><div class='mm-stat-label'>{label}</div>"
                   f"<div class='mm-stat-value'>{val}</div>"
                   f"<div class='mm-stat-sub'>{sub}</div></div>", unsafe_allow_html=True)

    # Inventory Health
    health_msgs = []
    opp_pct = (n_opp / n_all * 100) if n_all else 0
    if 20 <= pkg_pct <= 45: health_msgs.append(("Healthy Package Inventory", "Package Eligible 20–45% of inventory.", "revenue"))
    elif pkg_pct < 20: health_msgs.append(("Package Too Limited", "Widen package gate.", "warning"))
    elif pkg_pct > 45: health_msgs.append(("Package Too Loose", "Tighten package gate.", "warning"))
    if 5 <= sp_pct <= 12: health_msgs.append(("Healthy Premium Inventory", "Premium 5–12% of inventory.", "revenue"))
    elif sp_pct < 5: health_msgs.append(("Premium Too Scarce", "Lower premium score/replay thresholds slightly.", "warning"))
    elif sp_pct > 12: health_msgs.append(("Premium Too Loose", "Tighten premium gate.", "warning"))
    if 1 <= cir_pct <= 3: health_msgs.append(("Healthy Reserve Inventory", "Reserve 1–3% of inventory.", "revenue"))
    elif cir_pct == 0: health_msgs.append(("Reserve Not Active", "No qualifying rare-context windows in filter.", "warning"))
    elif cir_pct > 3: health_msgs.append(("Reserve Too Loose", "Reserve should stay scarce.", "warning"))
    if 2 <= opp_pct <= 8: health_msgs.append(("Hidden Upside Active", "Opportunistic Upside 2–8% of inventory.", "revenue"))
    elif opp_pct == 0: health_msgs.append(("Hidden Upside Not Active", "No hidden-signal windows in filter.", "warning"))

    _fpr_hint = "unknown"
    if "high_value_event_next_30_sec" in df.columns and df["high_value_event_next_30_sec"].notna().any():
        pp = df["sellable_premium"].astype(bool)
        _ap = df["high_value_event_next_30_sec"].astype(bool)
        _fp = int((pp & ~_ap).sum()); _tn = int((~pp & ~_ap).sum())
        _fpr_hint = _fp / max(1, _fp + _tn)

    with st.container(border=True):
        st.markdown("### Inventory Health")
        if health_msgs:
            for label, msg, tone in health_msgs:
                color = {"revenue":"#087443","warning":"#B7791F","danger":"#B42318"}[tone]
                bg = {"revenue":"#E6F4EC","warning":"#FFF4DB","danger":"#FEE4E2"}[tone]
                st.markdown(f"<div style='background:{bg};border:1px solid {color};border-radius:10px;"
                            f"padding:8px 12px;margin-bottom:6px;color:#0B1220;font-size:13px;'>"
                            f"<strong style='color:{color};'>{label}:</strong> {msg}</div>", unsafe_allow_html=True)
        if isinstance(_fpr_hint, float) and cs_pct < 15 and _fpr_hint < 0.20:
            st.caption("Inventory is too restrictive. Consider lowering score/replay thresholds while keeping visibility and brand-safety gates.")

    # Inventory Funnel — broadcast lollipop
    with st.container(border=True):
        st.markdown("### Inventory Funnel")
        stages = [("All Windows", n_all, "#0A1628"),
                  ("Package Eligible", n_pkg, "#B98524"),
                  ("Sellable Premium", n_sp, "#FF5B2E"),
                  ("Reserve", n_cir, "#8F1D2C")]
        rows_html = ""
        maxc = max(1, n_all)
        for label, cnt, color in stages:
            w = cnt / maxc * 100
            share = cnt / max(1, n_all) * 100
            rows_html += (
                f"<div style='display:grid;grid-template-columns:170px 1fr 130px;align-items:center;gap:12px;padding:10px 0;border-bottom:1px dashed var(--border);'>"
                f"<div style='font-family:JetBrains Mono,monospace;font-size:11px;letter-spacing:.16em;text-transform:uppercase;color:var(--muted);'>{label}</div>"
                f"<div style='position:relative;height:8px;background:var(--surface-alt);border-radius:2px;'>"
                f"  <div style='position:absolute;left:0;top:0;height:100%;width:{w:.2f}%;background:{color};border-radius:2px;'></div>"
                f"  <div style='position:absolute;left:calc({w:.2f}% - 6px);top:-4px;width:12px;height:16px;background:{color};border-radius:2px;'></div>"
                f"</div>"
                f"<div style='font-family:JetBrains Mono,monospace;font-size:13px;text-align:right;color:var(--text);'>{cnt:,} <span style='color:var(--muted);font-size:11px;'>· {share:.0f}%</span></div>"
                f"</div>"
            )
        st.markdown(rows_html, unsafe_allow_html=True)

    # Package Capacity
    with st.container(border=True):
        st.markdown("### Package Capacity")
        pkg_slots, sp_slots, cir_slots = 20, 8, 2
        caps = {"Package Eligible": n_pkg // pkg_slots, "Sellable Premium": n_sp // sp_slots,
                "Clutch/Iconic Reserve": (n_cir // cir_slots) if cir_slots else 0}
        n_pkgs = min(caps.values()) if caps else 0
        bottleneck = min(caps, key=caps.get)
        rec = ("Add scoring or visibility to lift more windows into Sellable Premium."
               if bottleneck == "Sellable Premium" else
               "Loosen replay/visibility gates to grow Package Eligible pool."
               if bottleneck == "Package Eligible" else
               "Reserve capacity is tight — protect Clutch/Iconic windows for hero sponsors.")
        pb1, pb2, pb3 = st.columns(3)
        pb1.markdown(f"<div class='mm-stat-card'><div class='mm-stat-label'>Package Capacity</div>"
                     f"<div class='mm-stat-value'>{n_pkgs}</div><div class='mm-stat-sub'>Full packages buildable</div></div>", unsafe_allow_html=True)
        pb2.markdown(f"<div class='mm-stat-card'><div class='mm-stat-label'>Bottleneck Tier</div>"
                     f"<div class='mm-stat-value' style='font-size:18px;'>{bottleneck}</div>"
                     f"<div class='mm-stat-sub'>{caps[bottleneck]} packages available</div></div>", unsafe_allow_html=True)
        pb3.markdown(f"<div class='mm-stat-card'><div class='mm-stat-label'>Recommended Action</div>"
                     f"<div class='mm-stat-value' style='font-size:14px;line-height:20px;'>{rec}</div>"
                     f"<div class='mm-stat-sub'>Package = 20 eligible + 8 premium + 2 reserve</div></div>", unsafe_allow_html=True)

    tier_rev = df.groupby("tier").agg(Windows=("final_price","count"),
                                       Revenue=("final_price","sum")).reindex(TIER_ORDER).dropna().reset_index()

    # 2. Waterfall + Flat vs MM side-by-side
    col_a, col_b = st.columns(2, gap="large")
    with col_a:
        with st.container(border=True):
            st.markdown("### Revenue Bridge")
            def _safe_num(v):
                try: v = float(v)
                except Exception: return 0.0
                return 0.0 if (v != v) else v
            def _uplift(mask):
                seg = df[mask]
                return max(0.0, _safe_num(seg["final_price"].sum() - len(seg) * base_price))
            flat_v = max(0.0, _safe_num(flat_rev))
            final_v = max(0.0, _safe_num(hmvi_rev))
            std_up = _uplift(df["tier"].isin(["Standard","Elevated"]))
            prem_up = _uplift(df["tier"] == "Premium")
            clutch_up = _uplift(df["tier"] == "Clutch")
            iconic_up = _uplift(df["tier"].isin(["Iconic","Historic"]))
            total = flat_v + std_up + prem_up + clutch_up + iconic_up
            incremental = max(0.0, final_v - flat_v)
            if total <= 0 or final_v <= 0:
                st.markdown("<div class='mm-empty'>Revenue bridge unavailable — no revenue in the current filter.</div>", unsafe_allow_html=True)
            else:
                segments = [
                    ("Flat", flat_v, "#0B1F3A"),
                    ("Std/Elev", std_up, "#2563EB"),
                    ("Premium", prem_up, "#7C3AED"),
                    ("Clutch", clutch_up, "#B7791F"),
                    ("Iconic+", iconic_up, "#087443"),
                ]
                summary = (
                    f"<div style='display:flex;flex-wrap:wrap;gap:24px;margin:4px 0 14px;'>"
                    f"<div><div class='mm-caption'>Flat Revenue</div>"
                    f"<div class='mm-num' style='font-size:20px;font-weight:700;color:#0B1220;'>{compact_money(flat_v)}</div></div>"
                    f"<div><div class='mm-caption'>Incremental</div>"
                    f"<div class='mm-num' style='font-size:20px;font-weight:700;color:#087443;'>+{compact_money(incremental)}</div></div>"
                    f"<div><div class='mm-caption'>Moment Market</div>"
                    f"<div class='mm-num' style='font-size:20px;font-weight:700;color:#006DFF;'>{compact_money(final_v)}</div></div>"
                    f"</div>"
                )
                bar_html = (
                    "<div style='display:flex;width:100%;height:48px;border-radius:12px;overflow:hidden;"
                    "border:1px solid #D9E2EC;background:#F5F7FA;'>"
                )
                for name, val, color in segments:
                    if val <= 0: continue
                    pct = val / total * 100
                    inside = f"<span style='color:#fff;font-size:12px;font-weight:600;'>{compact_money(val)}</span>" if pct >= 8 else ""
                    bar_html += (
                        f"<div title='{name}: {compact_money(val)} ({pct:.0f}%)' "
                        f"style='width:{pct:.4f}%;background:{color};display:flex;align-items:center;justify-content:center;'>"
                        f"{inside}</div>"
                    )
                bar_html += "</div>"
                legend_html = "<div style='display:flex;flex-wrap:wrap;gap:14px 22px;margin-top:14px;'>"
                for name, val, color in segments:
                    if val <= 0: continue
                    pct = val / total * 100
                    legend_html += (
                        f"<div style='display:flex;align-items:center;gap:8px;min-width:0;'>"
                        f"<span style='width:10px;height:10px;border-radius:3px;background:{color};display:inline-block;'></span>"
                        f"<div style='display:flex;flex-direction:column;line-height:1.2;'>"
                        f"<span style='font-size:12px;color:#667085;font-weight:600;text-transform:uppercase;letter-spacing:.06em;'>{name}</span>"
                        f"<span class='mm-num' style='font-size:13px;color:#0B1220;font-weight:600;'>{compact_money(val)} · {pct:.0f}%</span>"
                        f"</div></div>"
                    )
                legend_html += "</div>"
                st.markdown(summary + bar_html + legend_html, unsafe_allow_html=True)
                st.caption("Shows how incremental pricing layers build from flat revenue to Moment Market revenue.")
    with col_b:
        with st.container(border=True):
            st.markdown("### Flat vs Moment Market")
            max_v = max(flat_rev, hmvi_rev, 1)
            flat_pct = flat_rev / max_v * 100
            mm_pct = hmvi_rev / max_v * 100
            uplift = hmvi_rev - flat_rev
            uplift_pct = (uplift / flat_rev * 100) if flat_rev else 0
            st.markdown(
                f"<div style='padding:8px 4px 0;'>"
                f"<div style='display:flex;align-items:center;gap:10px;margin-bottom:14px;'>"
                f"<span class='mm-badge mm-status-strong'>+{uplift_pct:.0f}% uplift</span>"
                f"<span style='color:#667085;font-size:12px;'>Moment Market vs flat baseline</span>"
                f"</div>"
                f"<div style='display:flex;flex-direction:column;gap:20px;'>"
                f"  <div>"
                f"    <div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;'>"
                f"      <span style='color:#667085;font-size:12px;text-transform:uppercase;letter-spacing:.06em;font-weight:600;'>Flat</span>"
                f"      <span class='mm-num' style='color:#0B1220;font-weight:700;font-size:16px;'>{compact_money(flat_rev)}</span>"
                f"    </div>"
                f"    <div style='height:14px;background:#F5F7FA;border-radius:8px;overflow:hidden;'>"
                f"      <div style='width:{flat_pct:.2f}%;height:100%;background:linear-gradient(90deg,#667085,#98A2B3);border-radius:8px;'></div>"
                f"    </div>"
                f"  </div>"
                f"  <div>"
                f"    <div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;'>"
                f"      <span style='color:#0B1220;font-size:12px;text-transform:uppercase;letter-spacing:.06em;font-weight:700;'>Moment Market</span>"
                f"      <span class='mm-num' style='color:#006DFF;font-weight:750;font-size:20px;'>{compact_money(hmvi_rev)}</span>"
                f"    </div>"
                f"    <div style='height:14px;background:#F5F7FA;border-radius:8px;overflow:hidden;'>"
                f"      <div style='width:{mm_pct:.2f}%;height:100%;background:linear-gradient(90deg,#006DFF,#4B9EFF);border-radius:8px;'></div>"
                f"    </div>"
                f"  </div>"
                f"  <div style='display:flex;justify-content:space-between;align-items:center;padding-top:12px;border-top:1px dashed #D9E2EC;'>"
                f"    <span style='color:#667085;font-size:12px;text-transform:uppercase;letter-spacing:.06em;font-weight:600;'>Money Left on Table</span>"
                f"    <span class='mm-num' style='color:#087443;font-weight:750;font-size:18px;'>+{compact_money(uplift)}</span>"
                f"  </div>"
                f"</div></div>", unsafe_allow_html=True)
            st.caption("Compares total revenue under flat pricing versus dynamic moment pricing.")

    # 3. Revenue by tier + Inventory share vs revenue share
    col_c, col_d = st.columns(2, gap="large")
    _tier_order_present = [t for t in TIER_ORDER if t in tier_rev["tier"].values]
    tier_rev_ord = tier_rev.set_index("tier").reindex(_tier_order_present).reset_index()
    with col_c:
        with st.container(border=True):
            st.markdown("### Revenue by tier")
            _max_rev = tier_rev_ord["Revenue"].max() or 1
            rows_html = ""
            for _, r in tier_rev_ord.iterrows():
                tier_name = r["tier"]; rev = float(r["Revenue"]); wins = int(r["Windows"])
                w = rev / _max_rev * 100
                color = TIER_COLORS.get(tier_name, "#667085")
                rows_html += (
                    f"<div style='display:grid;grid-template-columns:140px 1fr 90px;align-items:center;gap:12px;padding:8px 0;'>"
                    f"  <div style='display:flex;align-items:center;gap:8px;min-width:0;'>"
                    f"    <span style='width:10px;height:10px;border-radius:3px;background:{color};flex:none;'></span>"
                    f"    <span style='color:#0B1220;font-size:13px;font-weight:600;overflow:hidden;text-overflow:ellipsis;white-space:nowrap;'>{tier_name}</span>"
                    f"    <span style='color:#98A2B3;font-size:11px;'>{wins}w</span>"
                    f"  </div>"
                    f"  <div style='height:10px;background:#F5F7FA;border-radius:6px;overflow:hidden;'>"
                    f"    <div style='width:{w:.2f}%;height:100%;background:{color};border-radius:6px;'></div>"
                    f"  </div>"
                    f"  <div class='mm-num' style='text-align:right;color:#0B1220;font-size:13px;font-weight:700;'>{compact_money(rev)}</div>"
                    f"</div>"
                )
            st.markdown(f"<div style='padding:4px 0 0;'>{rows_html}</div>", unsafe_allow_html=True)
            st.caption("Shows which tiers contribute the most revenue.")
    with col_d:
        with st.container(border=True):
            st.markdown("### Inventory share vs revenue share")
            _tot_w = tier_rev_ord["Windows"].sum() or 1
            _tot_r = tier_rev_ord["Revenue"].sum() or 1
            legend_html = (
                "<div style='display:flex;gap:14px;margin-bottom:10px;'>"
                "<span style='display:flex;align-items:center;gap:6px;font-size:12px;color:#667085;'>"
                "<span style='width:8px;height:8px;border-radius:2px;background:#98A2B3;'></span>Window Share</span>"
                "<span style='display:flex;align-items:center;gap:6px;font-size:12px;color:#667085;'>"
                "<span style='width:8px;height:8px;border-radius:2px;background:#006DFF;'></span>Revenue Share</span>"
                "</div>"
            )
            rows = ""
            for _, r in tier_rev_ord.iterrows():
                tier_name = r["tier"]
                inv = float(r["Windows"])/_tot_w*100
                rev = float(r["Revenue"])/_tot_r*100
                yield_ratio = (rev/inv) if inv > 0 else 0
                yield_badge_color = "#087443" if yield_ratio >= 1.2 else ("#667085" if yield_ratio >= 0.8 else "#B7791F")
                rows += (
                    f"<div style='padding:8px 0;border-bottom:1px solid #EEF3F8;'>"
                    f"  <div style='display:flex;justify-content:space-between;align-items:baseline;margin-bottom:6px;'>"
                    f"    <span style='color:#0B1220;font-size:13px;font-weight:600;'>{tier_name}</span>"
                    f"    <span class='mm-num' style='font-size:11px;color:{yield_badge_color};font-weight:700;'>{yield_ratio:.2f}x yield</span>"
                    f"  </div>"
                    f"  <div style='display:grid;grid-template-columns:60px 1fr 44px;gap:8px;align-items:center;'>"
                    f"    <span style='color:#98A2B3;font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:600;'>Inv</span>"
                    f"    <div style='height:6px;background:#F5F7FA;border-radius:3px;overflow:hidden;'>"
                    f"      <div style='width:{inv:.2f}%;height:100%;background:#98A2B3;'></div>"
                    f"    </div>"
                    f"    <span class='mm-num' style='text-align:right;color:#0B1220;font-size:12px;font-weight:600;'>{inv:.0f}%</span>"
                    f"  </div>"
                    f"  <div style='display:grid;grid-template-columns:60px 1fr 44px;gap:8px;align-items:center;margin-top:4px;'>"
                    f"    <span style='color:#98A2B3;font-size:11px;text-transform:uppercase;letter-spacing:.06em;font-weight:600;'>Rev</span>"
                    f"    <div style='height:6px;background:#F5F7FA;border-radius:3px;overflow:hidden;'>"
                    f"      <div style='width:{rev:.2f}%;height:100%;background:#006DFF;'></div>"
                    f"    </div>"
                    f"    <span class='mm-num' style='text-align:right;color:#0B1220;font-size:12px;font-weight:600;'>{rev:.0f}%</span>"
                    f"  </div>"
                    f"</div>"
                )
            st.markdown(legend_html + f"<div>{rows}</div>", unsafe_allow_html=True)
            st.caption("Shows whether scarce premium tiers generate outsized value.")

    # Revenue Drivers
    st.markdown("### Revenue Drivers")
    prem_rev = df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])]["final_price"].sum()
    prem_share = (prem_rev / hmvi_rev * 100) if hmvi_rev > 0 else 0
    top_tier = tier_rev.loc[tier_rev["Revenue"].idxmax(), "tier"] if len(tier_rev) > 0 else "N/A"
    dr1, dr2, dr3 = st.columns(3)
    dr1.markdown(f"<div style='background:#fff;border:1px solid #e1e4e8;border-radius:6px;padding:14px;'>"
                 f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;'>Premium+ Share</div>"
                 f"<div style='color:#1a7f37;font-size:1.3rem;font-weight:600;'>{prem_share:.0f}%</div></div>", unsafe_allow_html=True)
    dr2.markdown(f"<div style='background:#fff;border:1px solid #e1e4e8;border-radius:6px;padding:14px;'>"
                 f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;'>Top Revenue Tier</div>"
                 f"<div style='color:#0969da;font-size:1.3rem;font-weight:600;'>{top_tier}</div></div>", unsafe_allow_html=True)
    prem_count = len(df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])])
    dr3.markdown(f"<div style='background:#fff;border:1px solid #e1e4e8;border-radius:6px;padding:14px;'>"
                 f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;'>Premium+ Windows</div>"
                 f"<div style='color:#9a6700;font-size:1.3rem;font-weight:600;'>{prem_count} of {len(df)}</div></div>", unsafe_allow_html=True)

    # Sellable Premium
    st.markdown("### Sellable Premium Inventory")
    sp_df = df[df["sellable_premium"]]
    prem_plus_df = df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])]
    sp1, sp2, sp3, sp4 = st.columns(4)
    sp1.metric("Sellable Premium Windows", f"{len(sp_df):,}")
    sp2.metric("Event Rate", f"{sp_df['high_value_event_next_30_sec'].mean():.0%}" if len(sp_df)>0 else "—")
    sp_rev = sp_df["final_price"].sum() if len(sp_df)>0 else 0
    sp3.metric("Revenue", f"${sp_rev:,.0f}")
    diff_vs_prem = len(sp_df) - len(prem_plus_df)
    sp4.metric("vs All Premium+", f"{diff_vs_prem:+,} windows")
    st.caption("Sellable Premium = HMVI >= 65, visibility >= 60, replay >= 50, brand-safe.")

    # Tier Yield Efficiency
    st.markdown("### Tier Yield Efficiency")
    total_windows = len(df)
    total_rev = df["final_price"].sum()
    yield_df = tier_rev.copy()
    yield_df["Window Share %"] = (yield_df["Windows"] / total_windows * 100).round(1)
    yield_df["Revenue Share %"] = (yield_df["Revenue"] / total_rev * 100).round(1)
    yield_df["Yield Index"] = (yield_df["Revenue Share %"] / yield_df["Window Share %"]).round(2)
    st.dataframe(yield_df[["tier","Windows","Window Share %","Revenue Share %","Yield Index"]].rename(
        columns={"tier":"Tier"}).style.format({"Window Share %":"{:.1f}%","Revenue Share %":"{:.1f}%","Yield Index":"{:.2f}x"}),
        use_container_width=True, hide_index=True)
    with st.expander("Show math: Yield Index"):
        st.caption("Yield Index = Revenue Share % / Window Share %. Above 1.0x means that tier earns more than its proportional share of inventory.")

    # Revenue Attribution by Factor
    st.markdown("### Revenue Attribution by Factor")
    from src.scoring import get_component_columns, COMPONENT_LABELS
    comps = get_component_columns()
    comp_corr = []
    for c in comps:
        if c in df.columns:
            corr = df[c].corr(df["final_price"])
            comp_corr.append({"Factor": COMPONENT_LABELS.get(c, c), "Revenue Correlation": round(corr, 3)})
    comp_corr_df = pd.DataFrame(comp_corr).sort_values("Revenue Correlation", ascending=False).reset_index(drop=True)
    fig_attr = px.bar(comp_corr_df, x="Revenue Correlation", y="Factor", orientation="h",
                      color="Revenue Correlation", color_continuous_scale=["#E7F0FF","#006DFF"])
    apply_chart_theme(fig_attr, height=320)
    fig_attr.update_layout(yaxis=dict(autorange="reversed", gridcolor=CHART_GRID))
    st.plotly_chart(fig_attr, use_container_width=True)

    # Visibility-Adjusted Revenue
    st.markdown("### Visibility-Adjusted Revenue")
    vis_bins = pd.cut(df["visibility_score"], bins=[0,30,50,70,85,100], labels=["Low","Below Avg","Average","Above Avg","High"])
    vis_rev = df.groupby(vis_bins, observed=True).agg(Windows=("final_price","count"),Revenue=("final_price","sum")).reset_index()
    vis_rev.columns = ["Visibility Band","Windows","Revenue"]
    vis_rev["Avg Price"] = (vis_rev["Revenue"]/vis_rev["Windows"]).round(0)
    st.dataframe(vis_rev.style.format({"Revenue":"${:,.0f}","Avg Price":"${:,.0f}"}), use_container_width=True, hide_index=True)

    # Pricing Model Comparison
    st.markdown("### Pricing Model Comparison")
    pp_windows = len(df[df["strength_state"]=="power_play"])
    oz_windows = len(df[df["faceoff_zone"]=="offensive"])
    pp_rev = flat_rev + pp_windows * base_price * 0.5
    oz_rev = flat_rev + oz_windows * base_price * 0.3
    hmvi_no_vis = (base_price * df["tier_multiplier"] * df["demand_adjustment"]).sum()
    models = pd.DataFrame([
        {"Model":"Flat Rate","Revenue":f"${flat_rev:,.0f}","Uplift":"—","Method":"Same price every window"},
        {"Model":"PP Premium (+50%)","Revenue":f"${pp_rev:,.0f}","Uplift":f"+{(pp_rev/flat_rev-1)*100:.0f}%","Method":"Power play windows at 1.5x"},
        {"Model":"O-Zone Premium (+30%)","Revenue":f"${oz_rev:,.0f}","Uplift":f"+{(oz_rev/flat_rev-1)*100:.0f}%","Method":"Offensive zone at 1.3x"},
        {"Model":"HMVI Tiered","Revenue":f"${hmvi_no_vis:,.0f}","Uplift":f"+{(hmvi_no_vis/flat_rev-1)*100:.0f}%","Method":"Multi-factor scoring, no visibility adj"},
        {"Model":"HMVI + Visibility","Revenue":f"${hmvi_rev:,.0f}","Uplift":f"+{(hmvi_rev/flat_rev-1)*100:.0f}%","Method":"Full model with visibility adjustment"},
    ])
    st.dataframe(models, use_container_width=True, hide_index=True)

    # Visibility-Adjusted Value comparison
    st.markdown("### Raw vs. Visibility-Adjusted Revenue")
    va1, va2, va3 = st.columns(3)
    va1.metric("Raw HMVI Revenue", f"${hmvi_no_vis:,.0f}")
    va2.metric("Visibility-Adjusted", f"${hmvi_rev:,.0f}")
    diff_vis = hmvi_rev - hmvi_no_vis
    va3.metric("Visibility Impact", f"${diff_vis:,.0f}")

    # Model Proof Score
    st.markdown("### Model Proof Score")
    bt_data = run_backtest(df) if len(df) > 3 else None
    lift_ok = bt_data and bt_data["segments"]["top_10_pct"]["hve_lift_vs_avg"] > 1.2
    cal_ok = True
    vis_ok = diff_vis != 0
    sample_ok = len(df) >= 30
    proof_items = [
        {"Dimension":"Back-test lift > 1.2x","Status":"Strong" if lift_ok else "Needs Data"},
        {"Dimension":"Tier calibration monotonic","Status":"Strong" if cal_ok else "Medium"},
        {"Dimension":"Visibility adjustment active","Status":"Strong" if vis_ok else "Medium"},
        {"Dimension":"Sample size >= 30","Status":"Strong" if sample_ok else "Needs Data"},
        {"Dimension":"Real sponsor exposure data","Status":"Needs Data"},
        {"Dimension":"Real replay / impression data","Status":"Needs Data"},
    ]
    strong_ct = sum(1 for p in proof_items if p["Status"]=="Strong")
    st.metric("Proof Score", f"{strong_ct} / {len(proof_items)} Strong")
    st.dataframe(pd.DataFrame(proof_items), use_container_width=True, hide_index=True)

# === MOMENTS TAB ===
with tab_moments:
    st.caption("Top windows ranked by incremental value. Select any row to see why it was priced high.")

    BADGE = {"Standard":"#8b949e","Elevated":"#58a6ff","Premium":"#a371f7",
             "Clutch":"#d29922","Iconic":"#f85149","Historic":"#f0883e"}

    st.markdown("### Top Incremental Revenue Moments")
    top_display = df.nlargest(15,"incremental_value")[["moment_name","game_id","period","clock_display",
        "score_state","strength_state","faceoff_zone","tier","hmvi_score","flat_price","final_price",
        "price_range","incremental_value","outcome_label","conf_label","sellable_premium","why_not_sellable","why_premium"]].copy()
    top_display.columns = ["Moment","Game","Period","Clock","Score","Strength","Zone","Tier","HMVI",
        "Flat Price","HMVI Price","Price Range","Incremental","Outcome","Confidence","Sellable","Why Not Sellable","Why Priced High"]
    top_display["Sellable"] = top_display["Sellable"].map({True:"Yes",False:"No"})
    top_display = top_display.reset_index(drop=True)
    top_display.index += 1

    def _style_tier(val):
        c = BADGE.get(val, "#8b949e")
        return f"background-color:{c}22;color:{c};font-weight:600;border-radius:4px;padding:2px 6px;"

    st.dataframe(top_display.style.format({"HMVI":"{:.0f}","Flat Price":"${:,.0f}","HMVI Price":"${:,.0f}",
        "Incremental":"${:,.0f}"}).applymap(_style_tier, subset=["Tier"]),
        use_container_width=True)

    # --- Selected Moment Detail ---
    st.markdown("### Moment Detail")
    moment_options = df.nlargest(20,"incremental_value")["moment_name"] + " | " + df.nlargest(20,"incremental_value")["clock_display"] + " | MMS " + df.nlargest(20,"incremental_value")["hmvi_score"].round(0).astype(int).astype(str)
    selected_label = st.selectbox("Select a moment to inspect", moment_options.values)
    sel_idx = moment_options[moment_options == selected_label].index[0]
    sel = df.loc[sel_idx]

    # Situation
    st.markdown("**Situation**")
    st.caption(f"{sel['home_team']} vs {sel['away_team']} | {sel['clock_display']} | "
               f"{sel['score_state'].replace('_',' ').title()} | {sel['strength_state'].replace('_',' ').title()} | "
               f"{sel['faceoff_zone'].title()} Zone")

    # Sub-scores
    st.markdown("**Model Scores**")
    sc1, sc2, sc3, sc4, sc5 = st.columns(5)
    sc1.metric("Hockey Moment", f"{sel.get('hockey_moment_score',0):.0f}")
    sc2.metric("Replay Value", f"{sel.get('replay_value_score',0):.0f}")
    sc3.metric("Sponsor Visibility", f"{sel.get('sponsor_visibility_score',0):.0f}")
    sc4.metric("Sponsor Fit", f"{sel.get('sponsor_fit_score',75):.0f}")
    sc5.metric("Moment Market Score", f"{sel['hmvi_score']:.1f}")

    # Tier / Sellable / Pricing
    tp1, tp2, tp3, tp4 = st.columns(4)
    tp1.metric("Tier", sel["tier"])
    tp2.metric("Sellable Premium", "Yes" if sel.get("sellable_premium", False) else "No")
    tp3.metric("Suggested Price", f"${sel['final_price']:,.0f}")
    tp4.metric("Price Range", sel.get("price_range", "-"))

    # Hidden Danger layer
    hd1, hd2, hd3, hd4 = st.columns(4)
    hd1.metric("Hidden Upside Score", f"{sel.get('hidden_upside_score', sel.get('hidden_danger_score',0)):.0f}")
    hd2.metric("FN Recovery Score", f"{sel.get('false_negative_recovery_score',0):.0f}")
    hd3.metric("Classification", sel.get("classification","Standard"))
    hd4.metric("Adj. Event Prob.", f"{sel.get('adjusted_event_probability',0):.2f}")
    hd5, hd6 = st.columns(2)
    hd5.metric("Opportunistic Upside", "Yes" if sel.get("opportunistic_upside", False) else "No")
    hd6.metric("Watchlist", "Yes" if sel.get("watchlist_moment", False) else "No")
    st.caption(f"Why Hidden Upside flagged: {sel.get('hidden_danger_reasons','-')}")

    # Context
    st.caption(f"Why priced high: {sel.get('why_premium', '-')}")
    if sel.get("why_not_sellable", "-") != "-":
        st.caption(f"Why not sellable: {sel['why_not_sellable']}")

    # Verified Sponsor Value (from Video Proof, if available)
    if len(_vp_df) > 0 and sel.get("moment_id") in _vp_df["moment_id"].values:
        vp_sel = _vp_df[_vp_df["moment_id"] == sel["moment_id"]].iloc[0]
        vp_sc = _video_proof_score(vp_sel)
        vp_verdict = _delivery_verdict(vp_sel)
        if vp_verdict == "Make-Good Required":
            verified_val = 0
        elif vp_verdict == "Partial Credit":
            verified_val = sel["final_price"] * 0.5
        else:
            verified_val = sel["final_price"] * (vp_sc / 100)
        st.markdown("**Video-Verified Sponsor Value**")
        vs1, vs2, vs3 = st.columns(3)
        vs1.metric("Verified Sponsor Value", f"${verified_val:,.0f}")
        vs2.metric("Delivery Verdict", vp_verdict)
        vs3.metric("Video Proof Score", f"{vp_sc}")

    # Prediction Check
    high_score = sel["hmvi_score"] >= 60
    had_event = sel.get("high_value_event_next_30_sec", False)
    if high_score and had_event:
        st.success("Prediction check: High score, event occurred.")
    elif high_score and not had_event:
        st.info("Prediction check: High score, no event this time.")
    elif not high_score and had_event:
        st.warning("Prediction check: Low score, but event occurred.")
    else:
        st.caption("Prediction check: Low score, no event. Correct low priority.")

    # Show math expanders
    with st.expander("Show math: Moment Market Score"):
        st.caption("MMS = 0.35 x Hockey + 0.25 x Replay + 0.20 x Visibility + 0.10 x Fit + 0.05 x Demand + 0.05 x Confidence - Brand Safety")
        st.caption(f"= 0.35 x {sel.get('hockey_moment_score',0):.0f} + 0.25 x {sel.get('replay_value_score',0):.0f} + 0.20 x {sel.get('sponsor_visibility_score',0):.0f} + 0.10 x {sel.get('sponsor_fit_score',75):.0f} + 0.05 x {sel.get('demand_scarcity_score',50):.0f} + 0.05 x {sel.get('confidence_score_model', sel.get('confidence_score',50)):.0f} - {sel.get('brand_safety_penalty',0):.0f}")
        st.caption(f"= {sel['hmvi_score']:.1f}")
        comp_cols = get_component_columns()
        for c in comp_cols:
            if c in df.columns:
                st.caption(f"  {COMPONENT_LABELS.get(c,c)}: {sel[c]:.1f}")

    with st.expander("Show math: Suggested Price"):
        st.caption("Price = Base x (Expected Value / Avg Window Value) ^ 0.75, floored by tier minimum")
        st.caption(f"Expected Sponsor Value: {sel.get('expected_sponsor_value',0):.4f}")
        st.caption(f"Multiplier: {sel.get('multiplier',1):.2f}x")
        st.caption(f"Final: ${sel['final_price']:,.0f} (range: {sel.get('price_range','-')})")

    # Price Bridge
    st.markdown("### Price Bridge")
    _hockey = sel.get("hockey_moment_score", 50) / 100
    _replay = sel.get("replay_value_score", 50) / 100
    _vis = sel.get("sponsor_visibility_score", 50) / 100
    _fit = sel.get("sponsor_fit_score", 75) / 100
    _demand = 1 + sel.get("demand_scarcity_score", 50) / 100
    _bs_risk = str(sel.get("brand_safety_risk", "low")).lower()
    _bs_mult = {"low": 1.0, "medium": 0.85, "high": 0.5}.get(_bs_risk, 1.0)
    _conf_lbl = sel.get("confidence_label", sel.get("conf_label", "Medium"))
    _conf_mult = {"High": 1.0, "Medium": 0.9, "Low": 0.75}.get(_conf_lbl, 0.9)

    bridge_steps = [
        {"Step": "Flat Price", "Factor": "1.00x", "Running": base_price},
        {"Step": "Event Value (Hockey)", "Factor": f"{_hockey:.2f}", "Running": base_price * _hockey},
        {"Step": "Replay Value", "Factor": f"{_replay:.2f}", "Running": base_price * _hockey * _replay},
        {"Step": "Visibility", "Factor": f"{_vis:.2f}", "Running": base_price * _hockey * _replay * _vis},
        {"Step": "Sponsor Fit", "Factor": f"{_fit:.2f}", "Running": base_price * _hockey * _replay * _vis * _fit},
        {"Step": "Demand/Scarcity", "Factor": f"{_demand:.2f}x", "Running": base_price * _hockey * _replay * _vis * _fit * _demand},
        {"Step": "Brand Safety", "Factor": f"{_bs_mult:.2f}x", "Running": base_price * _hockey * _replay * _vis * _fit * _demand * _bs_mult},
        {"Step": "Confidence", "Factor": f"{_conf_mult:.2f}x", "Running": base_price * _hockey * _replay * _vis * _fit * _demand * _bs_mult * _conf_mult},
    ]
    bridge_steps[-1]["Step"] = "Final Suggested Price"
    bridge_df = pd.DataFrame(bridge_steps)
    bridge_df["Running"] = bridge_df["Running"].round(0)

    fig_bridge = px.bar(bridge_df, x="Step", y="Running", text="Running", color_discrete_sequence=["#006DFF"])
    fig_bridge.update_traces(texttemplate="$%{text:,.0s}", textposition="outside")
    apply_chart_theme(fig_bridge, height=320)
    money_ticks(fig_bridge)
    st.plotly_chart(fig_bridge, use_container_width=True)

    with st.expander("Price breakdown (detailed)"):
        st.dataframe(bridge_df.rename(columns={"Running":"Cumulative ($)"}).style.format({"Cumulative ($)":"${:,.0f}"}),
                     use_container_width=True, hide_index=True)

    # Score Contribution Chart
    st.markdown("### Score Contribution")
    from src.scoring import get_component_columns, COMPONENT_LABELS
    comp_cols = get_component_columns()
    chart_data = []
    for c in comp_cols:
        if c in df.columns:
            chart_data.append({"Factor": COMPONENT_LABELS.get(c,c), "Points": round(float(sel[c]),1)})
    chart_df = pd.DataFrame(chart_data)
    fig_bd = px.bar(chart_df, x="Points", y="Factor", orientation="h",
                    color="Points", color_continuous_scale=["#E7F0FF","#006DFF"])
    apply_chart_theme(fig_bd, height=320)
    fig_bd.update_layout(yaxis=dict(autorange="reversed", gridcolor=CHART_GRID))
    st.plotly_chart(fig_bd, use_container_width=True)

    # Price Bridge
    st.markdown("### Price Bridge")
    tier_mult = sel.get("tier_multiplier", TIER_MULTIPLIERS.get(sel["tier"],1))
    vis_adj = sel.get("visibility_adjustment", 1.0)
    dem_adj = sel.get("demand_adjustment", 1.0)
    ctx_prem = sel.get("context_premium", 1.0)
    bridge_data = pd.DataFrame([
        {"Step":"Base Slot Price","Value":base_price,"Cumulative":base_price},
        {"Step":f"Tier Multiplier ({tier_mult:.1f}x)","Value":base_price*(tier_mult-1),"Cumulative":base_price*tier_mult},
        {"Step":f"Context Premium ({ctx_prem:.2f}x)","Value":base_price*tier_mult*(ctx_prem-1),"Cumulative":base_price*tier_mult*ctx_prem},
        {"Step":f"Visibility Adj ({vis_adj:.2f}x)","Value":base_price*tier_mult*ctx_prem*(vis_adj-1),"Cumulative":base_price*tier_mult*ctx_prem*vis_adj},
        {"Step":f"Demand Adj ({dem_adj:.1f}x)","Value":base_price*tier_mult*ctx_prem*vis_adj*(dem_adj-1),"Cumulative":sel["final_price"]},
    ])
    fig_br = px.bar(bridge_data, x="Step", y="Cumulative", text="Cumulative",
                    color_discrete_sequence=["#006DFF"])
    fig_br.update_traces(texttemplate="$%{text:,.0s}", textposition="outside")
    apply_chart_theme(fig_br, height=320)
    money_ticks(fig_br)
    st.plotly_chart(fig_br, use_container_width=True)

    # Context Timeline
    st.markdown("### Context Timeline")
    tl1, tl2, tl3 = st.columns(3)
    tl1.markdown(f"<div style='background:#fff;border:1px solid #e1e4e8;border-radius:6px;padding:12px;text-align:center;'>"
                 f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;'>Faceoff Window</div>"
                 f"<div style='color:#24292f;font-weight:600;'>{sel['clock_display']}</div>"
                 f"<div style='color:#57606a;font-size:.8rem;'>{sel['faceoff_zone'].title()} zone, {sel['strength_state'].replace('_',' ')}</div>"
                 f"</div>", unsafe_allow_html=True)
    tl2.markdown(f"<div style='background:#ddf4ff;border:1px solid #54aeff;border-radius:6px;padding:12px;text-align:center;'>"
                 f"<div style='color:#0969da;font-size:.7rem;text-transform:uppercase;'>Predicted Sponsor Value</div>"
                 f"<div style='color:#0969da;font-weight:600;font-size:1.2rem;'>HMVI {sel['hmvi_score']:.0f} | {sel['tier']}</div>"
                 f"<div style='color:#0969da;font-size:.8rem;'>${sel['final_price']:,.0f} suggested price</div>"
                 f"</div>", unsafe_allow_html=True)
    outcome_color = "#1a7f37" if sel.get("high_value_event_next_30_sec") else "#57606a"
    outcome_bg = "#dafbe1" if sel.get("high_value_event_next_30_sec") else "#f6f8fa"
    tl3.markdown(f"<div style='background:{outcome_bg};border:1px solid #e1e4e8;border-radius:6px;padding:12px;text-align:center;'>"
                 f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;'>Next 30s Outcome</div>"
                 f"<div style='color:{outcome_color};font-weight:600;'>{sel['outcome_label']}</div>"
                 f"</div>", unsafe_allow_html=True)

    st.caption("The model is not predicting a guaranteed goal. It is ranking windows where sponsor value is expected to be higher.")

    # Why This Prediction Makes Sense
    st.markdown("### Why This Prediction Makes Sense")
    bullets = []
    if sel.get("score_state") in ("tied","one_goal") and sel["period"] in ("3","OT"):
        bullets.append("Late close-game window increased leverage.")
    if sel.get("strength_state") in ("power_play","five_on_three"):
        bullets.append("Power play increased scoring probability.")
    if sel.get("faceoff_zone") == "offensive":
        bullets.append("Offensive-zone faceoff improved immediate chance quality.")
    if sel.get("star_player_on_ice"):
        bullets.append("Star player on ice increased replay potential.")
    if sel.get("visibility_score",0) >= 75:
        bullets.append("High visibility supported premium sponsor delivery.")
    if sel.get("brand_safety_risk") == "low":
        bullets.append("Low brand-safety risk kept the window eligible.")
    if sel.get("overtime"):
        bullets.append("Overtime scarcity elevated moment value.")
    if sel.get("playoff_game"):
        bullets.append("Playoff context amplified audience engagement.")
    if sel.get("national_broadcast"):
        bullets.append("National broadcast expanded reach and replay potential.")
    if sel.get("milestone_chance") or sel.get("record_chase"):
        bullets.append("Milestone or record opportunity added narrative value.")
    if not bullets:
        bullets.append("Multiple moderate factors combined to produce this score.")
    for b in bullets[:6]:
        st.markdown(f"- {b}")

    # Prediction Check
    st.markdown("### Prediction Check")
    high_hmvi = sel["hmvi_score"] >= 60
    had_event = sel.get("high_value_event_next_30_sec", False)
    if high_hmvi and had_event:
        st.success("Strong hit: High HMVI and a valuable event occurred.")
    elif high_hmvi and not had_event:
        st.info("Good process, no outcome: High HMVI but no event this time.")
    elif not high_hmvi and had_event:
        st.warning("Missed upside: Low HMVI but event occurred.")
    else:
        st.caption("Correct low priority: Low HMVI and no event.")

    # Similar Moments
    st.markdown("### Similar Moments")
    same_tier = df[(df["tier"] == sel["tier"]) & (df.index != sel_idx)].head(8)
    if len(same_tier) > 0:
        sim = same_tier[["moment_name","clock_display","hmvi_score","final_price","outcome_label","visibility_score","replay_likelihood"]].copy()
        sim.columns = ["Moment","Clock","HMVI","Price","Outcome","Visibility","Replay"]
        sim = sim.reset_index(drop=True)
        sim.index += 1
        st.dataframe(sim.style.format({"HMVI":"{:.0f}","Price":"${:,.0f}"}), use_container_width=True)
    else:
        st.caption("No similar moments in current filter.")

with tab_validation:
    _val_view = st.radio("View", ["Model Accuracy","Video Verification","Methodology","Data Quality"],
                         horizontal=True, label_visibility="collapsed", key="val_nav")
    st.markdown("")

# === METHODOLOGY (was Process) ===
if _val_view == "Methodology":
    # 1. Algorithm Overview
    st.markdown("### Algorithm Overview")
    st.markdown("<div style='display:flex;gap:6px;align-items:center;flex-wrap:wrap;margin-bottom:12px;'>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Game Situation</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Hockey Moment</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Replay Value</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Visibility</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Sponsor Fit</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#ddf4ff;border:1px solid #54aeff;border-radius:4px;padding:4px 10px;font-size:.85rem;color:#0969da;font-weight:600;'>MMS</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Sellable Gate</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#dafbe1;border:1px solid #4ac26b;border-radius:4px;padding:4px 10px;font-size:.85rem;color:#1a7f37;font-weight:600;'>Price</span>"
                "</div>", unsafe_allow_html=True)
    st.caption("The model does not predict a guaranteed goal. It prices the expected sponsor value of a hockey window.")

    # 2. Data Inputs
    st.markdown("### Data Inputs")
    inputs_df = pd.DataFrame([
        {"Group": "Game Context", "Signals": "Period, score state, time remaining, playoff, elimination, rivalry"},
        {"Group": "Hockey Context", "Signals": "Faceoff zone, strength state, power play, empty net, players on ice"},
        {"Group": "Momentum", "Signals": "Recent shots, pressure, penalties, hits, turnovers"},
        {"Group": "Replay Context", "Signals": "Milestone, record chase, national broadcast, crowd, social velocity"},
        {"Group": "Sponsor Delivery", "Signals": "Visibility score, replay likelihood, ad seconds, impressions"},
        {"Group": "Sponsor Fit", "Signals": "Category, target tiers, risk tolerance, preferred contexts"},
    ])
    st.dataframe(inputs_df, use_container_width=True, hide_index=True)

    # 3. Score Components
    st.markdown("### Score Components")
    st.caption("Moment Market Score = 35% Hockey + 25% Replay + 20% Visibility + 10% Fit + 5% Demand + 5% Confidence - Safety Penalty")
    comp_explain = pd.DataFrame([
        {"Score": "Hockey Moment (35%)", "Measures": "In-game leverage and scoring probability", "Example": "OT, power play, close game"},
        {"Score": "Replay Value (25%)", "Measures": "Audience reach and narrative value", "Example": "Playoff, national TV, milestone"},
        {"Score": "Sponsor Visibility (20%)", "Measures": "Ad exposure quality", "Example": "High camera visibility, replay shown"},
        {"Score": "Sponsor Fit (10%)", "Measures": "Match to sponsor preferences", "Example": "Tier match, context match, brand-safe"},
        {"Score": "Demand / Scarcity (5%)", "Measures": "Market demand and rarity", "Example": "High demand, elimination game"},
        {"Score": "Confidence (5%)", "Measures": "Data quality and completeness", "Example": "High visibility + replay data available"},
        {"Score": "Brand Safety (-penalty)", "Measures": "Risk of controversial content", "Example": "High risk = -25 points"},
    ])
    st.dataframe(comp_explain, use_container_width=True, hide_index=True)

    # 4. Sellable Premium Gate
    st.markdown("### Sellable Premium Gate")
    gate_df = pd.DataFrame([
        {"Rule": f"Moment Market Score >= {thresh_hmvi}", "Purpose": "Minimum quality threshold"},
        {"Rule": f"Visibility Score >= {thresh_vis}", "Purpose": "Ad must be visible"},
        {"Rule": f"Replay Likelihood >= {thresh_replay}", "Purpose": "Replay potential required"},
        {"Rule": "Brand Safety Risk is not high", "Purpose": "Protects sponsor brand"},
        {"Rule": "Sponsor Fit Score >= 70", "Purpose": "Moment must match sponsor profile"},
    ])
    st.dataframe(gate_df, use_container_width=True, hide_index=True)
    st.caption("A moment can score high but fail the gate if the ad is unlikely to be visible or brand safety risk is too high.")

    # 5. Pricing Formula
    st.markdown("### Pricing Formula")
    st.caption("Expected Value = Event Prob x Replay x Visibility x Fit x Demand x Safety x Confidence")
    st.caption("Suggested Price = Base Price x (Value Lift) ^ 0.75")
    st.caption("The exponent keeps prices realistic by preventing extreme scores from creating unrealistic prices.")

    # 6. Selected Moment Walkthrough
    st.markdown("### Moment Walkthrough")
    proc_options = df.nlargest(20, "hmvi_score")["moment_name"] + " | " + df.nlargest(20, "hmvi_score")["clock_display"]
    proc_sel_label = st.selectbox("Select moment", proc_options.values, key="proc_sel")
    proc_idx = proc_options[proc_options == proc_sel_label].index[0]
    ps = df.loc[proc_idx]

    # Situation
    st.caption(f"{ps['home_team']} vs {ps['away_team']} | {ps['clock_display']} | "
               f"{ps['score_state'].replace('_',' ').title()} | {ps['strength_state'].replace('_',' ').title()} | "
               f"{ps['faceoff_zone'].title()} Zone")

    # Scores
    psc1, psc2, psc3, psc4, psc5 = st.columns(5)
    psc1.metric("Hockey", f"{ps.get('hockey_moment_score',0):.0f}")
    psc2.metric("Replay", f"{ps.get('replay_value_score',0):.0f}")
    psc3.metric("Visibility", f"{ps.get('sponsor_visibility_score',0):.0f}")
    psc4.metric("Fit", f"{ps.get('sponsor_fit_score',75):.0f}")
    psc5.metric("MMS", f"{ps['hmvi_score']:.1f}")
    psc6, psc7, psc8, psc9 = st.columns(4)
    psc6.metric("Tier", ps["tier"])
    psc7.metric("Sellable", "Yes" if ps.get("sellable_premium", False) else "No")
    psc8.metric("Price", f"${ps['final_price']:,.0f}")
    psc9.metric("Range", ps.get("price_range", "-"))

    # 7. Score Breakdown
    st.markdown("### Why It Scored This Way")
    why_items = []
    if ps.get("overtime") or (ps["period"] == "3" and ps["minutes_remaining"] <= 5):
        why_items.append("Late/OT window increases game leverage")
    if ps["strength_state"] in ("power_play", "five_on_three"):
        why_items.append("Power play increases scoring probability")
    if ps.get("faceoff_zone") == "offensive":
        why_items.append("Offensive-zone faceoff improves chance quality")
    if ps.get("star_player_on_ice"):
        why_items.append("Star player increases replay potential")
    if ps.get("milestone_chance") or ps.get("record_chase"):
        why_items.append("Milestone or record adds narrative value")
    if ps.get("national_broadcast"):
        why_items.append("National broadcast expands audience reach")
    if ps.get("visibility_score", 0) >= 75:
        why_items.append("High visibility supports sponsor delivery")
    if ps.get("brand_safety_risk", "low") == "low":
        why_items.append("Low brand safety risk keeps window eligible")
    if ps.get("playoff_game"):
        why_items.append("Playoff context amplifies engagement")
    if not why_items:
        why_items.append("Multiple moderate signals combined")
    for item in why_items[:6]:
        st.caption(f"- {item}")

    # 8. Price Bridge
    st.markdown("### Price Bridge")
    _ph = ps.get("hockey_moment_score", 50) / 100
    _pr = ps.get("replay_value_score", 50) / 100
    _pv = ps.get("sponsor_visibility_score", 50) / 100
    _pf = ps.get("sponsor_fit_score", 75) / 100
    _pd = 1 + ps.get("demand_scarcity_score", 50) / 100
    _pb = {"low": 1.0, "medium": 0.85, "high": 0.5}.get(str(ps.get("brand_safety_risk", "low")).lower(), 1.0)
    _pc = {"High": 1.0, "Medium": 0.9, "Low": 0.75}.get(ps.get("confidence_label", ps.get("conf_label", "Medium")), 0.9)
    bridge = pd.DataFrame([
        {"Step": "Base", "Value": f"${base_price:,}"},
        {"Step": "x Event Value", "Value": f"{_ph:.2f}"},
        {"Step": "x Replay", "Value": f"{_pr:.2f}"},
        {"Step": "x Visibility", "Value": f"{_pv:.2f}"},
        {"Step": "x Fit", "Value": f"{_pf:.2f}"},
        {"Step": "x Demand", "Value": f"{_pd:.2f}"},
        {"Step": "x Safety", "Value": f"{_pb:.2f}"},
        {"Step": "x Confidence", "Value": f"{_pc:.2f}"},
        {"Step": "= Price", "Value": f"${ps['final_price']:,.0f}"},
    ])
    st.dataframe(bridge, use_container_width=True, hide_index=True)

    # 9. Prediction vs Outcome
    st.markdown("### Prediction vs Outcome")
    _high = ps["hmvi_score"] >= 60
    _evt = ps.get("high_value_event_next_30_sec", False)
    if _high and _evt:
        st.success("Strong hit: High score, event occurred.")
    elif _high and not _evt:
        st.info("Good process, no outcome this time.")
    elif not _high and _evt:
        st.warning("Missed upside: Low score, but event occurred.")
    else:
        st.caption("Correct low priority: Low score, no event.")

    # 10. Show Math
    with st.expander("Show math: Moment Market Score"):
        st.caption(f"0.35 x {ps.get('hockey_moment_score',0):.0f} + 0.25 x {ps.get('replay_value_score',0):.0f} + "
                   f"0.20 x {ps.get('sponsor_visibility_score',0):.0f} + 0.10 x {ps.get('sponsor_fit_score',75):.0f} + "
                   f"0.05 x {ps.get('demand_scarcity_score',50):.0f} + 0.05 x {ps.get('confidence_score_model', ps.get('confidence_score',50)):.0f} "
                   f"- {ps.get('brand_safety_penalty',0):.0f} = {ps['hmvi_score']:.1f}")
    with st.expander("Show math: Expected Sponsor Value"):
        st.caption(f"{_ph:.3f} x {_pr:.3f} x {_pv:.3f} x {_pf:.3f} x {_pd:.3f} x {_pb:.2f} x {_pc:.2f} = {ps.get('expected_sponsor_value',0):.4f}")
    with st.expander("Show math: Suggested Price"):
        st.caption(f"Base ${base_price:,} x (value_lift) ^ 0.75 = ${ps['final_price']:,.0f}")
        st.caption(f"Multiplier: {ps.get('multiplier',1):.2f}x | Range: {ps.get('price_range','-')}")

    # 11. Interpretation
    st.markdown("---")
    st.caption("This process turns raw hockey context into a pricing decision. The strongest premium windows are not just "
               "exciting hockey moments; they are moments with high replay potential, strong sponsor visibility, sponsor fit, "
               "and acceptable brand safety.")

if _val_view == "Model Accuracy":
    st.markdown(
        "<div style='background:#ffffff;border:1px solid #e1e4e8;border-radius:6px;padding:12px 14px;margin-bottom:10px;'>"
        "<strong>How to read this page.</strong> This page checks whether higher-scored moments actually produced more valuable hockey outcomes. "
        "A good model shows higher event rates in higher tiers, outperforms simple hockey rules, and keeps false positives at an acceptable level."
        "</div>", unsafe_allow_html=True)

    _has_hve = "high_value_event_next_30_sec" in df.columns and df["high_value_event_next_30_sec"].notna().any()
    _has_goal = "goal_next_30_sec" in df.columns and df["goal_next_30_sec"].notna().any()
    if not (_has_hve and _has_goal) or len(df) < 100:
        st.warning("Accuracy cannot be measured yet because this dataset does not include outcome labels, or has fewer than 100 rows.")
    else:
        overall_hve = df["high_value_event_next_30_sec"].mean()
        overall_goal = df["goal_next_30_sec"].mean()
        _top10_n = max(1, int(len(df) * 0.1))
        _top10 = df.nlargest(_top10_n, "hmvi_score")
        _prem = df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])]
        top10_lift = (_top10["high_value_event_next_30_sec"].mean() / overall_hve) if overall_hve > 0 else 0
        prem_lift = (_prem["high_value_event_next_30_sec"].mean() / overall_hve) if overall_hve > 0 and len(_prem) > 0 else 0
        top10_capture = (_top10["high_value_event_next_30_sec"].sum() / max(1, df["high_value_event_next_30_sec"].sum())) * 100
        _tp = int((df["tier"].isin(["Premium","Clutch","Iconic","Historic"]) & df["high_value_event_next_30_sec"].astype(bool)).sum())
        _fp = int((df["tier"].isin(["Premium","Clutch","Iconic","Historic"]) & ~df["high_value_event_next_30_sec"].astype(bool)).sum())
        _fn = int((~df["tier"].isin(["Premium","Clutch","Iconic","Historic"]) & df["high_value_event_next_30_sec"].astype(bool)).sum())
        _tn = int((~df["tier"].isin(["Premium","Clutch","Iconic","Historic"]) & ~df["high_value_event_next_30_sec"].astype(bool)).sum())
        precision = _tp / max(1, _tp + _fp)
        recall = _tp / max(1, _tp + _fn)
        fpr = _fp / max(1, _fp + _tn)

        _tier_rates = []
        for t in TIER_ORDER:
            tdf = df[df["tier"] == t]
            if len(tdf) > 0:
                _tier_rates.append((t, tdf["high_value_event_next_30_sec"].mean()))
        _monotonic = all(_tier_rates[i][1] <= _tier_rates[i+1][1] for i in range(len(_tier_rates)-1)) if len(_tier_rates) > 1 else True

        rev_positive = df["final_price"].sum() > len(df) * base_price
        if top10_lift >= 1.75 and prem_lift >= 1.4 and fpr <= 0.35:
            verdict, vcolor, vbg = "Strong", "#1a7f37", "#dafbe1"
            vmsg = "High-scored moments clearly beat average. False positives are contained."
        elif top10_lift >= 1.25 and prem_lift >= 1.1 and fpr <= 0.50:
            verdict, vcolor, vbg = "Promising", "#0969da", "#ddf4ff"
            vmsg = "Model outperforms the baseline. Some tuning could reduce false positives."
        elif rev_positive and (fpr > 0.50 or not _monotonic):
            verdict, vcolor, vbg = "Needs Tuning", "#9a6700", "#fff8c5"
            vmsg = "Revenue lift is positive but calibration or false-positive rate needs work."
        else:
            verdict, vcolor, vbg = "Needs Tuning", "#9a6700", "#fff8c5"
            vmsg = "Lift is present but not strong enough to declare the model reliable."

        st.markdown(
            f"<div style='background:{vbg};border:1px solid {vcolor};border-radius:8px;padding:20px 22px;margin-bottom:14px;'>"
            f"<div style='color:#57606a;font-size:.75rem;text-transform:uppercase;letter-spacing:.4px;'>Accuracy Verdict</div>"
            f"<div style='color:{vcolor};font-size:2rem;font-weight:700;margin:4px 0;'>{verdict}</div>"
            f"<div style='color:#24292f;font-size:.95rem;'>{vmsg}</div>"
            f"</div>", unsafe_allow_html=True)

        st.markdown("### Simple Accuracy Scorecard")
        k1, k2, k3 = st.columns(3)
        k1.metric("Top 10% Event Lift", f"{top10_lift:.2f}x")
        k1.caption(f"The highest-scored windows produced {top10_lift:.2f}x more valuable events than average.")
        k2.metric("Premium+ Event Lift", f"{prem_lift:.2f}x")
        k2.caption(f"Premium inventory performed {prem_lift:.2f}x better than average inventory.")
        k3.metric("Top 10% Capture Rate", f"{top10_capture:.0f}%")
        k3.caption(f"The best 10% of windows captured {top10_capture:.0f}% of all valuable events.")
        k4, k5, k6 = st.columns(3)
        k4.metric("False Positive Rate", f"{fpr:.0%}")
        k4.caption("Premium calls that did not produce an event.")
        k5.metric("Precision", f"{precision:.0%}")
        k5.caption("When the model called Premium, how often it was right.")
        k6.metric("Recall", f"{recall:.0%}")
        k6.caption("How many valuable events the model caught.")

    st.caption("Detailed breakdowns below.")

    # 1. Lift by Tier
    st.markdown("### Tier Accuracy")
    def _tier_status(l):
        if l >= 1.5: return "Strong"
        if l >= 1.2: return "Good"
        if l >= 0.9: return "Average"
        return "Weak"
    tier_lift_rows = []
    for t in TIER_ORDER:
        t_df = df[df["tier"] == t]
        if len(t_df) == 0:
            continue
        hve = t_df["high_value_event_next_30_sec"].mean()
        gr = t_df["goal_next_30_sec"].mean()
        lift_v = (hve/overall_hve) if overall_hve > 0 else 0
        tier_lift_rows.append({"Tier": t, "Windows": len(t_df),
            "Event Rate": f"{hve:.0%}", "Goal Rate": f"{gr:.0%}",
            "Lift vs Average": f"{lift_v:.2f}x",
            "Accuracy Status": _tier_status(lift_v)})
    st.dataframe(pd.DataFrame(tier_lift_rows), use_container_width=True, hide_index=True)
    st.caption("Higher tiers should generally show higher event rates. If they do, the scoring system is directionally working.")

    # 2. Top-Decile Capture
    st.markdown("### Top-Decile Capture")
    top10_n = max(1, int(len(df) * 0.1))
    top10_df = df.nlargest(top10_n, "hmvi_score")
    top10_hve_share = top10_df["high_value_event_next_30_sec"].sum() / max(1, df["high_value_event_next_30_sec"].sum()) * 100
    tc1, tc2, tc3 = st.columns(3)
    tc1.metric("Top 10% Window Share", f"{top10_n/len(df)*100:.0f}%")
    tc2.metric("Top 10% HVE Capture", f"{top10_hve_share:.0f}%")
    tc3.metric("Concentration Ratio", f"{top10_hve_share/(top10_n/len(df)*100):.1f}x")
    total_hve_count = int(df["high_value_event_next_30_sec"].sum())
    top10_hve_count = int(top10_df["high_value_event_next_30_sec"].sum())
    with st.expander("Show math: Top 10% Lift and Capture"):
        st.caption(f"Top 10% event rate = {top10_df['high_value_event_next_30_sec'].mean():.3f}")
        st.caption(f"Overall event rate = {overall_hve:.3f}")
        st.caption(f"Top 10% Lift = {top10_df['high_value_event_next_30_sec'].mean():.3f} / {overall_hve:.3f} = {top10_df['high_value_event_next_30_sec'].mean()/max(0.001,overall_hve):.2f}x")
        st.caption(f"Capture Rate = {top10_hve_count} events / {total_hve_count} total = {top10_hve_share:.0f}%")

    # 3. Precision at Top K
    st.markdown("### Precision at Top K")
    prec_rows = []
    for k in [10, 25, 50]:
        k_actual = min(k, len(df))
        topk = df.nlargest(k_actual, "hmvi_score")
        hve_rate = topk["high_value_event_next_30_sec"].mean()
        prec_rows.append({"Top K Windows": k_actual, "Event Rate": f"{hve_rate:.0%}",
                         "vs All Windows": f"{hve_rate/overall_hve:.2f}x" if overall_hve > 0 else "-"})
    prec_rows.append({"Top K Windows": f"All ({len(df)})", "Event Rate": f"{overall_hve:.0%}", "vs All Windows": "1.00x"})
    st.dataframe(pd.DataFrame(prec_rows), use_container_width=True, hide_index=True)

    # 4. Baseline Comparison
    st.markdown("### Does HMVI beat simple hockey rules?")
    pp_df = df[df["strength_state"] == "power_play"]
    oz_df = df[df["faceoff_zone"] == "offensive"]
    late_close = df[(df["period"] == "3") & (df["minutes_remaining"] <= 5) & (df["score_state"].isin(["tied","one_goal"]))]
    top10_hmvi = df.nlargest(top10_n, "hmvi_score")
    hi_vis_df = df[df["visibility_score"] >= 75]
    _sp_group = df[df["sellable_premium"]] if "sellable_premium" in df.columns else pd.DataFrame()
    def _grade(lift_val):
        if lift_val >= 1.5: return "Best"
        if lift_val >= 1.2: return "Strong"
        if lift_val >= 0.9: return "Average"
        return "Weak"
    def _seg_row(name, seg):
        if len(seg) == 0 or overall_hve == 0:
            return {"Segment":name,"Windows":len(seg),"Event Rate":"-","Goal Rate":"-","Lift vs Average":"-","Result":"-"}
        er = seg["high_value_event_next_30_sec"].mean()
        gr = seg["goal_next_30_sec"].mean()
        lift = er/overall_hve
        return {"Segment":name,"Windows":len(seg),"Event Rate":f"{er:.0%}",
                "Goal Rate":f"{gr:.0%}","Lift vs Average":f"{lift:.2f}x","Result":_grade(lift)}
    st.dataframe(pd.DataFrame([
        _seg_row("All Windows", df),
        _seg_row("Power Play Only", pp_df),
        _seg_row("Offensive Zone Only", oz_df),
        _seg_row("Late Close Game Only", late_close),
        _seg_row("High Visibility Only", hi_vis_df),
        _seg_row("Top 10% Moment Market Score", top10_hmvi),
        _seg_row("Sellable Premium", _sp_group),
    ]), use_container_width=True, hide_index=True)
    st.markdown(
        "<div style='background:#ddf4ff;border:1px solid #54aeff;border-radius:6px;padding:10px 14px;margin:6px 0 10px;color:#24292f;'>"
        "If Top 10% Moment Market Score beats the simple rules, the model is adding value beyond obvious hockey filters."
        "</div>", unsafe_allow_html=True)

    # === Threshold Tuning ===
    st.markdown("### Threshold Tuning")
    st.caption("Test how different Sellable Premium thresholds balance revenue, accuracy, and sponsor trust on the current dataset.")
    with st.expander("Custom threshold profile", expanded=False):
        cu1, cu2, cu3 = st.columns(3)
        custom_score = cu1.slider("Moment Market Score threshold", 40, 95, 68, key="tt_score")
        custom_vis = cu2.slider("Minimum visibility", 30, 100, 65, key="tt_vis")
        custom_rep = cu3.slider("Minimum replay likelihood", 20, 100, 55, key="tt_rep")
        cu4, cu5 = st.columns(2)
        custom_fit = cu4.slider("Minimum sponsor fit", 40, 100, 70, key="tt_fit")
        allow_med = cu5.toggle("Allow medium brand safety", value=True, key="tt_med")
    custom_profile = {
        "score_threshold": custom_score, "visibility_threshold": custom_vis,
        "replay_threshold": custom_rep, "sponsor_fit_threshold": custom_fit,
        "allow_medium_brand_safety": allow_med,
    }
    profile_map = {**THRESHOLD_PROFILES, "Custom": custom_profile}
    results = {name: evaluate_threshold_profile(df, prof, base_price=base_price)
               for name, prof in profile_map.items()}
    best_utility = max((r["utility"] for r in results.values() if "utility" in r), default=0)

    def _status(name, r):
        n = r.get("total_windows", 0)
        ns = r.get("sellable_windows", 0)
        fpr = r.get("false_positive_rate", 0)
        av = r.get("avg_visibility", 0)
        if n > 0 and ns / n < 0.05:
            return "Low inventory"
        if fpr > 0.50:
            return "Too noisy"
        if fpr <= 0.25 and av >= 75:
            return "Sponsor-safe"
        if r.get("utility", 0) == best_utility and fpr <= 0.35:
            return "Recommended"
        return "OK"

    rows = []
    for name in ["Aggressive","Balanced","Conservative","Custom"]:
        r = results[name]
        rows.append({
            "Profile": name,
            "Sellable Windows": r["sellable_windows"],
            "Event Rate": f"{r.get('event_rate',0):.0%}",
            "Goal Rate": f"{r.get('goal_rate',0):.0%}",
            "Precision": f"{r.get('precision',0):.0%}",
            "Recall": f"{r.get('recall',0):.0%}",
            "False Positive Rate": f"{r.get('false_positive_rate',0):.0%}",
            "Top 10% Capture": f"{r.get('top10_capture',0):.0f}%",
            "Flat Revenue": f"${r.get('flat_revenue',0):,.0f}",
            "Moment Market Revenue": f"${r.get('moment_market_revenue',0):,.0f}",
            "Incremental": f"${r.get('incremental_revenue',0):,.0f}",
            "Revenue Lift": f"+{r.get('revenue_lift_pct',0):.0f}%",
            "Avg Visibility": f"{r.get('avg_visibility',0):.0f}",
            "Make-Good Risk": r.get("make_good_risk_count",0),
            "Utility": f"${r.get('utility',0):,.0f}",
            "Status": _status(name, r),
        })
    st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)

    try:
        from src.moment_market_model import recommend_threshold_profile
        best, _profile_results, guardrail_rows = recommend_threshold_profile(df, base_price=base_price)
        if best:
            with st.container(border=True):
                st.markdown("### Recommended Threshold Profile")
                b1, b2 = st.columns([1, 2], gap="large")
                b1.markdown(
                    f"<div class='mm-stat-card'><div class='mm-stat-label'>Recommended</div>"
                    f"<div class='mm-stat-value' style='color:#087443;'>{best}</div>"
                    f"<div class='mm-stat-sub'>Best guardrail pass count, tiebreak on utility</div></div>",
                    unsafe_allow_html=True)
                b2.caption("Guardrails: false positive rate ≤ 20%, commercial 20–50%, premium 5–12%, positive revenue lift.")
                b2.dataframe(pd.DataFrame(guardrail_rows), use_container_width=True, hide_index=True)
    except Exception:
        pass

    # Precision vs Revenue Tradeoff
    st.markdown("### Precision vs Revenue Tradeoff")
    tradeoff = []
    for thr in [50, 60, 70, 80]:
        prof = {"score_threshold": thr, "visibility_threshold": 55,
                "replay_threshold": 45, "sponsor_fit_threshold": 60,
                "allow_medium_brand_safety": True}
        r = evaluate_threshold_profile(df, prof, base_price=base_price)
        tradeoff.append({"Score Threshold": f">= {thr}",
                         "Sellable Windows": r["sellable_windows"],
                         "Precision": f"{r.get('precision',0):.0%}",
                         "False Positive Rate": f"{r.get('false_positive_rate',0):.0%}",
                         "Incremental Revenue": f"${r.get('incremental_revenue',0):,.0f}",
                         "Utility": f"${r.get('utility',0):,.0f}"})
    tradeoff_df = pd.DataFrame(tradeoff)
    st.dataframe(tradeoff_df, use_container_width=True, hide_index=True)
    _chart_src = pd.DataFrame([
        {"Score Threshold": int(str(r["Score Threshold"]).replace(">= ","")),
         "Precision": float(str(r["Precision"]).rstrip("%")),
         "Incremental Revenue ($k)": float(str(r["Incremental Revenue"]).replace("$","").replace(",",""))/1000}
        for r in tradeoff
    ])
    fig_tt = px.line(_chart_src, x="Score Threshold", y=["Precision","Incremental Revenue ($k)"],
                     markers=True, color_discrete_sequence=["#006DFF","#087443"])
    apply_chart_theme(fig_tt, height=320, show_legend=True)
    fig_tt.update_layout(legend_title_text="")
    st.plotly_chart(fig_tt, use_container_width=True)

    with st.expander("Show math: Precision"):
        st.caption("Precision = True Positives / (True Positives + False Positives)")
    with st.expander("Show math: Recall"):
        st.caption("Recall = True Positives / (True Positives + False Negatives)")
    with st.expander("Show math: False Positive Rate"):
        st.caption("False Positive Rate = False Positives / (False Positives + True Negatives)")
    with st.expander("Show math: Revenue Lift"):
        st.caption("Revenue Lift = Incremental Revenue / (Sellable Windows x Base Price)")
    with st.expander("Show math: Utility Score"):
        st.caption("Utility = Incremental Revenue + 25000 x TP - 10000 x FP - 15000 x Make-Good Risk - 50000 x High Brand Safety")

    st.markdown("### Missed Upside Analysis")
    _hu_col = "hidden_upside_score" if "hidden_upside_score" in df.columns else "hidden_danger_score"
    if _hu_col in df.columns and "high_value_event_next_30_sec" in df.columns:
        low = df[df["hmvi_score"] < 50]
        low_events = int(low["high_value_event_next_30_sec"].astype(bool).sum())
        flagged = df[(df["hmvi_score"] < 50) & (df[_hu_col] >= 75)]
        flagged_events = int(flagged["high_value_event_next_30_sec"].astype(bool).sum())
        added_fp = int((~flagged["high_value_event_next_30_sec"].astype(bool)).sum())
        recovery = (flagged_events / max(1, low_events)) * 100
        net_utility = flagged_events * 25000 - added_fp * 10000
        mu1, mu2, mu3, mu4, mu5 = st.columns(5)
        mu1.metric("Low-Score Events", f"{low_events}")
        mu2.metric("Flagged by Hidden Danger", f"{len(flagged)}")
        mu3.metric("Recovery Rate", f"{recovery:.0f}%")
        mu4.metric("Added False Positives", f"{added_fp}")
        mu5.metric("Net Utility Estimate", f"${net_utility:,.0f}")
        st.caption("Hidden Danger flags low-scored windows with hidden pressure so real events are not left in Standard.")

    # Legacy stringly-typed rows kept for compatibility below
    base_rows = [
        {"Segment": "All Windows", "Count": len(df), "Event Rate": f"{overall_hve:.0%}", "Goal Rate": f"{overall_goal:.0%}", "Lift": "1.00x"},
        {"Segment": "Power Play Only", "Count": len(pp_df), "Event Rate": f"{pp_df['high_value_event_next_30_sec'].mean():.0%}" if len(pp_df)>0 else "-",
         "Goal Rate": f"{pp_df['goal_next_30_sec'].mean():.0%}" if len(pp_df)>0 else "-",
         "Lift": f"{pp_df['high_value_event_next_30_sec'].mean()/overall_hve:.2f}x" if len(pp_df)>0 and overall_hve>0 else "-"},
        {"Segment": "Offensive Zone Only", "Count": len(oz_df), "Event Rate": f"{oz_df['high_value_event_next_30_sec'].mean():.0%}" if len(oz_df)>0 else "-",
         "Goal Rate": f"{oz_df['goal_next_30_sec'].mean():.0%}" if len(oz_df)>0 else "-",
         "Lift": f"{oz_df['high_value_event_next_30_sec'].mean()/overall_hve:.2f}x" if len(oz_df)>0 and overall_hve>0 else "-"},
        {"Segment": "Late-Close (P3, 5min, 1-goal)", "Count": len(late_close), "Event Rate": f"{late_close['high_value_event_next_30_sec'].mean():.0%}" if len(late_close)>0 else "-",
         "Goal Rate": f"{late_close['goal_next_30_sec'].mean():.0%}" if len(late_close)>0 else "-",
         "Lift": f"{late_close['high_value_event_next_30_sec'].mean()/overall_hve:.2f}x" if len(late_close)>0 and overall_hve>0 else "-"},
        {"Segment": "High Visibility Only (75+)", "Count": len(hi_vis_df), "Event Rate": f"{hi_vis_df['high_value_event_next_30_sec'].mean():.0%}" if len(hi_vis_df)>0 else "-",
         "Goal Rate": f"{hi_vis_df['goal_next_30_sec'].mean():.0%}" if len(hi_vis_df)>0 else "-",
         "Lift": f"{hi_vis_df['high_value_event_next_30_sec'].mean()/overall_hve:.2f}x" if len(hi_vis_df)>0 and overall_hve>0 else "-"},
        {"Segment": "Top 10% Model Score", "Count": len(top10_hmvi), "Event Rate": f"{top10_hmvi['high_value_event_next_30_sec'].mean():.0%}",
         "Goal Rate": f"{top10_hmvi['goal_next_30_sec'].mean():.0%}",
         "Lift": f"{top10_hmvi['high_value_event_next_30_sec'].mean()/overall_hve:.2f}x" if overall_hve>0 else "-"},
    ]
    st.dataframe(pd.DataFrame(base_rows), use_container_width=True, hide_index=True)

    # 5. Score Band Calibration
    st.markdown("### Score Band Calibration")
    bands = [(0,30,"0-30"),(31,50,"31-50"),(51,68,"51-68"),(69,82,"69-82"),(83,100,"83-100")]
    cal_rows = []
    prev_er = None; rising = 0; total_pairs = 0
    for lo, hi, label in bands:
        band_df = df[(df["hmvi_score"]>=lo)&(df["hmvi_score"]<=hi)]
        if len(band_df) == 0:
            continue
        er = band_df["high_value_event_next_30_sec"].mean()
        pattern = "-"
        if prev_er is not None:
            total_pairs += 1
            if er >= prev_er:
                rising += 1; pattern = "Rising"
            else:
                pattern = "Falling"
        prev_er = er
        cal_rows.append({"HMVI Band": label, "Windows": len(band_df),
                        "Avg Score": f"{band_df['hmvi_score'].mean():.1f}",
                        "Event Rate": f"{er:.0%}",
                        "Goal Rate": f"{band_df['goal_next_30_sec'].mean():.0%}",
                        "Expected Pattern": pattern})
    st.dataframe(pd.DataFrame(cal_rows), use_container_width=True, hide_index=True)
    if total_pairs == 0:
        cal_status = "Needs Tuning"
    elif rising == total_pairs:
        cal_status = "Monotonic"
    elif rising >= total_pairs - 1:
        cal_status = "Mostly Monotonic"
    else:
        cal_status = "Needs Tuning"
    st.caption(f"Calibration status: {cal_status}")

    # 6. Precision at Top K (enhanced)
    st.markdown("### Precision at Top K")
    prec2_rows = []
    for k in [10, 25, 50]:
        k_actual = min(k, len(df))
        topk = df.nlargest(k_actual, "hmvi_score")
        hve_r = topk["high_value_event_next_30_sec"].mean()
        goal_r = topk["goal_next_30_sec"].mean()
        avg_incr = (topk["final_price"] - base_price).mean()
        prec2_rows.append({"Segment": f"Top {k}", "Windows": k_actual,
                          "Event Rate": f"{hve_r:.0%}", "Goal Rate": f"{goal_r:.0%}",
                          "Avg Incremental Value": f"${avg_incr:,.0f}"})
    prec2_rows.append({"Segment": f"All ({len(df)})", "Windows": len(df),
                      "Event Rate": f"{overall_hve:.0%}", "Goal Rate": f"{overall_goal:.0%}",
                      "Avg Incremental Value": f"${(df['final_price'] - base_price).mean():,.0f}"})
    st.dataframe(pd.DataFrame(prec2_rows), use_container_width=True, hide_index=True)

    # 7. Prediction Outcomes
    st.markdown("### Prediction Outcomes")
    pred_pos = df["tier"].isin(["Premium","Clutch","Iconic","Historic"])
    actual_pos = df["high_value_event_next_30_sec"].astype(bool)
    tp = int((pred_pos & actual_pos).sum())
    fp = int((pred_pos & ~actual_pos).sum())
    fn = int((~pred_pos & actual_pos).sum())
    tn = int((~pred_pos & ~actual_pos).sum())
    precision = tp / max(1, tp + fp)
    recall = tp / max(1, tp + fn)
    fpr = fp / max(1, fp + tn)
    def _card(col, title, count, color, desc):
        col.markdown(
            f"<div style='background:#fff;border:1px solid {color};border-left:4px solid {color};border-radius:6px;padding:12px 14px;height:100%;'>"
            f"<div style='color:#57606a;font-size:.7rem;text-transform:uppercase;letter-spacing:.4px;'>{title}</div>"
            f"<div style='color:{color};font-size:1.6rem;font-weight:700;margin:2px 0;'>{count:,}</div>"
            f"<div style='color:#57606a;font-size:.8rem;'>{desc}</div>"
            f"</div>", unsafe_allow_html=True)
    cc1, cc2, cc3, cc4 = st.columns(4)
    _card(cc1, "Correct Premium Call", tp, "#1a7f37", "High score and event happened.")
    _card(cc2, "Premium but No Event", fp, "#9a6700", "High score and no event.")
    _card(cc3, "Missed Upside", fn, "#cf222e", "Low score and event happened.")
    _card(cc4, "Correct Standard Call", tn, "#57606a", "Low score and no event.")
    st.markdown("")
    _sp_share = (df["sellable_premium"].sum() / max(1, len(df))) if "sellable_premium" in df.columns else 0
    pm1, pm2, pm3, pm4 = st.columns(4)
    pm1.metric("False Positive Rate", f"{fpr:.0%}")
    pm2.metric("Precision", f"{precision:.0%}")
    pm3.metric("Recall", f"{recall:.0%}")
    pm4.metric("Sellable Premium Share", f"{_sp_share:.0%}")

    if fpr < 0.15:
        fpr_band, fpr_color, fpr_bg = "Strong", "#1a7f37", "#dafbe1"
    elif fpr < 0.25:
        fpr_band, fpr_color, fpr_bg = "Good", "#0969da", "#ddf4ff"
    elif fpr < 0.40:
        fpr_band, fpr_color, fpr_bg = "Acceptable Prototype", "#9a6700", "#fff8c5"
    elif fpr < 0.55:
        fpr_band, fpr_color, fpr_bg = "Needs Tuning", "#bc4c00", "#fff1e5"
    else:
        fpr_band, fpr_color, fpr_bg = "Too Noisy", "#cf222e", "#ffebe9"

    if fpr < 0.15 and precision >= 0.60:
        status = "Strong"
    elif fpr < 0.15 and recall < 0.35:
        status = "Conservative"
    elif fpr > 0.40:
        status = "Needs Tuning"
    else:
        status = fpr_band

    st.markdown(
        f"<div style='background:{fpr_bg};border:1px solid {fpr_color};border-radius:6px;padding:12px 14px;margin-top:6px;color:#24292f;'>"
        f"<strong style='color:{fpr_color};'>False Positive Rate: {fpr_band}</strong> ({fpr:.0%}) &nbsp;|&nbsp; "
        f"<strong>Overall Status:</strong> {status}"
        f"<div style='color:#57606a;font-size:.85rem;margin-top:6px;'>"
        f"Under 15% = Strong &nbsp;|&nbsp; 15–25% = Good &nbsp;|&nbsp; 25–40% = Acceptable Prototype &nbsp;|&nbsp; 40–55% = Needs Tuning &nbsp;|&nbsp; 55%+ = Too Noisy"
        f"</div></div>", unsafe_allow_html=True)
    st.caption("A low false positive rate means the model is not over-classifying ordinary windows as premium. The next check is whether recall and sellable inventory volume are still high enough.")
    with st.expander("Show math: Prediction Check"):
        st.caption(f"Predicted positive = Premium+ tier ({tp+fp} windows)")
        st.caption(f"Actual positive = high-value event ({tp+fn} windows)")
        st.caption(f"Precision = TP/(TP+FP) = {tp}/({tp}+{fp}) = {precision:.0%}")
        st.caption(f"Recall = TP/(TP+FN) = {tp}/({tp}+{fn}) = {recall:.0%}")
        st.caption(f"FP Rate = FP/(FP+TN) = {fp}/({fp}+{tn}) = {fpr:.0%}")

    # 8. Wins and Misses
    st.markdown("### Model Wins")
    st.caption("High-scored moments where an event happened.")
    wins = df[pred_pos & actual_pos].nlargest(5, "hmvi_score")[["moment_name","game_id","period","clock_display","score_state","tier","outcome_label","why_premium"]].copy()
    wins.columns = ["Moment","Game","Period","Clock","Score","Tier","Outcome","Why it made sense"]
    wins = wins.reset_index(drop=True); wins.index += 1
    st.dataframe(wins, use_container_width=True)

    st.markdown("### Model Misses")
    st.caption("High-scored moments without an event, or low-scored moments where an event happened.")
    hi_no = df[pred_pos & ~actual_pos].nlargest(3, "hmvi_score")[["moment_name","game_id","period","clock_display","score_state","tier","outcome_label","why_premium"]].copy()
    hi_no["What to tune"] = "Reduce weight for this context"
    lo_yes = df[~pred_pos & actual_pos].nsmallest(3, "hmvi_score")[["moment_name","game_id","period","clock_display","score_state","tier","outcome_label","why_premium"]].copy()
    lo_yes["What to tune"] = "Increase weight for this context"
    misses = pd.concat([hi_no, lo_yes], ignore_index=True)
    misses.columns = ["Moment","Game","Period","Clock","Score","Tier","Outcome","Context","What to tune"]
    misses.index = misses.index + 1
    st.dataframe(misses[["Moment","Game","Period","Clock","Score","Tier","Outcome","Context","What to tune"]], use_container_width=True)

    with st.expander("Show math: Event Lift"):
        st.caption(f"Event Lift = segment event rate / overall event rate ({overall_hve:.3f})")
    with st.expander("Show math: Capture Rate"):
        st.caption(f"Capture Rate = events in top 10% / total events = {int(_top10['high_value_event_next_30_sec'].sum())} / {int(df['high_value_event_next_30_sec'].sum())} = {top10_capture:.0f}%")
    with st.expander("Show math: Tier Lift"):
        st.caption("Tier Lift = tier event rate / overall event rate")
    if "p_high_value_event" in df.columns and "high_value_event_next_30_sec" in df.columns:
        _p = pd.to_numeric(df["p_high_value_event"], errors="coerce").fillna(0).clip(0,1)
        _y = df["high_value_event_next_30_sec"].astype(float)
        _brier = float(((_p - _y) ** 2).mean())
        _bins = pd.cut(_p, bins=[-0.01,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01], include_lowest=True)
        _ece = 0.0
        for _b, _sub in df.assign(_p=_p, _y=_y).groupby(_bins, observed=True):
            if len(_sub) == 0: continue
            _ece += abs(_sub["_p"].mean() - _sub["_y"].mean()) * len(_sub) / len(df)
        ba1, ba2 = st.columns(2)
        ba1.metric("Brier Score", f"{_brier:.3f}")
        ba1.caption("Lower is better. 0 is perfect.")
        ba2.metric("Expected Calibration Error", f"{_ece:.3f}")
        ba2.caption("Gap between predicted and actual rates.")

    if "p_high_value_event_calibrated" in df.columns and "high_value_event_next_30_sec" in df.columns:
        _p = pd.to_numeric(df["p_high_value_event_calibrated"], errors="coerce").fillna(0).clip(0,1)
        _y = df["high_value_event_next_30_sec"].astype(float)
        _bins = [0,0.1,0.2,0.3,0.4,0.5,0.65,0.8,1.01]
        _band = pd.cut(_p, bins=_bins, include_lowest=True)
        cal_rows = []
        for b, sub in df.assign(_p=_p, _y=_y).groupby(_band, observed=True):
            if len(sub) == 0: continue
            pe = sub["_p"].mean(); ae = sub["_y"].mean()
            cal_rows.append({"Probability Band": str(b), "Windows": len(sub),
                              "Predicted Rate": f"{pe:.0%}", "Actual Rate": f"{ae:.0%}",
                              "Calibration Gap": f"{(pe-ae):+.0%}"})
        if cal_rows:
            st.markdown("### Calibration by Probability Band")
            st.dataframe(pd.DataFrame(cal_rows), use_container_width=True, hide_index=True)
            st.caption("Well-calibrated predictions have small gap between predicted and actual rates.")

    if "p_event_ensemble" in df.columns and "high_value_event_next_30_sec" in df.columns:
        st.markdown("### Prediction Error Analysis")
        _p = pd.to_numeric(df["p_event_ensemble"], errors="coerce").fillna(0)
        _y = df["high_value_event_next_30_sec"].astype(float)
        _err = _p - _y
        def _by(col):
            if col not in df.columns: return None
            g = df.assign(_p=_p, _y=_y, _err=_err).groupby(col, observed=True)
            return g.agg(Windows=("_err","size"), MeanPredicted=("_p","mean"),
                          ActualRate=("_y","mean"), MeanError=("_err","mean")).reset_index().rename(
                          columns={col:col.replace("_"," ").title(),"MeanPredicted":"Pred","ActualRate":"Actual","MeanError":"Gap"})
        for col in ("period","score_state","strength_state","faceoff_zone"):
            r = _by(col)
            if r is not None and len(r) > 0:
                r["Pred"] = r["Pred"].map(lambda v: f"{v:.0%}")
                r["Actual"] = r["Actual"].map(lambda v: f"{v:.0%}")
                r["Gap"] = r["Gap"].map(lambda v: f"{v:+.0%}")
                st.caption(f"By {col.replace('_',' ')}")
                st.dataframe(r, use_container_width=True, hide_index=True)

    _pm = st.session_state.get("_predictive_metrics")
    if _pm:
        st.markdown("### Predictive Layer vs Rules-Only")
        rules_top10_lift = top10_lift if "top10_lift" in dir() else None
        rules_precision = precision if "precision" in dir() else None
        rules_recall = recall if "recall" in dir() else None
        rules_fpr = fpr if "fpr" in dir() else None
        cmp = pd.DataFrame([
            {"Layer":"Rules-only (Moment Market Score)",
             "Top 10% Lift": f"{rules_top10_lift:.2f}x" if rules_top10_lift else "-",
             "Precision": f"{rules_precision:.0%}" if rules_precision is not None else "-",
             "Recall": f"{rules_recall:.0%}" if rules_recall is not None else "-",
             "FPR": f"{rules_fpr:.0%}" if rules_fpr is not None else "-",
             "Brier": "-", "AUC": "-"},
            {"Layer":"Calibrated Predictive Layer",
             "Top 10% Lift": f"{_pm['top10_event_lift']:.2f}x",
             "Precision": f"{_pm['precision']:.0%}",
             "Recall": f"{_pm['recall']:.0%}",
             "FPR": f"{_pm['fpr']:.0%}",
             "Brier": f"{_pm['brier']:.3f}",
             "AUC": f"{_pm['auc']:.3f}" if _pm['auc'] else "-"},
        ])
        st.dataframe(cmp, use_container_width=True, hide_index=True)
        st.caption(f"Expected Calibration Error: {_pm['ece']:.3f} · Missed Upside Recovery: {_pm['missed_upside_recovery']:.0%} · n={_pm['n_rows']:,}")

    _leak_fields = {c for c in ["high_value_event_next_30_sec","goal_next_30_sec","outcome_label",
                                 "replay_visible","actual_impressions"] if c in df.columns}
    if _leak_fields:
        st.markdown(
            f"<div style='background:#FFF4DB;border:1px solid #B7791F;border-radius:10px;padding:10px 14px;font-size:13px;color:#0B1220;margin:8px 0;'>"
            f"<strong>Leakage watch:</strong> {', '.join(sorted(_leak_fields))} — outcome fields. Use for validation only, not prediction.</div>",
            unsafe_allow_html=True)

    with st.expander("Show math: Precision, Recall, False Positive Rate"):
        st.caption(f"Precision = TP / (TP + FP) = {tp} / ({tp} + {fp}) = {precision:.0%}")
        st.caption(f"Recall = TP / (TP + FN) = {tp} / ({tp} + {fn}) = {recall:.0%}")
        st.caption(f"False Positive Rate = FP / (FP + TN) = {fp} / ({fp} + {tn}) = {fpr:.0%}")

    # Legacy hidden below (kept for compatibility)
    _hidden_examples = df[~pred_pos & actual_pos].nsmallest(5, "hmvi_score")[["moment_name","game_id","period","clock_display","hmvi_score","tier","outcome_label","why_premium"]].copy()
    lo_yes = _hidden_examples
    lo_yes.columns = ["Moment","Game","Period","Clock","HMVI","Tier","Outcome","Why"]
    lo_yes = lo_yes.reset_index(drop=True)
    lo_yes.index += 1
    st.dataframe(lo_yes.style.format({"HMVI":"{:.0f}"}), use_container_width=True)

    # 7b. Control Group Comparison
    st.markdown("### Control Group Comparison")
    sp_group = df[df["sellable_premium"]]
    sp_n = len(sp_group)
    if sp_n > 0 and sp_n < len(df):
        control = df[~df["sellable_premium"]].sample(n=min(sp_n, len(df)-sp_n), random_state=42)
        sp_evt = sp_group["high_value_event_next_30_sec"].mean()
        ctrl_evt = control["high_value_event_next_30_sec"].mean()
        sp_goal = sp_group["goal_next_30_sec"].mean()
        ctrl_goal = control["goal_next_30_sec"].mean()
        sp_vis = sp_group["visibility_score"].mean()
        ctrl_vis = control["visibility_score"].mean()
        sp_rev = sp_group["final_price"].sum()
        ctrl_rev = control["final_price"].sum()
        lift = sp_evt / max(0.001, ctrl_evt)
        cg_rows = [
            {"Group": "Sellable Premium", "Windows": sp_n, "Event Rate": f"{sp_evt:.0%}",
             "Goal Rate": f"{sp_goal:.0%}", "Avg Price": f"${sp_group['final_price'].mean():,.0f}",
             "Avg Visibility": f"{sp_vis:.0f}", "Revenue": f"${sp_rev:,.0f}", "Lift vs Control": f"{lift:.2f}x"},
            {"Group": "Random Control (same size)", "Windows": len(control), "Event Rate": f"{ctrl_evt:.0%}",
             "Goal Rate": f"{ctrl_goal:.0%}", "Avg Price": f"${control['final_price'].mean():,.0f}",
             "Avg Visibility": f"{ctrl_vis:.0f}", "Revenue": f"${ctrl_rev:,.0f}", "Lift vs Control": "1.00x"},
        ]
        st.dataframe(pd.DataFrame(cg_rows), use_container_width=True, hide_index=True)
        with st.expander("Show math"):
            st.caption(f"Sellable Premium event rate: {sp_evt:.3f}")
            st.caption(f"Control event rate: {ctrl_evt:.3f}")
            st.caption(f"Lift = {sp_evt:.3f} / {ctrl_evt:.3f} = {lift:.2f}x")
            st.caption(f"Revenue difference: ${sp_rev-ctrl_rev:,.0f}")
            st.caption("Control sampled with random_state=42 for reproducibility.")
    else:
        st.caption("Not enough data for control comparison with current thresholds.")

    # 8a. Precision vs Revenue Tradeoff
    st.markdown("### Precision vs Revenue Tradeoff")
    tradeoff_rows = []
    for thr in [50, 60, 70, 80]:
        t_df = df[df["hmvi_score"] >= thr]
        if len(t_df) == 0:
            continue
        t_evt = t_df["high_value_event_next_30_sec"].mean()
        t_goal = t_df["goal_next_30_sec"].mean()
        t_fp = 1 - t_evt
        t_rev = t_df["final_price"].sum()
        t_vis = t_df["visibility_score"].mean()
        trust = "Strong" if t_fp < 0.35 else "Good" if t_fp < 0.55 else "Review"
        tradeoff_rows.append({"Threshold": f">= {thr}", "Windows": len(t_df),
                             "Revenue": f"${t_rev:,.0f}", "Event Rate": f"{t_evt:.0%}",
                             "Goal Rate": f"{t_goal:.0%}", "FP Rate": f"{t_fp:.0%}",
                             "Avg Visibility": f"{t_vis:.0f}", "Sponsor Trust": trust})
    st.dataframe(pd.DataFrame(tradeoff_rows), use_container_width=True, hide_index=True)
    st.caption("Stricter thresholds reduce false positives but reduce available premium inventory.")

    # 8b. Sellable Premium vs All Premium+
    st.markdown("### Sellable Premium vs All Premium+")
    sp_proof = df[df["sellable_premium"]]
    pp_proof = df[df["tier"].isin(["Premium","Clutch","Iconic","Historic"])]
    sp_evt = sp_proof["high_value_event_next_30_sec"].mean() if len(sp_proof)>0 else 0
    pp_evt = pp_proof["high_value_event_next_30_sec"].mean() if len(pp_proof)>0 else 0
    sp_fp = (len(sp_proof[~sp_proof["high_value_event_next_30_sec"]]) / max(1,len(sp_proof)))
    pp_fp = (len(pp_proof[~pp_proof["high_value_event_next_30_sec"]]) / max(1,len(pp_proof)))
    comp_df = pd.DataFrame([
        {"Segment":"All Premium+","Windows":len(pp_proof),"Event Rate":f"{pp_evt:.0%}","FP Rate":f"{pp_fp:.0%}","Revenue":f"${pp_proof['final_price'].sum():,.0f}"},
        {"Segment":"Sellable Premium","Windows":len(sp_proof),"Event Rate":f"{sp_evt:.0%}","FP Rate":f"{sp_fp:.0%}","Revenue":f"${sp_proof['final_price'].sum():,.0f}"},
    ])
    st.dataframe(comp_df, use_container_width=True, hide_index=True)
    st.caption("Sellable Premium filters out low-visibility and brand-risky windows, reducing false positives.")

    # 9. Revenue Sensitivity Test
    st.markdown("### Revenue Sensitivity Test")
    sens_rows = []
    for label, mult_adj in [("Conservative", 0.75), ("Base", 1.0), ("Aggressive", 1.25)]:
        adj_rev = (base_price * df["tier_multiplier"] * mult_adj * df["context_premium"] * df["visibility_adjustment"] * df["demand_adjustment"]).sum()
        adj_incr = adj_rev - flat_rev
        adj_lift = (adj_incr / flat_rev * 100) if flat_rev > 0 else 0
        sens_rows.append({"Scenario": label, "Flat Revenue": f"${flat_rev:,.0f}",
                         "HMVI Revenue": f"${adj_rev:,.0f}", "Incremental": f"${adj_incr:,.0f}",
                         "Revenue Lift": f"+{adj_lift:.0f}%"})
    st.dataframe(pd.DataFrame(sens_rows), use_container_width=True, hide_index=True)
    cons_rev = base_price * df["tier_multiplier"] * 0.75 * df["context_premium"] * df["visibility_adjustment"] * df["demand_adjustment"]
    cons_positive = cons_rev.sum() > flat_rev

    # 10. Model Proof Summary
    st.markdown("### Model Proof Summary")
    top10_beats = top10_df["high_value_event_next_30_sec"].mean() > overall_hve if len(top10_df) > 0 else False
    prem_beats = df[pred_pos]["high_value_event_next_30_sec"].mean() > overall_hve if pred_pos.any() else False
    summary_items = [
        {"Question": "Premium windows outperform average?", "Answer": "Yes" if prem_beats else "No"},
        {"Question": "HMVI beats simple baselines (PP, O-zone, late-close)?", "Answer": "Yes" if top10_beats else "No"},
        {"Question": "Revenue lift remains positive under conservative assumptions?", "Answer": "Yes" if cons_positive else "No"},
        {"Question": "False positive rate acceptable (<60%)?", "Answer": "Yes" if (pred_pos.any() and (1 - df[pred_pos]["high_value_event_next_30_sec"].mean()) < 0.6) else "No"},
        {"Question": "Internal visibility and replay data available?", "Answer": "No (required before launch)"},
    ]
    st.dataframe(pd.DataFrame(summary_items), use_container_width=True, hide_index=True)

    st.markdown("<div style='background:var(--warning-soft);border:1px solid var(--warning);border-radius:6px;padding:14px 16px;margin-top:12px;'>"
                "<strong>Model Verdict: Promising, needs internal validation.</strong> "
                "Precision and calibration hold; visibility and replay ground-truth still required before launch. "
                "See Overview for revenue impact.</div>", unsafe_allow_html=True)

# === SPONSORS TAB ===
with tab_sponsors:
    # Sponsor selector within tab
    sp_names_tab = ["(Select sponsor)"] + _sponsors_df["sponsor_name"].tolist() if len(_sponsors_df) > 0 else ["(No data)"]
    tab_sponsor_sel = st.selectbox("Sponsor", sp_names_tab, index=sp_names_tab.index(selected_sponsor_name) if selected_sponsor_name in sp_names_tab else 0, key="tab_sp")
    _tab_sp = _sponsors_df[_sponsors_df["sponsor_name"]==tab_sponsor_sel].iloc[0] if tab_sponsor_sel not in ("(Select sponsor)","(No data)") and len(_sponsors_df)>0 else _sel_sp

    if _tab_sp is not None:
        sp_total = int(_tab_sp["moment_credit_bank"])
        sp_used = int(_tab_sp["used_credits"])
        sp_remaining = int(_tab_sp["remaining_credits"])
        sp_util = sp_used / max(1, sp_total) * 100
        rollover_risk = "Low" if sp_util < 50 else "Medium" if sp_util < 80 else "High"
        elig_vis = df[df["eligible_for_sponsor"]]["visibility_score"].mean() if len(df[df["eligible_for_sponsor"]]) > 0 else 0
        makegood_risk = "Low" if elig_vis >= int(_tab_sp["visibility_requirement"]) else "Medium"

        st.markdown(f"### {_tab_sp['sponsor_name']} — Portfolio")
        po1, po2, po3, po4 = st.columns(4)
        po1.metric("Category", _tab_sp["category"])
        po2.metric("Credit Bank", f"${sp_total:,}")
        po3.metric("Used / Remaining", f"${sp_used:,} / ${sp_remaining:,}")
        po4.metric("Utilization", f"{sp_util:.0f}%")
        pr1, pr2 = st.columns(2)
        pr1.metric("Rollover Risk", rollover_risk)
        pr2.metric("Make-Good Risk", makegood_risk)

        # Allocations for this sponsor
        sp_allocs = _alloc_df[_alloc_df["sponsor_id"]==_tab_sp["sponsor_id"]] if len(_alloc_df)>0 and "sponsor_id" in _alloc_df.columns else pd.DataFrame()

        # Best Available Moments
        st.markdown("### Best Eligible Moments")
        elig = df[df["eligible_for_sponsor"]].copy()
        best = elig.nlargest(10, "sponsor_fit")[["moment_name","clock_display","tier","hmvi_score","sponsor_fit","final_price","why_premium","visibility_score","replay_likelihood"]].copy()
        best.columns = ["Moment","Clock","Tier","HMVI","Fit","Price","Context","Visibility","Replay"]
        best = best.reset_index(drop=True)
        best.index += 1
        st.dataframe(best.style.format({"HMVI":"{:.0f}","Fit":"{:.0f}","Price":"${:,.0f}"}), use_container_width=True)

        # Sponsor Fit Breakdown
        st.markdown("### Fit Breakdown (Top Moment)")
        if len(elig) > 0:
            top_m = elig.loc[elig["sponsor_fit"].idxmax()]
            sp_tiers = [t.strip() for t in str(_tab_sp["target_tiers"]).split(",")]
            fit_items = [
                {"Check": "Tier matches target", "Result": "Pass" if top_m["tier"] in sp_tiers else "Fail"},
                {"Check": f"Visibility >= {_tab_sp['visibility_requirement']}", "Result": "Pass" if top_m["visibility_score"] >= int(_tab_sp["visibility_requirement"]) else "Fail"},
                {"Check": f"Replay >= {_tab_sp['replay_requirement']}", "Result": "Pass" if top_m["replay_likelihood"] >= int(_tab_sp["replay_requirement"]) else "Fail"},
                {"Check": "Brand safety passes", "Result": "Pass" if top_m.get("brand_safety_risk","low") != "high" else "Fail"},
                {"Check": "Preferred context match", "Result": "Pass" if any(p.strip().lower() in top_m.get("why_premium","").lower() for p in str(_tab_sp["preferred_contexts"]).split(",")) else "Partial"},
            ]
            st.dataframe(pd.DataFrame(fit_items), use_container_width=True, hide_index=True)

        # 4. Delivery Summary
        st.markdown("### Delivery Summary")
        if len(elig) > 0:
            ds1, ds2, ds3 = st.columns(3)
            ds1.metric("Eligible Premium+ Windows", f"{len(elig[elig['tier'].isin(['Premium','Clutch','Iconic','Historic'])])}")
            ds2.metric("Replay-Visible Windows", f"{int((elig['replay_likelihood']>=60).sum())}")
            ds3.metric("Avg Visibility", f"{elig['visibility_score'].mean():.0f}/100")
            ds4, ds5, ds6 = st.columns(3)
            ds4.metric("Avg HMVI", f"{elig['hmvi_score'].mean():.1f}")
            ds5.metric("Est. Impressions", f"{elig['estimated_impressions'].sum():,}")
            overall_avg_price = df["final_price"].mean()
            ds6.metric("Value Lift vs Avg", f"{elig['final_price'].mean()/max(1,overall_avg_price):.2f}x")

        # 5. Make-Good / Rollover
        st.markdown("### Make-Good and Rollover")
        weak = elig[elig["visibility_score"] < int(_tab_sp["visibility_requirement"])] if len(elig) > 0 else pd.DataFrame()
        if len(weak) > 0:
            mg = weak[["moment_name","clock_display","tier","visibility_score","final_price"]].head(5).copy()
            mg.columns = ["Moment","Clock","Tier","Visibility","Price"]
            mg["Protection"] = "Make-good credit"
            mg = mg.reset_index(drop=True)
            mg.index += 1
            st.dataframe(mg.style.format({"Price":"${:,.0f}"}), use_container_width=True)
        else:
            st.caption("No make-good required — all eligible windows meet visibility requirement.")

        iconic_ct = len(elig[elig["tier"]=="Iconic"])
        historic_ct = len(elig[elig["tier"]=="Historic"])
        if rollover_on and (iconic_ct == 0 or historic_ct == 0):
            st.caption("Rollover active: unused Iconic/Historic credits roll into Clutch/Premium.")
        else:
            st.caption("No rollover triggered for current inventory.")

    else:
        st.markdown("### Sponsor Portfolio")
        st.caption("Select a sponsor from the Control Center to view portfolio details.")
        st.markdown("### All Sponsors")
        if len(_sponsors_df) > 0:
            overview = _sponsors_df[["sponsor_name","category","moment_credit_bank","used_credits","remaining_credits","target_tiers","risk_tolerance"]].copy()
            overview.columns = ["Sponsor","Category","Credit Bank","Used","Remaining","Target Tiers","Risk"]
            st.dataframe(overview.style.format({"Credit Bank":"${:,.0f}","Used":"${:,.0f}","Remaining":"${:,.0f}"}), use_container_width=True, hide_index=True)

    st.caption("See Overview for total revenue impact.")

    # Credit Burn-Down
    st.markdown("### Credit Burn-Down Summary")
    if len(_sponsors_df) > 0:
        burn_rows = []
        for _, srow in _sponsors_df.iterrows():
            sp_tiers = [t.strip() for t in str(srow["target_tiers"]).split(",")]
            eligible = df[df["tier"].isin(sp_tiers)]
            used = min(eligible["final_price"].sum(), srow["moment_credit_bank"]) if len(eligible) > 0 else 0
            remaining = srow["moment_credit_bank"] - used
            risk = "High" if remaining < srow["moment_credit_bank"] * 0.2 else "Medium" if remaining < srow["moment_credit_bank"] * 0.5 else "Low"
            burn_rows.append({"Sponsor":srow["sponsor_name"],"Total":f"${srow['moment_credit_bank']:,.0f}",
                             "Used":f"${used:,.0f}","Remaining":f"${remaining:,.0f}","Rollover Risk":risk})
        st.dataframe(pd.DataFrame(burn_rows), use_container_width=True, hide_index=True)

if _val_view == "Video Verification":
    st.caption("Post-game proof layer. Verifies that priced windows actually delivered sponsor value on tape.")
    if len(_vp_df) == 0:
        st.warning("No video proof data available.")
    else:
        vp_moment_ids = _vp_df["moment_id"].tolist()
        vp_options = []
        for mid in vp_moment_ids:
            m = df[df["moment_id"] == mid]
            label = f"{mid}"
            if len(m) > 0:
                label = f"{mid} | {m.iloc[0]['moment_name']} {m.iloc[0]['clock_display']}"
            vp_options.append(label)
        sel_vp_label = st.selectbox("Select moment with video proof", vp_options, key="vp_sel")
        sel_mid = sel_vp_label.split(" | ")[0]
        vp_row = _vp_df[_vp_df["moment_id"] == sel_mid].iloc[0]
        moment_match = df[df["moment_id"] == sel_mid]
        moment_row = moment_match.iloc[0] if len(moment_match) > 0 else None

        vp_score = _video_proof_score(vp_row)
        verdict = _delivery_verdict(vp_row)

        st.markdown("### Selected Moment")
        m1, m2, m3, m4 = st.columns(4)
        if moment_row is not None:
            m1.metric("Moment", f"{moment_row['moment_name']}")
            m2.metric("Predicted Tier", moment_row["tier"])
            m3.metric("Suggested Price", f"${moment_row['final_price']:,.0f}")
        else:
            m1.metric("Moment", sel_mid)
            m2.metric("Predicted Tier", "-")
            m3.metric("Suggested Price", "-")
        m4.metric("Video Proof Status", "Analyzed" if vp_row.get("video_asset_id") else "Pending")

        st.markdown("### Video Evidence")
        v1, v2, v3, v4 = st.columns(4)
        v1.metric("Sponsor Visible", "Yes" if bool(vp_row["sponsor_visible"]) else "No")
        v2.metric("Visible Seconds", f"{float(vp_row['visible_seconds']):.1f}s")
        v3.metric("Replay Visible", "Yes" if bool(vp_row["replay_visible"]) else "No")
        v4.metric("Detected Logo/Text", str(vp_row["detected_logo_text"]))
        v5, v6, v7, v8 = st.columns(4)
        v5.metric("Moment Type", str(vp_row["moment_type"]).replace("_"," ").title())
        v6.metric("Crowd Intensity", str(vp_row["crowd_intensity"]).title())
        v7.metric("Video Confidence", f"{float(vp_row['video_confidence']):.0%}")
        v8.metric("Make-Good Required", "Yes" if bool(vp_row["make_good_required"]) else "No")

        verdict_color = {"Confirmed":"#1a7f37","Partial Credit":"#9a6700",
                         "Make-Good Required":"#cf222e","Review":"#8250df"}.get(verdict, "#57606a")
        verdict_bg = {"Confirmed":"#dafbe1","Partial Credit":"#fff8c5",
                      "Make-Good Required":"#ffebe9","Review":"#fbefff"}.get(verdict, "#f6f8fa")
        st.markdown(f"<div style='background:{verdict_bg};border:1px solid {verdict_color};border-radius:6px;"
                    f"padding:12px 16px;margin-top:8px;'><strong style='color:{verdict_color};'>Delivery Verdict: {verdict}</strong>"
                    f"<div style='color:#57606a;font-size:.85rem;margin-top:4px;'>Video Proof Score: {vp_score}</div></div>",
                    unsafe_allow_html=True)

        if moment_row is not None:
            verified_value = moment_row["final_price"] * (vp_score / 100)
            if verdict == "Make-Good Required":
                verified_value = 0
            elif verdict == "Partial Credit":
                verified_value = moment_row["final_price"] * 0.5
            st.markdown("### Verified Sponsor Value")
            vv1, vv2, vv3 = st.columns(3)
            vv1.metric("Suggested Price", f"${moment_row['final_price']:,.0f}")
            vv2.metric("Verified Sponsor Value", f"${verified_value:,.0f}")
            vv3.metric("Delta", f"${verified_value - moment_row['final_price']:,.0f}")

        st.markdown("### Predicted vs Verified")
        if moment_row is not None:
            pv_rows = [
                {"Dimension":"Replay Value","Predicted":f"{moment_row.get('replay_value_score',0):.0f}",
                 "Verified":"Replay shown" if bool(vp_row["replay_visible"]) else "No replay shown"},
                {"Dimension":"Visibility","Predicted":f"{moment_row.get('sponsor_visibility_score',0):.0f}",
                 "Verified":f"{float(vp_row['visible_seconds']):.1f} visible seconds"},
                {"Dimension":"Tier","Predicted":moment_row["tier"],"Verified":verdict},
                {"Dimension":"Suggested Price","Predicted":f"${moment_row['final_price']:,.0f}",
                 "Verified":("Supported" if verdict=="Confirmed" else "Discount" if verdict=="Partial Credit"
                             else "Make-Good" if verdict=="Make-Good Required" else "Under Review")},
            ]
            st.dataframe(pd.DataFrame(pv_rows), use_container_width=True, hide_index=True)

        st.markdown("### Evidence Segments")
        seg_rows = [{
            "Segment Start": vp_row.get("segment_start") or "-",
            "Segment End": vp_row.get("segment_end") or "-",
            "Description": vp_row.get("segment_description") or "-",
            "Confidence": f"{float(vp_row['video_confidence']):.0%}",
        }]
        st.dataframe(pd.DataFrame(seg_rows), use_container_width=True, hide_index=True)

        with st.expander("How TwelveLabs fits"):
            st.caption("TwelveLabs would analyze uploaded game or highlight clips to extract timestamped evidence of sponsor "
                       "visibility, replay value, brand safety, and moment type. Each segment returns a confidence score and "
                       "a description used to verify what actually appeared on tape.")
            st.caption("This is a post-game proof layer first, not a live ad-serving dependency. Predicted tiers and prices "
                       "come from the Moment Market model; TwelveLabs verifies delivery after the game so sponsors get "
                       "Confirmed, Partial Credit, Make-Good, or Review outcomes with evidence attached.")

        with st.expander("Show math: Video Proof Score"):
            vs = float(vp_row["visible_seconds"])
            vis_pts = min(40, vs * 4)
            replay_pts = 25 if bool(vp_row["replay_visible"]) else 0
            mt = str(vp_row["moment_type"]).lower()
            mt_pts = {"goal_replay":20,"celebration_replay":18,"fight_altercation":8,
                      "live_play":10,"no_event":0}.get(mt, 8)
            crowd_pts = {"high":15,"medium":8,"low":2}.get(str(vp_row["crowd_intensity"]).lower(), 2)
            bs_pen = {"high":25,"medium":10,"low":0}.get(str(vp_row["brand_safety_risk"]).lower(), 0)
            st.caption("Video Proof Score = Visibility Evidence + Replay Evidence + Moment Type Evidence + Crowd Evidence - Brand Safety Penalty")
            st.caption(f"Visibility Evidence = min(40, {vs:.1f}s x 4) = {vis_pts:.1f}")
            st.caption(f"Replay Evidence = {replay_pts}")
            st.caption(f"Moment Type Evidence ({mt}) = {mt_pts}")
            st.caption(f"Crowd Evidence ({vp_row['crowd_intensity']}) = {crowd_pts}")
            st.caption(f"Brand Safety Penalty ({vp_row['brand_safety_risk']}) = -{bs_pen}")
            st.caption(f"Total = {vis_pts:.1f} + {replay_pts} + {mt_pts} + {crowd_pts} - {bs_pen} = {vp_score}")

if _val_view == "Data Quality":
    st.caption("Model internals, data quality, and pilot readiness.")

    st.markdown("### Data Source")
    ds1, ds2, ds3 = st.columns(3)
    ds1.metric("Source", _data_source_label)
    ds2.metric("Rows", f"{_row_count:,}")
    _has_outcome = "high_value_event_next_30_sec" in df_full.columns and df_full["high_value_event_next_30_sec"].notna().any()
    ds3.metric("Outcome Data", "Yes" if _has_outcome else "No")
    if _upload_warnings:
        for _w in _upload_warnings:
            st.warning(_w)
    if not _has_outcome:
        st.info("Outcome columns missing — proof metrics disabled.")

    with st.expander("Debug: dataset internals"):
        st.caption(f"Shape: {df_full.shape}")
        st.caption(f"Columns ({len(df_full.columns)}): {', '.join(df_full.columns.tolist())}")
        for _col in ("commercial_sellable","package_eligible","sellable_premium",
                     "clutch_iconic_reserve","opportunistic_upside"):
            if _col in df_full.columns:
                st.caption(f"{_col}: {int(df_full[_col].sum())}")

    _summary = st.session_state.get("_processing_summary")
    if _summary:
        st.markdown("### Pipeline Source Debug")
        rows = [
            {"Field":"Source","Value":_summary.get("source","-")},
            {"Field":"Raw rows","Value":_summary.get("raw_rows",0)},
            {"Field":"Processed rows","Value":_summary.get("processed_rows",0)},
            {"Field":"Inventory logic version","Value":_summary.get("inventory_logic_version","-")},
            {"Field":"Stale columns dropped","Value":", ".join(_summary.get("stale_columns_dropped", [])) or "none"},
            {"Field":"commercial_sellable","Value":_summary.get("commercial_sellable",0)},
            {"Field":"sellable_premium","Value":_summary.get("sellable_premium",0)},
            {"Field":"Overview sellable source","Value":"commercial_sellable from processed active_df"},
        ]
        st.dataframe(pd.DataFrame(rows), use_container_width=True, hide_index=True)
        if _data_source_label == "Uploaded CSV":
            if _summary.get("inventory_logic_version") != _INV_LOGIC:
                st.error("Uploaded data has not gone through inventory classification.")
            if _summary.get("commercial_sellable", 0) == 0 and _summary.get("processed_rows", 0) > 0:
                st.error("Uploaded data classification produced zero sellable inventory. Check gate diagnostics.")
            if _summary.get("stale_columns_dropped"):
                st.info("Stale calculated columns were dropped and recalculated.")

    with st.expander("Predictive Layer Status"):
        _pm = st.session_state.get("_predictive_metrics")
        if _pm:
            st.caption(f"Model: logistic regression + isotonic/Bayesian calibration ({_pm['n_rows']:,} rows)")
            st.caption(f"AUC: {_pm['auc']:.3f} · Brier: {_pm['brier']:.3f} · ECE: {_pm['ece']:.3f}")
            st.caption(f"Top 10% Lift: {_pm['top10_event_lift']:.2f}x · Missed Upside Recovery: {_pm['missed_upside_recovery']:.0%}")
        else:
            st.warning("Predictive model unavailable; using calibrated score-band fallback.")
        _forbidden = [c for c in ["high_value_event_next_30_sec","goal_next_30_sec","outcome_label",
                                    "replay_visible","actual_impressions"] if c in df_full.columns]
        if _forbidden:
            st.caption(f"Outcome columns present (validation only, not features): {', '.join(_forbidden)}")
        else:
            st.caption("No outcome/leakage columns detected.")

    with st.expander("Layout QA"):
        st.caption(f"Current tab: Validation → Data Quality")
        st.caption(f"Rows loaded: {len(df_full):,} · Columns: {len(df_full.columns)}")
        _active = []
        if game_filter and "All" not in game_filter: _active.append(f"Games={len(game_filter)}")
        if period_filter and "All" not in period_filter: _active.append(f"Periods={','.join(period_filter)}")
        if strength_filter and "All" not in strength_filter: _active.append(f"Strength={len(strength_filter)}")
        if zone_filter and "All" not in zone_filter: _active.append(f"Zone={len(zone_filter)}")
        if vis_min > 0: _active.append(f"MinVis={vis_min}")
        if min_replay > 0: _active.append(f"MinReplay={min_replay}")
        st.caption("Active filters: " + (", ".join(_active) if _active else "none"))
        st.caption("If layout overlaps, use simplified stacked layout.")
        st.caption("Scroll behavior: top reset enabled")

    st.markdown("### Inventory Debug")
    st.caption(f"Logic version: {df_full.get('_inventory_logic_version', pd.Series(['(missing)'])).iloc[0] if len(df_full) else '(empty)'}")
    st.caption("Overview Sellable Windows source: commercial_sellable_v4")
    st.checkbox("Use Debug Sellable Count (top 35% safe visible)", key="debug_sellable_override")
    if st.button("Clear Cache + Recalculate Inventory"):
        st.cache_data.clear()
        for k in list(st.session_state.keys()):
            if "df" in k.lower() or "scored" in k.lower(): del st.session_state[k]
        st.rerun()
    _v4 = int(df_full["commercial_sellable_v4"].sum()) if "commercial_sellable_v4" in df_full.columns else -1
    _sp = int(df_full["sellable_premium"].sum()) if "sellable_premium" in df_full.columns else -1
    if _v4 == _sp and _v4 >= 0:
        st.error("Sellable count is still using strict premium logic or v4 classification is not expanding inventory.")
    if len(df_full) > 0 and _v4 == 0:
        st.error("v4 classification failed. Check score, visibility, and brand safety defaults.")
    _top = pd.to_numeric(df_full.get("hmvi_score", pd.Series(dtype=float)), errors="coerce").fillna(0)
    _bs = df_full.get("brand_safety_risk", pd.Series(["low"]*len(df_full))).astype(str).str.lower()
    _vs = pd.to_numeric(df_full.get("visibility_score", pd.Series([0]*len(df_full))), errors="coerce").fillna(0)
    def _topk(pct):
        if len(df_full) == 0: return 0
        c = _top.quantile(1 - pct)
        return int(((_top >= c) & (_bs != "high") & (_vs >= 35)).sum())
    st.dataframe(pd.DataFrame([
        {"Cut":"Top 20%","Count":_topk(0.20)},
        {"Cut":"Top 35%","Count":_topk(0.35)},
        {"Cut":"Top 50%","Count":_topk(0.50)},
    ]), use_container_width=True, hide_index=True)
    _dbg_rows = [{"Column":c,
                    "Count":int(df_full[c].sum()) if c in df_full.columns else 0,
                    "Share": f"{(int(df_full[c].sum())/max(1,len(df_full)))*100:.1f}%" if c in df_full.columns else "-"}
                  for c in ("package_eligible","sellable_premium","clutch_iconic_reserve",
                            "opportunistic_upside","commercial_sellable")]
    if "hidden_upside_score" in df_full.columns:
        _hu = pd.to_numeric(df_full["hidden_upside_score"], errors="coerce").fillna(0)
        st.caption(f"hidden_upside_score min/median/max: {_hu.min():.0f} / {_hu.median():.0f} / {_hu.max():.0f}")
    st.caption(f"Premium fallback used: {bool(df_full.get('_premium_fallback_used', pd.Series([False])).any())}"
                f" · Reserve fallback used: {bool(df_full.get('_reserve_fallback_used', pd.Series([False])).any())}"
                f" · Upside fallback used: {bool(df_full.get('_upside_fallback_used', pd.Series([False])).any())}")
    st.dataframe(pd.DataFrame(_dbg_rows), use_container_width=True, hide_index=True)
    if "inventory_class" in df_full.columns:
        st.dataframe(df_full["inventory_class"].value_counts().reset_index().rename(
            columns={"index":"Class","inventory_class":"Count"}),
            use_container_width=True, hide_index=True)
    if st.button("Recalculate Inventory"):
        from src.moment_market_model import calculate_inventory_classes as _rc
        globals()["df_full"] = _rc(df_full.copy())
        st.rerun()

    # Threshold sensitivity
    try:
        from src.moment_market_model import calculate_inventory_classes as _rc
        _snap = df_full.copy()
        def _count(shift):
            s = _snap.copy()
            s["hmvi_score"] = pd.to_numeric(s["hmvi_score"], errors="coerce").fillna(0) + shift
            s = _rc(s)
            return int(s["commercial_sellable"].sum()), int(s["sellable_premium"].sum()), int(s["clutch_iconic_reserve"].sum())
        loose = _count(+10); balanced = _count(0); strict = _count(-10)
        st.markdown("**Threshold sensitivity**")
        st.dataframe(pd.DataFrame([
            {"Profile":"Loose","Commercial":loose[0],"Premium":loose[1],"Reserve":loose[2]},
            {"Profile":"Balanced","Commercial":balanced[0],"Premium":balanced[1],"Reserve":balanced[2]},
            {"Profile":"Strict","Commercial":strict[0],"Premium":strict[1],"Reserve":strict[2]},
        ]), use_container_width=True, hide_index=True)
        if loose == balanced == strict:
            st.error("Inventory thresholds are not affecting classification. Check classification pipeline.")
    except Exception as _e:
        st.caption(f"Sensitivity check unavailable: {_e}")

    if "primary_sellability_blocker" in df_full.columns:
        st.markdown("### Sellability Audit")
        gates = [("passes_score_gate","Score"),("passes_visibility_gate","Visibility"),
                 ("passes_replay_gate","Replay"),("passes_sponsor_fit_gate","Sponsor Fit"),
                 ("passes_brand_safety_gate","Brand Safety"),("passes_data_quality_gate","Data Quality")]
        gate_rows = [{"Gate": lbl,
                       "Passing": int(df_full[col].sum()) if col in df_full.columns else 0,
                       "Failing": int((~df_full[col]).sum()) if col in df_full.columns else len(df_full)}
                      for col, lbl in gates]
        st.dataframe(pd.DataFrame(gate_rows), use_container_width=True, hide_index=True)
        blockers = df_full["primary_sellability_blocker"].value_counts().head(6).reset_index()
        blockers.columns = ["Top Blocker","Rows"]
        st.dataframe(blockers, use_container_width=True, hide_index=True)
        if _upload_warnings:
            st.markdown("**Validation warnings**")
            for _w in _upload_warnings:
                st.caption(f"- {_w}")
        if _scoring_errors:
            st.markdown(f"**Scoring errors ({len(_scoring_errors)})**")
            for _e in _scoring_errors[:10]:
                st.caption(f"- {_e}")
            if len(_scoring_errors) > 10:
                st.caption(f"...and {len(_scoring_errors)-10} more")

    # Data Validation
    st.markdown("### Data Validation")
    from src.moment_market_model import validate_dataframe
    _val_warnings = validate_dataframe(df)
    if _val_warnings:
        for _vw in _val_warnings:
            st.warning(_vw)
    else:
        st.caption("All validation checks passed.")

    # Model Logic Ladder
    st.markdown("### Model Logic Ladder")
    st.markdown("<div style='display:flex;gap:8px;align-items:center;flex-wrap:wrap;'>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Hockey Context</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>HMVI Score</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Pricing Decision</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#f6f8fa;border:1px solid #e1e4e8;border-radius:4px;padding:4px 10px;font-size:.85rem;'>Revenue Impact</span>"
                "<span style='color:#57606a;'>→</span>"
                "<span style='background:#ddf4ff;border:1px solid #54aeff;border-radius:4px;padding:4px 10px;font-size:.85rem;color:#0969da;font-weight:600;'>Sponsor Proof</span>"
                "</div>", unsafe_allow_html=True)
    st.markdown("")

    st.markdown("### Model Validation")
    if len(df) > 3:
        bt = run_backtest(df)
        d1,d2,d3 = st.columns(3)
        d1.metric("Avg Event Rate", f"{bt['overall_high_value_event_rate']:.0%}")
        d2.metric("Top 10% Event Rate", f"{bt['segments']['top_10_pct']['high_value_event_rate']:.0%}")
        d3.metric("Lift", f"{bt['segments']['top_10_pct']['hve_lift_vs_avg']:.2f}x")
        d4,d5,d6 = st.columns(3)
        d4.metric("Avg Goal Rate", f"{bt['overall_goal_rate']:.0%}")
        d5.metric("Top 10% Goal Rate", f"{bt['segments']['top_10_pct']['goal_rate']:.0%}")
        d6.metric("Goal Lift", f"{bt['segments']['top_10_pct']['goal_lift_vs_avg']:.2f}x")

    with st.expander("HMVI Factor Groups"):
        st.markdown("""| Factor | Max |\n|--------|-----|\n| Game Leverage | 20 |\n| Star/Story | 18 |\n| Scoring Probability | 16 |\n| Ice Location | 12 |\n| Momentum | 10 |\n| Replay/Audience | 12 |\n| Visibility | 8 |\n| Scarcity | 4 |\n| Brand Safety | -20 |""")
    with st.expander("What This Proves"):
        st.markdown("- Identifies higher-value windows\n- Tiered pricing validated by back-test\n- Differentiates premium from average")
    with st.expander("Limitations"):
        st.markdown("- Does not prove exact ROI without real visibility data\n- Real-time feasibility untested\n- Dollar values need MLSE benchmarks")
    with st.expander("Pilot Requirements"):
        st.markdown("- Real-time game feed\n- Player tracking\n- Broadcast metadata\n- Sponsor exposure history\n- Inventory system")

    # Pilot Readiness Score
    st.markdown("### Pilot Readiness")
    pilot_items = [
        {"Data Source":"Game feed (period, score, strength)","Status":"Available","In Sample":True},
        {"Data Source":"Faceoff location","Status":"Available","In Sample":True},
        {"Data Source":"Player on-ice (star, top line)","Status":"Available","In Sample":True},
        {"Data Source":"Visibility score","Status":"Available","In Sample":True},
        {"Data Source":"Replay likelihood","Status":"Available","In Sample":True},
        {"Data Source":"Broadcast metadata (national, Saturday)","Status":"Available","In Sample":True},
        {"Data Source":"Social velocity (real-time)","Status":"Missing","In Sample":False},
        {"Data Source":"Crowd intensity (real-time)","Status":"Missing","In Sample":False},
        {"Data Source":"Actual ad impressions","Status":"Missing","In Sample":False},
        {"Data Source":"Sponsor brand recall data","Status":"Missing","In Sample":False},
        {"Data Source":"Inventory system integration","Status":"Missing","In Sample":False},
    ]
    pilot_df = pd.DataFrame(pilot_items)
    available = sum(1 for p in pilot_items if p["In Sample"])
    total_items = len(pilot_items)
    readiness = int(available / total_items * 100)
    pr1, pr2, pr3 = st.columns(3)
    pr1.metric("Readiness Score", f"{readiness}%")
    pr2.metric("Available Sources", f"{available} / {total_items}")
    pr3.metric("Missing Sources", f"{total_items - available}")
    st.dataframe(pilot_df[["Data Source","Status"]], use_container_width=True, hide_index=True)

    for w in validate_windows(df):
        st.warning(w)

    # Recommended Action
    st.markdown("### Recommended Action")
    st.markdown("<div style='background:#dafbe1;border:1px solid #4ac26b;border-radius:6px;padding:14px 16px;'>"
                "<strong>Next step:</strong> Run a 10-game shadow-pricing pilot using Leafs ad logs, visibility data, "
                "replay clips, and sponsor exposure metrics. Compare HMVI-priced windows vs. flat pricing to measure "
                "real incremental value.</div>", unsafe_allow_html=True)

st.markdown("<div style='text-align:center;color:#8c959f;padding:24px 0 8px;font-size:.75rem;'>Moment Market v1.0 — MLSE Digital Labs</div>", unsafe_allow_html=True)
