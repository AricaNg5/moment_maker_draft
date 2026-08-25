"""Test suite for input validation and gaming prevention.

Critical tests that protect model credibility and sponsor trust.
"""

import pytest
import pandas as pd
import numpy as np
from src.validation import (
    validate_input_bounds,
    add_provenance_tracking,
    cap_user_provided_scores,
    require_confidence_for_premium_tiers,
    detect_gaming_patterns,
    full_validation_pipeline,
    ValidationError,
    GamingDetectedError,
)


class TestInputBoundsValidation:
    """Test basic bounds checking."""

    def test_visibility_score_clamps_to_0_100(self):
        df = pd.DataFrame({
            'visibility_score': [-10, 50, 150],
            'period': ['1', '2', '3']
        })
        result = validate_input_bounds(df, strict=False)
        assert result['visibility_score'].min() == 0
        assert result['visibility_score'].max() == 100
        assert result['visibility_score'].iloc[1] == 50  # unchanged

    def test_strict_mode_raises_on_violations(self):
        df = pd.DataFrame({
            'visibility_score': [200],
            'period': ['1']
        })
        with pytest.raises(ValidationError, match="visibility_score.*out of bounds"):
            validate_input_bounds(df, strict=True)

    def test_sponsor_fit_bounds_enforced(self):
        df = pd.DataFrame({
            'sponsor_fit_score': [-5, 110],
            'period': ['1', '2']
        })
        result = validate_input_bounds(df, strict=False)
        assert result['sponsor_fit_score'].tolist() == [0, 100]


class TestProvenanceTracking:
    """Test data provenance and audit trails."""

    def test_adds_source_columns(self):
        df = pd.DataFrame({
            'visibility_score': [50],
            'sponsor_fit_score': [70],
            'period': ['1']
        })
        result = add_provenance_tracking(df, source='video_verified')
        assert 'visibility_score_source' in result.columns
        assert 'sponsor_fit_score_source' in result.columns
        assert result['visibility_score_source'].iloc[0] == 'video_verified'

    def test_adds_validation_timestamp(self):
        df = pd.DataFrame({'visibility_score': [50], 'period': ['1']})
        result = add_provenance_tracking(df)
        assert 'validation_timestamp' in result.columns
        assert 'validation_version' in result.columns

    def test_preserves_existing_provenance(self):
        df = pd.DataFrame({
            'visibility_score': [50],
            'visibility_score_source': ['api_import'],
            'period': ['1']
        })
        result = add_provenance_tracking(df, source='user_provided')
        # Should NOT overwrite existing source
        assert result['visibility_score_source'].iloc[0] == 'api_import'


class TestUserScoreCapping:
    """Test critical gaming prevention via score caps."""

    def test_caps_user_provided_visibility_to_65(self):
        df = pd.DataFrame({
            'visibility_score': [95, 60, 80],
            'visibility_score_source': ['user_provided', 'user_provided', 'user_provided'],
            'period': ['1', '2', '3']
        })
        result = cap_user_provided_scores(df, max_user_visibility=65)
        assert result['visibility_score'].iloc[0] == 65  # capped
        assert result['visibility_score'].iloc[1] == 60  # unchanged
        assert result['visibility_score'].iloc[2] == 65  # capped
        assert result['visibility_score_capped'].iloc[0] == True

    def test_does_not_cap_video_verified_scores(self):
        df = pd.DataFrame({
            'visibility_score': [95],
            'visibility_score_source': ['video_verified'],
            'period': ['1']
        })
        result = cap_user_provided_scores(df, max_user_visibility=65)
        assert result['visibility_score'].iloc[0] == 95  # NOT capped

    def test_caps_sponsor_fit_independently(self):
        df = pd.DataFrame({
            'sponsor_fit_score': [85, 95],
            'sponsor_fit_score_source': ['user_provided', 'user_provided'],
            'period': ['1', '2']
        })
        result = cap_user_provided_scores(df, max_user_fit=70)
        assert result['sponsor_fit_score'].tolist() == [70, 70]


class TestConfidenceGatesForPremiumTiers:
    """Test tier-based confidence requirements."""

    def test_clutch_tier_requires_80_confidence(self):
        df = pd.DataFrame({
            'tier': ['Clutch', 'Clutch'],
            'confidence_score': [85, 75],  # Second one fails threshold
            'period': ['1', '2']
        })
        result = require_confidence_for_premium_tiers(df)
        assert result['tier'].iloc[0] == 'Clutch'  # sufficient confidence
        assert result['tier'].iloc[1] == 'Premium'  # downgraded
        assert result['tier_downgraded'].iloc[1] == True

    def test_historic_tier_requires_90_confidence(self):
        df = pd.DataFrame({
            'tier': ['Historic'],
            'confidence_score': [85],  # Below 90 threshold
            'period': ['1']
        })
        result = require_confidence_for_premium_tiers(df)
        assert result['tier'].iloc[0] == 'Premium'  # downgraded

    def test_standard_tier_has_no_confidence_requirement(self):
        df = pd.DataFrame({
            'tier': ['Standard'],
            'confidence_score': [30],  # Very low but OK for Standard
            'period': ['1']
        })
        result = require_confidence_for_premium_tiers(df)
        assert result['tier'].iloc[0] == 'Standard'  # unchanged


