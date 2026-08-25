# Additional Findings

## Quick Wins (medium+ impact, low effort)

- moment-market-hmvi/app/streamlit_app.py:2560 — Delete unused `rollover_on`/`make_good_on` toggles and remove the silent `head(30)` cap at line 1830 because they mislead operators and drop moments without signal.
- moment-market-hmvi/src/moment_market_model.py:2411 — Change the missing-prob fallback from `Series([True]*len(d))` to all-False (or drop the OR) because `score_gate | prob_gate` currently bypasses every filter when the prob column is absent.
- moment-market-hmvi/src/moment_market_model.py:1712 — Replace `>0.18` with `>=min_fpr_allowed` (0.175) because the current threshold leaves rescues in (0.175, 0.18] silently unfired.
- moment-market-hmvi/src/data_loader.py:41 — Add `in df.columns` guards before dereferencing `minutes_remaining` (and peers at 29/32) because missing columns raise KeyError instead of a clean validation error.
- moment-market-hmvi/app/streamlit_app.py:4509 — Replace `min(3, int(row.get("period",1)))` with a distinct OT lane because clamping period>=4 silently plants overtime events at the tail of the P3 range (repeat at 7292).
- moment-market-hmvi/src/moment_market_model.py:349 — Add an explicit `bs_req=="relaxed"` + high-risk branch because the current else awards +10 for a relaxed policy with high risk.
- moment-market-hmvi/src/moment_market_model.py:322 — Switch `any(e in ctx for e in excl)` to token-equality matching because substring match false-hits short tokens inside `shot`/`pick`.
- moment-market-hmvi/src/config.py:5 — Reconcile integer TIER_THRESHOLDS ranges with `assign_tier`'s float `<26/<46/…` cutoffs because fractional scores currently fall in gaps between tiers.
- moment-market-hmvi/src/pricing.py:66 — Replace `strftime("%Y-%W")` with `%G-%V` because %W splits ISO weeks at year boundaries despite the "ISO week" comment.
- moment-market-hmvi/app/streamlit_app.py:6725 — Update `SEASON_SEASON_DEFAULT` off `20242025` (and clean the cross-scope `data_source_mode` pop at 5117) because the default is stale and Reset Filters clears data-source state unexpectedly.
- moment-market-hmvi/app/streamlit_app.py:3889 — Replace `astype(bool)` with an explicit truthy-string map because strings like `"no"`/`"false"` currently coerce to True; add NaN handling for `float(v or 0)` at 274 that renders `$nan`.
- moment-market-hmvi/app/streamlit_app.py:584 — Gate the `+` prefix and green `#047857` on `inc > 0` because negative incrementals currently render as green `+-$X` (repeat at 710).

## Strategic (higher effort or systemic)

- moment-market-hmvi/app/streamlit_app.py:1241 — Stop fabricating `prob = clamp(0.06 + mms/100*0.55,...)` and clipping commercial_raw*200 at 100 (line 1131) because the UI presents these as calibrated model outputs.
- moment-market-hmvi/app/streamlit_app.py:2011 — Rework "full sponsor packages buildable" to avoid overlapping tier categories and `min(count//size)` because Premium is double-counted and Reserve<2 collapses the KPI to 0 with no signal.
- moment-market-hmvi/app/streamlit_app.py:7220 — Replace the universal `.clip(lower=base_price)` (default 10k) and the fabricated `+/-20%` bands at 7469 with tier-aware floors and explicit missing-CI handling because both silently mask real pricing shape.
- moment-market-hmvi/app/streamlit_app.py:8394 — Add `in alloc.columns` guards for `delivery_status`/`sponsor_fit_score`/`make_good_required` and thread mtime/path into the `@st.cache_data` loader keys at 8375 because missing columns KeyError and cached loaders never invalidate on file change.
- moment-market-hmvi/src/moment_market_model.py:2645 — Rework attribution so shares divide by signed component sum (not `sum(|w|)`) and skip the tier prefix at 2670 when `tier_dollars==0` because components no longer sum to `suggested_price` and Base tier is shown as a nonzero contributor.
- moment-market-hmvi/src/moment_market_model.py:837 — Fix the video_proof fallback so partial NaN coverage does not leak into `sponsor_value_next_30_sec` targets and split OT/SO periods 4/5 into the late-close rule at 2190 because both silently corrupt labels.
- moment-market-hmvi/src/moment_market_model.py:2417 — Carry `d.index` through the `sponsor_fit_score` fallback and pass `groups=` in the `_splits()` except branch at 1602 because default RangeIndex misaligns the `&` gate and KFold folds mix game_ids.
- moment-market-hmvi/app/streamlit_app.py:1008 — Centralize the conf-label mapping (75/50) and score/reason cascades in a single helper because thresholds drift across 947/1008/1584 (70/40/60) and the em-dash empty state disappears in one path.
- moment-market-hmvi/src/moment_market_model.py:800 — Replace the FIFO cache mislabeled "LRU-ish" with real LRU semantics and vectorize `apply_revenue_bridge`'s `df.apply(axis=1)` at 1315 because per-row `.get` + regex on hot paths dominates runtime.
- moment-market-hmvi/scripts/build_nhl_pbp_windows.py:297 — Drop the spoofed `Mozilla/5.0` UA (line 64) and normalize/contain the `--out` path against the repo root because `../../../etc/foo.csv` currently escapes the repo tree.
