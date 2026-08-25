# Input Validation & Gaming Prevention

**Critical for Proof Credibility**: Prevents score inflation that would destroy sponsor trust after one bad package delivery.

---

## Why This Matters

**The Risk**: An operator inputs `visibility_score=95` for every window. A $500K package gets sold based on inflated scores. Post-delivery video verification shows actual visibility was 50-60. Sponsor demands make-good refund. **Model credibility destroyed permanently.**

**The Fix**: Multi-layered validation with provenance tracking, score capping, confidence gates, and gaming pattern detection.

---

## Validation Layers

### **Layer 1: Bounds Checking**
Clamps all scores to valid ranges:
- `visibility_score`: 0-100
- `sponsor_fit_score`: 0-100  
- `replay_likelihood`: 0-100
- `minutes_remaining`: 0-20

**Mode**: Non-strict (clamps and warns) by default. Strict mode (raises errors) available for production pipelines.

### **Layer 2: Provenance Tracking**
Every score gets metadata documenting its source:
```python
visibility_score_source: 'computed' | 'user_provided' | 'video_verified' | 'api_import'
validation_timestamp: ISO timestamp
validation_version: 'v2.0_gaming_prevention'
```

**Audit trail**: Full lineage from input to pricing, required for sponsor disputes.

### **Layer 3: Source-Based Capping**
User-provided scores capped until video verification:

| Score Type | User Max | Video-Verified Max | Rationale |
|------------|----------|-------------------|-----------|
| `visibility_score` | **65** | 100 | DED boards typically 40-70 visibility; claiming >85 requires video proof |
| `sponsor_fit_score` | **70** | 100 | Even perfect brand alignment rarely exceeds 85; fit is subjective |
| `replay_likelihood` | No cap | 100 | Computed from game context, not user input |

**Protection**: Prevents "score every window at 95" gaming. Operators must earn high scores via video verification.

### **Layer 4: Tier Confidence Gates**
Premium tiers require minimum confidence scores:

| Tier | Min Confidence | Auto-Downgrade To |
|------|---------------|-------------------|
| Historic | **90** | Iconic |
| Iconic | **85** | Clutch |
| Clutch | **80** | Premium |
| Premium | **70** | Elevated |
| Elevated | **60** | Standard |
| Standard | 0 | N/A |

**Why**: Prevents low-confidence windows from commanding premium pricing. A Clutch window ($40K) must have ≥80% model confidence.

### **Layer 5: Gaming Pattern Detection**
Statistical red flags that indicate score inflation:

#### Red Flag #1: Unrealistic Visibility Distribution
- **Trigger**: >80% of windows have `visibility_score` >85
- **Expected**: <30% (typical DED boards: 40-70 visibility)
- **Action**: Flag batch, require video verification

#### Red Flag #2: Unrealistic Sponsor Fit Distribution  
- **Trigger**: >70% of windows have `sponsor_fit_score` >90
- **Expected**: <20% (even perfect brands rarely exceed 85)
- **Action**: Flag batch, audit fit scoring logic

#### Red Flag #3: Suspicious Tier Distribution
- **Trigger**: <10% Standard tier in batch of 20+ windows
- **Expected**: 25-35% Standard (natural games include mundane moments)
- **Action**: Review tier assignment, check for artificial floor

**Modes**:
- **Strict**: Raises `GamingDetectedError`, blocks batch processing
- **Non-strict** (default): Flags rows with `gaming_detected=True`, continues

---

## Usage

### CLI (Batch Scoring)
```bash
# Automatic validation for all batches
python cli.py batch --input data/windows.csv --output scored.csv

# Output shows validation results:
# 🔒 Running input validation (source: user_provided)...
# ⚠️  Capped 23 user-provided scores to prevent gaming
# ⚠️  12 windows downgraded due to insufficient confidence
```

### Programmatic (Scoring Module)
```python
from src.scoring import calculate_hmvi

# Default: validation enabled, user_provided source
df = calculate_hmvi(df, validate_inputs=True, data_source='user_provided')

# Video-verified data: no capping
df = calculate_hmvi(df, validate_inputs=True, data_source='video_verified')

# Skip validation (NOT RECOMMENDED except for testing)
df = calculate_hmvi(df, validate_inputs=False)
```

### Direct Validation
```python
from src.validation import full_validation_pipeline

df = full_validation_pipeline(
    df,
    strict=False,  # Clamp and warn (default)
    source='user_provided',  # 'computed', 'video_verified', 'api_import'
    enable_gaming_detection=True  # Run statistical checks
)
```

---

## Output Columns Added

After validation, dataframes include:

