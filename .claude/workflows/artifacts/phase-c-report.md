# Moment Market — Top 10 Improvements

Ten confirmed high-severity defects span scoring math, in-sample leakage, XSS via CSV-driven HTML, render crashes, fragile team matching, and a broken generator script.

---

## 1. Fix scoring math truncation and asymmetric FPR

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/src/moment_market_model.py:2145` (+ `moment-market-hmvi/src/moment_market_model.py:2142`, `moment-market-hmvi/src/moment_market_model.py:1290`)
- **What breaks:** When `raw<=1` actuals become fractional, `k=int(actual[mask].sum())` truncates (e.g. 3.7 to 3) corrupting smoothing; Premium adds `+base*1.0` while FPR only subtracts `-base*0.15`, giving asymmetric risk handling.
- **Fix direction:** Round instead of truncating (`int(round(...))`) or keep floats through smoothing; make the Premium/FPR adjustments symmetric or document the intentional asymmetry with tests.
- **Tags:** `model` `scoring` `numerics`

## 2. Escape uploaded CSV values before HTML render

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/app/streamlit_app.py:4149` (+ `moment-market-hmvi/app/streamlit_app.py:3903`, `moment-market-hmvi/app/streamlit_app.py:3871`)
- **What breaks:** Team, opponent, game_id, source filename, validation warnings, and shot/event fields from user CSVs flow straight into f-string HTML rendered with `unsafe_allow_html=True`; a crafted CSV cell yields XSS.
- **Fix direction:** Route every interpolated CSV value through `html.escape` (or bleach) before it hits the template, and add a helper wrapper so future call sites cannot skip escaping.
- **Tags:** `security` `xss` `streamlit`

## 3. Return built HTML and guard None formats and tone lookup

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/app/streamlit_app.py:4421` (+ `moment-market-hmvi/app/streamlit_app.py:4992`, `moment-market-hmvi/app/streamlit_app.py:7491`)
- **What breaks:** `_render_historical_game_timeline` returns `_render_historical_game_summary(game_df)`, throwing away the planned/actual/interp/legend HTML; `{lift_val:.2f}` formats `None` when the outer guard only checks AUC; `{"High","Medium","Low"}[conf_label]` KeyErrors on any other label.
- **Fix direction:** Return the assembled HTML (or append the summary to it), tighten the guard to also require `lift_val is not None`, and use `dict.get(conf_label, default_tone)` with a fallback.
- **Tags:** `bug` `render` `streamlit`

## 4. Escape sponsor/video CSV fields in card HTML

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/app/streamlit_app.py:8439` (+ `moment-market-hmvi/app/streamlit_app.py:8155`, `moment-market-hmvi/app/streamlit_app.py:8483`)
- **What breaks:** `detected_logo_text`, sponsor `name`, `segment_description`, `premium_games`, and `sponsor_paragraph` from mock/user CSVs are dropped straight into `st.markdown(card, unsafe_allow_html=True)` with no escaping, enabling stored XSS from any CSV row.
- **Fix direction:** Escape every CSV/user-supplied field with `html.escape` (or a shared safe-render helper) before f-string interpolation into card templates.
- **Tags:** `security` `xss` `streamlit`

## 5. Replace non-deterministic hash and fragile team matching

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/app/streamlit_app.py:7197` (+ `moment-market-hmvi/app/streamlit_app.py:6062`, `moment-market-hmvi/app/streamlit_app.py:7420`)
- **What breaks:** `abs(hash(str(seed_str))) % len` is randomized per process by `PYTHONHASHSEED` so mapping shifts across runs; Toronto detection alternates between substring regex `tor|maple leafs` (matches "Detroit") and exact `str.upper()=='TOR'` (misses "Toronto"), producing inconsistent flags.
- **Fix direction:** Use `hashlib.md5(seed_str.encode()).digest()` (or `zlib.crc32`) for stable seeding, and centralize team detection on a canonical id/alias set instead of ad-hoc substring rules.
- **Tags:** `determinism` `matching` `identity`

## 6. Use out-of-fold predictions for CIs and calibration

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/src/moment_market_model.py:1844` (+ `moment-market-hmvi/src/moment_market_model.py:979`, `moment-market-hmvi/src/moment_market_model.py:1681`)
- **What breaks:** Bootstrap CIs predict on the same X after fit (narrow intervals), isotonic and fallback bin calibration are fit and applied on the same in-sample p_train/y rows, and the regressor `_fit_predict` also runs in-sample, so calibrated probabilities leak labels.
- **Fix direction:** Compute predictions on held-out folds (or OOB samples for bootstrap) before fitting isotonic/bin calibration; assert `train`/`predict` row sets are disjoint at each step.
- **Tags:** `leakage` `calibration` `model`

