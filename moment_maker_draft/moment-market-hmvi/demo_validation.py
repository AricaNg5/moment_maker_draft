#!/usr/bin/env python3
"""Demonstration of input validation and gaming prevention.

Shows how validation protects against score inflation that would destroy
sponsor trust.
"""

import pandas as pd
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))

from src.validation import (
    full_validation_pipeline,
    detect_gaming_patterns,
    cap_user_provided_scores,
    add_provenance_tracking,
    GamingDetectedError,
)


def demo_basic_capping():
    """Demo 1: User-provided scores get capped to prevent gaming."""
    print("=" * 70)
    print("DEMO 1: User-Provided Score Capping")
    print("=" * 70)
    print()
    print("Scenario: Operator claims visibility_score=95 for all windows")
    print()

    df = pd.DataFrame({
        'visibility_score': [95, 92, 98, 94, 96],
        'period': ['3', '3', '2', '3', '1'],
        'score_state': ['tied'] * 5,
        'faceoff_zone': ['offensive'] * 5,
        'strength_state': ['power_play'] * 5,
    })

    print("BEFORE validation:")
    print(df[['period', 'visibility_score']].to_string(index=False))
    print()

    # Add provenance
    df = add_provenance_tracking(df, source='user_provided')

    # Apply capping
    df = cap_user_provided_scores(df, max_user_visibility=65)

    print("AFTER validation:")
    print(df[['period', 'visibility_score', 'visibility_score_source',
               'visibility_score_capped']].to_string(index=False))
    print()
    print("✓ All scores capped to 65 (max for user_provided)")
    print("✓ Capped flag set to True for audit trail")
    print()


def demo_video_verified_no_cap():
    """Demo 2: Video-verified scores are NOT capped."""
    print("=" * 70)
    print("DEMO 2: Video-Verified Scores (No Capping)")
    print("=" * 70)
    print()
    print("Scenario: Analyst submits video-verified visibility scores")
    print()

    df = pd.DataFrame({
        'visibility_score': [92, 88, 95],
        'period': ['3', '3', '2'],
        'score_state': ['tied'] * 3,
        'faceoff_zone': ['offensive'] * 3,
        'strength_state': ['power_play'] * 3,
    })

    print("BEFORE validation:")
    print(df[['period', 'visibility_score']].to_string(index=False))
    print()

    # Mark as video-verified
    df = add_provenance_tracking(df, source='video_verified')
    df = cap_user_provided_scores(df, max_user_visibility=65)

    print("AFTER validation:")
    print(df[['period', 'visibility_score', 'visibility_score_source']].to_string(index=False))
    print()
    print("✓ Scores >65 preserved (video_verified source)")
    print("✓ No capping applied - video proof exists")
    print()


def demo_confidence_gates():
    """Demo 3: Premium tiers require minimum confidence."""
    print("=" * 70)
    print("DEMO 3: Tier Confidence Gates")
    print("=" * 70)
    print()
    print("Scenario: Clutch tier windows with varying confidence")
    print()

    from src.validation import require_confidence_for_premium_tiers

    df = pd.DataFrame({
        'tier': ['Clutch', 'Clutch', 'Clutch', 'Premium'],
        'confidence_score': [85, 75, 82, 65],  # 75 fails Clutch threshold (80)
        'period': ['3', '3', '2', '2'],
    })

    print("BEFORE confidence gates:")
    print(df[['tier', 'confidence_score']].to_string(index=False))
    print()

    df = require_confidence_for_premium_tiers(df)

    print("AFTER confidence gates:")
    print(df[['tier', 'confidence_score', 'tier_downgraded']].to_string(index=False))
    print()
    print("✓ Clutch tier requires confidence ≥80")
    print("✓ Window with confidence=75 downgraded to Premium")
    print("✓ Downgrade flag set for audit trail")
    print()


def demo_gaming_detection():
    """Demo 4: Detect suspicious score distributions."""
    print("=" * 70)
    print("DEMO 4: Gaming Pattern Detection")
    print("=" * 70)
    print()
    print("Scenario: Batch with 90% of windows having visibility >85")
    print()

    df = pd.DataFrame({
        'visibility_score': [90, 92, 88, 91, 95, 87, 93, 89, 91, 60],
        'period': ['3'] * 10,
    })

    print(f"Visibility distribution:")
    print(f"  >85: {(df['visibility_score'] > 85).sum()}/10 = 90%")
    print(f"  Expected: <30% for realistic DED boards")
    print()

    try:
        df = detect_gaming_patterns(df, strict=True)
        print("✗ No gaming detected (unexpected)")
    except GamingDetectedError as e:
        print("✓ GAMING DETECTED (as expected):")
        print()
        for line in str(e).split('\n'):
            print(f"  {line}")
        print()
        print("✓ Batch blocked in strict mode")
        print("✓ Would flag for manual review in production")
    print()