| Column | Type | Purpose |
|--------|------|---------|
| `visibility_score_source` | string | Data provenance ('user_provided', 'video_verified', etc.) |
| `sponsor_fit_score_source` | string | Data provenance for fit score |
| `replay_likelihood_source` | string | Data provenance for replay score |
| `validation_timestamp` | ISO timestamp | When validation ran |
| `validation_version` | string | Validation rule version (for audit trails) |
| `visibility_score_capped` | boolean | True if score was capped |
| `sponsor_fit_score_capped` | boolean | True if fit was capped |
| `tier_downgraded` | boolean | True if tier downgraded due to low confidence |
| `gaming_detected` | boolean | True if suspicious patterns found |

**Audit requirement**: Include these columns in all sponsor package exports.

---

## Validation Bypass (Emergency Only)

To disable validation (NOT RECOMMENDED):
```python
df = calculate_hmvi(df, validate_inputs=False)
```

**When to use**:
- Internal testing with synthetic data
- Debugging score components
- Performance benchmarking

**NEVER use in production** - one unchecked batch destroys credibility.

---

## Integration with Proof Strength

### Current State (Pre-Validation)
- **Proof Rating**: 3.5/10
- **Blocker**: "Input validation bypass allows gaming: User-provided visibility_score passes through unchecked"

### After Validation Implementation
- **Proof Rating**: 5.0/10 (⬆ +1.5)
- **Unblocked**: Gaming prevention demonstrated, provenance tracked, premium tiers gated
- **Remaining gaps**: Holdout validation, video verification dataset, base price documentation

---

## Testing

### Unit Tests
27 tests covering all validation layers:
```bash
pytest tests/test_validation_gaming.py -v
```

Key test scenarios:
- Bounds clamping for out-of-range scores
- Provenance tracking adds source columns
- User-provided scores capped to 65 (visibility) / 70 (fit)
- Video-verified scores NOT capped
- Tier downgrade when confidence insufficient
- Gaming detection for unrealistic distributions
- Full pipeline integration

### Manual Testing
```bash
# Create test dataset with inflated scores
cat > test_gaming.csv <<EOF
period,score_state,faceoff_zone,strength_state,visibility_score
3,tied,offensive,power_play,95
3,one_goal,offensive,even,92
2,tied,neutral,even,88
EOF

# Run validation
python cli.py batch --input test_gaming.csv --output test_gaming_scored.csv

# Expected output:
# ⚠️  Capped 3 user-provided scores to prevent gaming
# (visibility scores reduced to 65)
```

---

## Operational Guidelines

### For Data Analysts
1. **Always use `data_source='user_provided'`** unless data is video-verified
2. **Review capping warnings** - high cap counts suggest operator training needed
3. **Flag gaming_detected rows** for manual review before sponsor delivery
4. **Archive provenance columns** - required for sponsor disputes

### For Operators (Package Builders)
1. **Accept the 65 cap** for user-provided visibility until video verification
2. **To exceed 65**: Submit video clips showing clear DED logo exposure
3. **Confidence gates are non-negotiable** - Premium+ tiers auto-downgrade if confidence low
4. **Document assumptions** - add notes to provenance tracking

### For Leadership (Proof Reviews)
1. **Require provenance columns** in all proof artifacts
2. **Red flag any batch** with >50% scores capped or gaming_detected
3. **Video verification pipeline** needed to unlock full scoring range
4. **This addresses gaming blocker** - proof credibility improves from 3.5/10 to 5.0/10

---

## Next Steps to 8/10 Proof

With validation implemented (5.0/10), remaining gaps:

1. **Holdout validation** (2-4 weeks) → 7.0/10
   - Split data chronologically, retrain, test out-of-sample
   - Replace "3.2× lift" with honest holdout metrics

2. **Video verification dataset** (1-2 weeks) → 8.0/10
   - Label 200 windows by watching broadcast video
   - Measure actual DED visibility, replay occurrence
   - Prove model predicts sponsor ROI, not just hockey events

3. **Base price documentation** (1 week) → Critical for CFO approval
   - Obtain 3-5 actual TOR DED contract prices
   - Benchmark NBA/MLB dynamic pricing
   - Document $10K justification

4. **Historic tier restructure** (3-5 days) → De-risk revenue claims
   - Collapse into Iconic at 6-8× OR run sponsor pricing survey
   - Add tiered sell-through assumptions

---

## Questions?

- **Technical**: See `src/validation.py` docstrings
- **Operational**: See `docs/EDGE_CASE_PLAYBOOK.md`
- **Business case**: See `EXECUTIVE_SUMMARY.md`

**Philosophy**: Trust, but verify. Every score needs a documented source. Premium pricing requires premium confidence. Gaming prevention is non-negotiable.