## 7. Unify definitions of late, FPR, and blend weights

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/src/moment_market_model.py:2084` (+ `moment-market-hmvi/src/moment_market_model.py:1505`, `moment-market-hmvi/src/moment_market_model.py:566`)
- **What breaks:** `late_period` uses AND while `late_flag` uses OR; docstring claims FPR<=15% hard constraint but code enforces 0.18; documented blend weights 0.40/0.25/0.20/0.15 diverge from actual `{cal:0.70, hu:0.15, pr:0.10, sb:0.05}`, so gates and reconcile disagree with docs.
- **Fix direction:** Define each concept once as a named constant/helper, reference it from every gate, and update docstrings to match the single source of truth.
- **Tags:** `consistency` `model` `docs`

## 8. Remove bare excepts and fix truthiness coercions

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/src/moment_market_model.py:718` (+ `moment-market-hmvi/src/moment_market_model.py:1840`, `moment-market-hmvi/src/moment_market_model.py:2136`)
- **What breaks:** Eight `try:...except Exception: pass` blocks silently swallow HMVI, pricing, tier-A, rolling, calibrated, predictive/sponsor, and ensemble failures; `Series(holdout_mask).astype(bool)` turns NaN into True; `if raw.dropna().max() and ...>1` truthiness-checks max on possibly all-NaN Series.
- **Fix direction:** Narrow each `except` to expected error types with structured logging, keep NaN-preserving mask coercion (`fillna(False)`), and replace max-truthiness with explicit `not raw.dropna().empty and raw.dropna().max() > 1`.
- **Tags:** `robustness` `error-handling` `dtype`

## 9. Sanitize output and fix model id in Claude HTML generator

- **Severity / verdict:** high / CONFIRMED
- **Anchor:** `moment-market-hmvi/scripts/generate_html_with_claude.py:45` (+ `moment-market-hmvi/scripts/generate_html_with_claude.py:84`, `moment-market-hmvi/scripts/generate_html_with_claude.py:13`)
- **What breaks:** `save_html` writes raw model output to disk and `open_in_browser` launches it via `file://`, executing whatever the model emits; the hardcoded model id `claude-sonnet-4-6` is not a valid Anthropic id and will 404 with no fallback.
- **Fix direction:** Sanitize/allowlist the generated HTML (or open it in a sandboxed viewer), and point at a real supported model id (e.g. `claude-sonnet-4-5`) with a documented fallback.
- **Tags:** `security` `scripts` `model-id`

## 10. Guard phantom AUC delta when rules AUC is missing

- **Severity / verdict:** high / UNCERTAIN
- **Anchor:** `moment-market-hmvi/app/streamlit_app.py:3166` (+ `moment-market-hmvi/app/streamlit_app.py:3046`, `moment-market-hmvi/app/streamlit_app.py:2907`)
- **What breaks:** `delta = event_auc - (rules_auc or 0)` makes the KPI equal to event_auc whenever rules_auc is None, painting a large green improvement out of nothing. Retrain-leakage half of the cluster was refuted (`_event_feature_frame` uses a whitelist and drops forbidden columns).
- **Fix direction:** Show the delta only when `rules_auc is not None`; otherwise display "n/a" or hide the delta, and add a unit test covering the missing-baseline case.
- **Tags:** `reporting` `metrics` `streamlit`

---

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

---

## Coverage

This review ran 21 sliced Phase A reviewers across the codebase: app/streamlit_app.py (8,657 lines, split into 10 overlapping slices), src/moment_market_model.py (2,716 lines, 7 slices), plus bundled passes over src/, scripts/, notebooks/, and docs. Backups under app/.archive/ were excluded from scope. Phase A surfaced 141 raw findings. Phase B clustered these into 41 clusters and adversarially verified each against a 61-line source window; 39 survived verification (34 CONFIRMED, 5 UNCERTAIN). Phase C then ranked the survivors by severity and synthesized this report.

Not covered: no runtime testing was performed — the Streamlit app was not booted and no Playwright or end-to-end drivers were exercised. There was no data-schema audit against real NHL feeds, no pricing or model-design review (only implementation-level integrity of the existing math was checked), and no scale or performance profiling under load. UNCERTAIN survivors were narrowed during verification but were not always re-verified to a CONFIRMED verdict, so a small residual ambiguity remains on those items.
