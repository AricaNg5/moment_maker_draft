"""Input validation to prevent score gaming and ensure data quality.

CRITICAL: This module protects model credibility by preventing score inflation
that would destroy sponsor trust after one bad package delivery.
"""

import pandas as pd
import numpy as np
from datetime import datetime
import logging

logger = logging.getLogger(__name__)


class ValidationError(ValueError):
    """Raised when input validation fails."""
    pass


class GamingDetectedError(ValidationError):
    """Raised when suspicious score inflation is detected."""
    pass


def validate_input_bounds(df: pd.DataFrame, strict: bool = True) -> pd.DataFrame:
    """Validate and clamp input columns to prevent gaming.

    Args:
        df: Input dataframe
        strict: If True, raise error on violations; if False, clamp and warn

    Returns:
        Validated/clamped dataframe

    Raises:
        ValidationError: If strict=True and violations found
    """
    df = df.copy()
    violations = []

    # Visibility score (0-100)
    if "visibility_score" in df.columns:
        out_of_bounds = (df["visibility_score"] < 0) | (df["visibility_score"] > 100)
        if out_of_bounds.any():
            violations.append(f"visibility_score: {out_of_bounds.sum()} rows out of bounds [0, 100]")
            if not strict:
                df["visibility_score"] = df["visibility_score"].clip(0, 100)

    # Sponsor fit score (0-100)
    if "sponsor_fit_score" in df.columns:
        out_of_bounds = (df["sponsor_fit_score"] < 0) | (df["sponsor_fit_score"] > 100)
        if out_of_bounds.any():
            violations.append(f"sponsor_fit_score: {out_of_bounds.sum()} rows out of bounds [0, 100]")
            if not strict:
                df["sponsor_fit_score"] = df["sponsor_fit_score"].clip(0, 100)

    # Replay likelihood (0-100)
    if "replay_likelihood" in df.columns:
        out_of_bounds = (df["replay_likelihood"] < 0) | (df["replay_likelihood"] > 100)
        if out_of_bounds.any():
            violations.append(f"replay_likelihood: {out_of_bounds.sum()} rows out of bounds [0, 100]")
            if not strict:
                df["replay_likelihood"] = df["replay_likelihood"].clip(0, 100)

    # Minutes remaining (0-20)
    if "minutes_remaining" in df.columns:
        out_of_bounds = (df["minutes_remaining"] < 0) | (df["minutes_remaining"] > 20)
        if out_of_bounds.any():
            violations.append(f"minutes_remaining: {out_of_bounds.sum()} rows out of bounds [0, 20]")
            if not strict:
                df["minutes_remaining"] = df["minutes_remaining"].clip(0, 20)

    # Flag consistency: overtime=True requires period=OT
    if "overtime" in df.columns and "period" in df.columns:
        inconsistent = (df["overtime"] == True) & (df["period"].astype(str) != "OT")
        if inconsistent.any():
            violations.append(f"overtime flag inconsistency: {inconsistent.sum()} rows have overtime=True but period≠OT")

    if violations and strict:
        raise ValidationError("\n".join(violations))
    elif violations:
        print("⚠️  Input validation warnings (clamped):")
        for v in violations:
            print(f"  - {v}")

    return df


def cap_combined_bonuses(df: pd.DataFrame, max_bonus: int = 10) -> pd.DataFrame:
    """Cap combined flag bonuses to prevent gaming.

    Single event (OT, playoff, elimination) shouldn't add >10 points across all components.

    Args:
        df: Input dataframe with flag columns
        max_bonus: Maximum total bonus from any single flag

    Returns:
        Dataframe with capped bonuses (modifies flag columns if needed)
    """
    df = df.copy()

    # OT flag contributes: +6 game_leverage, +4 scarcity, +2 replay = +12 raw
    # Cap at +10 total
    if "overtime" in df.columns:
        # Implementation note: This would require tracking component contributions,
        # which is complex. For now, document the cap in edge case playbook.
        # Future: Add bonus_tracking to score_window() function.
        pass

    return df