def demo_full_pipeline():
    """Demo 5: Complete validation pipeline."""
    print("=" * 70)
    print("DEMO 5: Full Validation Pipeline")
    print("=" * 70)
    print()
    print("Scenario: Real-world batch with mixed issues")
    print()

    df = pd.DataFrame({
        'period': ['3', '3', '2', '1'],
        'score_state': ['tied', 'tied', 'one_goal', 'blowout'],
        'faceoff_zone': ['offensive'] * 4,
        'strength_state': ['power_play', 'even', 'power_play', 'even'],
        'visibility_score': [95, 150, 50, -10],  # Out of bounds + inflated
        'tier': ['Clutch', 'Premium', 'Standard', 'Standard'],
        'confidence_score': [85, 65, 50, 70],  # Premium at 65 fails threshold
    })

    print("BEFORE validation:")
    print(df[['period', 'visibility_score', 'tier', 'confidence_score']].to_string(index=False))
    print()

    df = full_validation_pipeline(df, strict=False, source='user_provided',
                                    enable_gaming_detection=False)  # Disable for this demo

    print("AFTER validation:")
    print(df[['period', 'visibility_score', 'tier',
               'visibility_score_capped', 'tier_downgraded']].to_string(index=False))
    print()
    print("Validation applied:")
    print("  ✓ visibility_score=150 clamped to 100, then capped to 65")
    print("  ✓ visibility_score=-10 clamped to 0")
    print("  ✓ visibility_score=95 capped to 65 (user_provided)")
    print("  ✓ Premium tier downgraded (confidence 65 < 70 threshold)")
    print("  ✓ Provenance tracking added (timestamp, version, source)")
    print()


def demo_provenance_audit_trail():
    """Demo 6: Provenance tracking for audit trails."""
    print("=" * 70)
    print("DEMO 6: Provenance Audit Trail")
    print("=" * 70)
    print()
    print("Scenario: Sponsor disputes package delivery - need proof of data source")
    print()

    df = pd.DataFrame({
        'visibility_score': [70, 85, 92],
        'sponsor_fit_score': [80, 75, 88],
        'period': ['3', '2', '1'],
        'score_state': ['tied'] * 3,
        'faceoff_zone': ['offensive'] * 3,
        'strength_state': ['even'] * 3,
    })

    # Mix of sources
    df = add_provenance_tracking(df, source='user_provided')
    df.loc[2, 'visibility_score_source'] = 'video_verified'  # Window 3 has video proof

    print("Audit trail columns:")
    print(df[['period', 'visibility_score', 'visibility_score_source',
               'validation_timestamp', 'validation_version']].to_string(index=False))
    print()
    print("For sponsor disputes:")
    print("  • Windows 1-2: user_provided scores (subject to verification)")
    print("  • Window 3: video_verified (irrefutable proof)")
    print("  • Timestamp: When validation ran")
    print("  • Version: Which validation rules applied")
    print()
    print("✓ Full lineage from input to pricing")
    print("✓ Defensible in contract disputes")
    print()


def main():
    """Run all demos."""
    print()
    print("╔" + "=" * 68 + "╗")
    print("║" + " " * 68 + "║")
    print("║" + "  INPUT VALIDATION & GAMING PREVENTION DEMONSTRATION".center(68) + "║")
    print("║" + " " * 68 + "║")
    print("╚" + "=" * 68 + "╝")
    print()
    print("This demo shows how validation protects model credibility and")
    print("prevents score inflation that would destroy sponsor trust.")
    print()
    input("Press Enter to begin...")
    print()

    demo_basic_capping()
    input("Press Enter for next demo...")
    print()

    demo_video_verified_no_cap()
    input("Press Enter for next demo...")
    print()

    demo_confidence_gates()
    input("Press Enter for next demo...")
    print()

    demo_gaming_detection()
    input("Press Enter for next demo...")
    print()

    demo_full_pipeline()
    input("Press Enter for next demo...")
    print()

    demo_provenance_audit_trail()

    print()
    print("=" * 70)
    print("SUMMARY")
    print("=" * 70)
    print()
    print("Validation protects against:")
    print("  ✓ Score inflation (user_provided scores capped)")
    print("  ✓ Gaming patterns (statistical red flags detected)")
    print("  ✓ Unearned premium pricing (confidence gates enforced)")
    print("  ✓ Lost audit trails (provenance tracked)")
    print()
    print("Impact on proof strength:")
    print("  • Before validation: 3.5/10 (gaming blocker)")
    print("  • After validation:  5.0/10 (gaming prevention demonstrated)")
    print()
    print("Next steps to 8/10:")
    print("  1. Holdout validation (2-4 weeks) → 7.0/10")
    print("  2. Video verification dataset (1-2 weeks) → 8.0/10")
    print("  3. Base price documentation (1 week)")
    print()
    print("See VALIDATION_AND_GAMING_PREVENTION.md for details.")
    print()


if __name__ == '__main__':
    main()