class TestGamingPatternDetection:
    """Test suspicious pattern detection."""

    def test_detects_unrealistic_visibility_distribution(self):
        # 90% of windows have visibility >85 (unrealistic for DED boards)
        df = pd.DataFrame({
            'visibility_score': [90, 92, 88, 91, 95, 87, 93, 89, 91, 60],
            'period': ['1'] * 10
        })
        with pytest.raises(GamingDetectedError, match="Visibility gaming suspected"):
            detect_gaming_patterns(df, strict=True)

    def test_allows_realistic_visibility_distribution(self):
        # Mix of high/medium/low visibility (realistic)
        df = pd.DataFrame({
            'visibility_score': [90, 70, 55, 65, 80, 45, 75, 60, 50, 85],
            'period': ['1'] * 10
        })
        result = detect_gaming_patterns(df, strict=True)
        assert not result['gaming_detected'].any()

    def test_detects_unrealistic_sponsor_fit_distribution(self):
        # 80% have fit >90 (unrealistic - even perfect brands rarely exceed 85)
        df = pd.DataFrame({
            'sponsor_fit_score': [95, 92, 93, 91, 94, 96, 90, 92, 65, 70],
            'period': ['1'] * 10
        })
        with pytest.raises(GamingDetectedError, match="Sponsor fit gaming suspected"):
            detect_gaming_patterns(df, strict=True)

    def test_detects_suspicious_tier_distribution(self):
        # Only 5% Standard tier (suggests artificial floor)
        df = pd.DataFrame({
            'tier': ['Premium'] * 18 + ['Clutch'] + ['Standard'],
            'period': ['1'] * 20
        })
        with pytest.raises(GamingDetectedError, match="Tier distribution suspicious"):
            detect_gaming_patterns(df, strict=True)

    def test_non_strict_mode_flags_without_raising(self):
        df = pd.DataFrame({
            'visibility_score': [90] * 9 + [60],
            'period': ['1'] * 10
        })
        result = detect_gaming_patterns(df, strict=False)
        assert result['gaming_detected'].sum() == 10  # all rows flagged


class TestFullValidationPipeline:
    """Test complete validation pipeline integration."""

    def test_pipeline_adds_provenance_and_caps_scores(self):
        df = pd.DataFrame({
            'visibility_score': [95],
            'sponsor_fit_score': [85],
            'period': ['1'],
            'score_state': ['tied'],
            'faceoff_zone': ['offensive'],
            'strength_state': ['even']
        })
        result = full_validation_pipeline(df, source='user_provided')

        # Check provenance added
        assert 'visibility_score_source' in result.columns
        assert result['visibility_score_source'].iloc[0] == 'user_provided'

        # Check capping applied
        assert result['visibility_score'].iloc[0] == 65  # capped

    def test_pipeline_with_video_verified_source_no_capping(self):
        df = pd.DataFrame({
            'visibility_score': [95],
            'period': ['1'],
            'score_state': ['tied'],
            'faceoff_zone': ['offensive'],
            'strength_state': ['even']
        })
        result = full_validation_pipeline(df, source='video_verified')

        assert result['visibility_score'].iloc[0] == 95  # NOT capped
        assert result['visibility_score_source'].iloc[0] == 'video_verified'

    def test_pipeline_downgrades_premium_tiers_without_confidence(self):
        df = pd.DataFrame({
            'tier': ['Clutch'],
            'confidence_score': [70],  # Below 80 threshold
            'visibility_score': [60],
            'period': ['1'],
            'score_state': ['tied'],
            'faceoff_zone': ['offensive'],
            'strength_state': ['even']
        })
        result = full_validation_pipeline(df)
        assert result['tier'].iloc[0] == 'Premium'  # downgraded from Clutch

    def test_pipeline_detects_gaming_in_non_strict_mode(self):
        df = pd.DataFrame({
            'visibility_score': [90] * 12,  # Unrealistic uniformity
            'period': ['1'] * 12,
            'score_state': ['tied'] * 12,
            'faceoff_zone': ['offensive'] * 12,
            'strength_state': ['even'] * 12
        })
        result = full_validation_pipeline(df, strict=False, enable_gaming_detection=True)
        assert 'gaming_detected' in result.columns
        # Non-strict mode doesn't raise, just flags


class TestEdgeCases:
    """Test edge cases and error handling."""

    def test_empty_dataframe_handled_gracefully(self):
        df = pd.DataFrame(columns=['visibility_score', 'period'])
        result = full_validation_pipeline(df)
        assert len(result) == 0
        assert 'validation_timestamp' in result.columns

    def test_missing_optional_columns_handled(self):
        # Minimal dataframe with only required columns
        df = pd.DataFrame({
            'period': ['1'],
            'score_state': ['tied'],
            'faceoff_zone': ['offensive'],
            'strength_state': ['even']
        })
        result = full_validation_pipeline(df)
        assert len(result) == 1

    def test_validation_with_missing_tier_column(self):
        # Should not crash if tier column absent
        df = pd.DataFrame({
            'visibility_score': [50],
            'period': ['1'],
            'score_state': ['tied'],
            'faceoff_zone': ['offensive'],
            'strength_state': ['even']
        })
        result = full_validation_pipeline(df)
        assert len(result) == 1


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