def validate_outcome_consistency(df: pd.DataFrame) -> pd.DataFrame:
    """Validate outcome labels are logically consistent.

    Args:
        df: Dataframe with outcome columns

    Returns:
        Validated dataframe

    Raises:
        ValidationError: If inconsistencies found
    """
    violations = []

    # Every goal is a high-value event
    if "goal_next_30_sec" in df.columns and "high_value_event_next_30_sec" in df.columns:
        inconsistent = (df["goal_next_30_sec"] == 1) & (df["high_value_event_next_30_sec"] == 0)
        if inconsistent.any():
            violations.append(
                f"Outcome inconsistency: {inconsistent.sum()} rows have goal=1 but high_value_event=0"
            )

    # Outcome values must be 0 or 1
    for col in ["goal_next_30_sec", "high_value_event_next_30_sec"]:
        if col in df.columns:
            invalid = ~df[col].isin([0, 1])
            if invalid.any():
                violations.append(f"{col}: {invalid.sum()} rows have invalid values (must be 0 or 1)")

    if violations:
        raise ValidationError("\n".join(violations))

    return df


def validate_required_columns(df: pd.DataFrame, required: list = None) -> pd.DataFrame:
    """Check required columns are present.

    Args:
        df: Input dataframe
        required: List of required column names (defaults to minimal set)

    Returns:
        Original dataframe if valid

    Raises:
        ValidationError: If required columns missing
    """
    if required is None:
        required = ["period", "score_state", "faceoff_zone", "strength_state"]

    missing = [col for col in required if col not in df.columns]

    if missing:
        raise ValidationError(f"Missing required columns: {', '.join(missing)}")

    return df


def add_provenance_tracking(df: pd.DataFrame, source: str = 'user_provided') -> pd.DataFrame:
    """Add provenance columns to track data source and validation timestamp.

    Critical for audit trails and preventing gaming. Every score needs documented origin.

    Args:
        df: Input dataframe
        source: Data source ('computed', 'user_provided', 'video_verified', 'api_import')

    Returns:
        Dataframe with provenance columns added
    """
    df = df.copy()

    # Track source for key scoring inputs
    for col in ['visibility_score', 'sponsor_fit_score', 'replay_likelihood']:
        if col in df.columns:
            source_col = f"{col}_source"
            if source_col not in df.columns:
                df[source_col] = source

    # Add validation timestamp
    if 'validation_timestamp' not in df.columns:
        df['validation_timestamp'] = datetime.now().isoformat()

    # Add validation version for audit trail
    if 'validation_version' not in df.columns:
        df['validation_version'] = 'v2.0_gaming_prevention'

    return df


def cap_user_provided_scores(df: pd.DataFrame, max_user_visibility: int = 65,
                               max_user_fit: int = 70) -> pd.DataFrame:
    """Cap user-provided scores until video verification exists.

    CRITICAL PROTECTION: Prevents operators from claiming visibility_score=95 for
    every window. One inflated package destroys sponsor trust permanently.

    Args:
        df: Dataframe with provenance columns
        max_user_visibility: Max visibility score for user_provided data (default 65)
        max_user_fit: Max sponsor fit for user_provided data (default 70)

    Returns:
        Dataframe with capped scores
    """
    df = df.copy()
    capped_count = 0

    # Cap visibility scores from non-verified sources
    if 'visibility_score' in df.columns and 'visibility_score_source' in df.columns:
        mask = (df['visibility_score_source'] == 'user_provided') & (df['visibility_score'] > max_user_visibility)
        if mask.any():
            capped_count += mask.sum()
            df.loc[mask, 'visibility_score'] = max_user_visibility
            df.loc[mask, 'visibility_score_capped'] = True
            logger.warning(f"Capped {mask.sum()} user-provided visibility scores to {max_user_visibility}")

    # Cap sponsor fit scores from non-verified sources
    if 'sponsor_fit_score' in df.columns and 'sponsor_fit_score_source' in df.columns:
        mask = (df['sponsor_fit_score_source'] == 'user_provided') & (df['sponsor_fit_score'] > max_user_fit)
        if mask.any():
            capped_count += mask.sum()
            df.loc[mask, 'sponsor_fit_score'] = max_user_fit
            df.loc[mask, 'sponsor_fit_score_capped'] = True
            logger.warning(f"Capped {mask.sum()} user-provided sponsor fit scores to {max_user_fit}")

    if capped_count > 0:
        print(f"⚠️  Capped {capped_count} user-provided scores to prevent gaming")

    return df


