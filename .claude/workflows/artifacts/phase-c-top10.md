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