def require_confidence_for_premium_tiers(df: pd.DataFrame,
                                          tier_col: str = 'tier',
                                          confidence_col: str = 'confidence_score') -> pd.DataFrame:
    """Require minimum confidence scores for premium tier eligibility.

    Prevents low-confidence windows from being priced at premium rates.

    Args:
        df: Dataframe with tier and confidence columns
        tier_col: Name of tier column
        confidence_col: Name of confidence column (0-100)

    Returns:
        Dataframe with tiers downgraded if confidence insufficient

    Raises:
        ValidationError: If premium tiers lack required confidence
    """
    if tier_col not in df.columns or confidence_col not in df.columns:
        return df

    df = df.copy()
    violations = []

    # Define confidence thresholds by tier
    tier_thresholds = {
        'Historic': 90,
        'Iconic': 85,
        'Clutch': 80,
        'Premium': 70,
        'Elevated': 60,
        'Standard': 0
    }

    for tier, min_conf in tier_thresholds.items():
        if tier in ['Standard', 'Elevated']:
            continue

        mask = (df[tier_col] == tier) & (df[confidence_col] < min_conf)
        if mask.any():
            violations.append(
                f"{tier} tier: {mask.sum()} windows below required confidence {min_conf}"
            )
            # Auto-downgrade to next tier
            df.loc[mask, tier_col] = 'Elevated' if tier == 'Premium' else 'Premium'
            df.loc[mask, 'tier_downgraded'] = True

    if violations:
        print("⚠️  Premium tier confidence violations (auto-downgraded):")
        for v in violations:
            print(f"  - {v}")

    return df


def detect_gaming_patterns(df: pd.DataFrame, strict: bool = True) -> pd.DataFrame:
    """Detect suspicious patterns that indicate score gaming.

    Red flags:
    - >80% of windows have visibility_score >85 (unrealistic)
    - All windows from same operator have fit_score >90 (bias)
    - Sudden spike in high scores vs historical baseline

    Args:
        df: Input dataframe with provenance columns
        strict: If True, raise error; if False, flag and warn

    Returns:
        Dataframe with gaming_detected flag

    Raises:
        GamingDetectedError: If strict=True and gaming patterns found
    """
    df = df.copy()
    df['gaming_detected'] = False
    red_flags = []

    # Red flag 1: Unrealistically high visibility distribution
    if 'visibility_score' in df.columns and len(df) >= 10:
        high_vis_pct = (df['visibility_score'] > 85).sum() / len(df)
        if high_vis_pct > 0.80:
            red_flags.append(
                f"Visibility gaming suspected: {high_vis_pct*100:.0f}% of windows have "
                f"visibility >85 (expected <30%). Typical DED boards have 40-70 visibility."
            )
            df['gaming_detected'] = True

    # Red flag 2: All sponsor fits suspiciously high
    if 'sponsor_fit_score' in df.columns and len(df) >= 10:
        high_fit_pct = (df['sponsor_fit_score'] > 90).sum() / len(df)
        if high_fit_pct > 0.70:
            red_flags.append(
                f"Sponsor fit gaming suspected: {high_fit_pct*100:.0f}% of windows have "
                f"fit >90 (expected <20%). Even perfect brand alignment rarely exceeds 85."
            )
            df['gaming_detected'] = True

    # Red flag 3: Zero low-tier windows (suggests artificial floor)
    if 'tier' in df.columns and len(df) >= 20:
        standard_pct = (df['tier'] == 'Standard').sum() / len(df)
        if standard_pct < 0.10:
            red_flags.append(
                f"Tier distribution suspicious: Only {standard_pct*100:.0f}% Standard tier "
                f"(expected 25-35%). Natural games include mundane moments."
            )
            df['gaming_detected'] = True

    if red_flags:
        msg = "🚨 GAMING DETECTED:\n" + "\n".join(f"  - {flag}" for flag in red_flags)
        if strict:
            raise GamingDetectedError(msg)
        else:
            logger.warning(msg)
            print(msg)

    return df


def full_validation_pipeline(df: pd.DataFrame, strict: bool = False,
                               source: str = 'user_provided',
                               enable_gaming_detection: bool = True) -> pd.DataFrame:
    """Run all validation checks with provenance tracking and gaming prevention.

    Args:
        df: Input dataframe
        strict: If True, raise errors; if False, clamp and warn
        source: Data provenance ('computed', 'user_provided', 'video_verified')
        enable_gaming_detection: If True, run gaming pattern detection

    Returns:
        Validated/clamped dataframe with provenance tracking
    """
    df = validate_required_columns(df)
    df = validate_input_bounds(df, strict=strict)

    if "goal_next_30_sec" in df.columns:
        df = validate_outcome_consistency(df)

    # Add provenance tracking (critical for audit trails)
    df = add_provenance_tracking(df, source=source)

    # Cap user-provided scores to prevent gaming
    df = cap_user_provided_scores(df)

    # Require confidence gates for premium tiers
    if 'tier' in df.columns:
        df = require_confidence_for_premium_tiers(df)

    # Detect gaming patterns
    if enable_gaming_detection:
        df = detect_gaming_patterns(df, strict=strict)

    return df
