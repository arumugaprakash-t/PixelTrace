# PixelTrace Verdict & Risk Engine Documentation

## Overview

The Verdict & Risk Engine is a sophisticated scoring system that aggregates results from all forensic analyzers and provides a **unified risk score (0-100)** and **clear verdict** for end users.

Previously, users had to interpret 7 different scores from different analyzers. Now, they get a **single, actionable verdict** with clear explanations.

---

## Architecture

### Weighted Tiered Risk Assessment

The engine uses a **3-tier weighted scoring system** that prioritizes evidence quality:

```
TIER 1: Hard Evidence (Clone Detection, Metadata)
  ├── Highest weight
  └── Definitive proof of manipulation

TIER 2: AI Detection (Deep Learning Models)
  ├── Moderate-high weight
  └── High confidence indicators

TIER 3: Statistical Corroboration (ELA, Noise, PCA)
  ├── Corroborative weight
  └── Multiple indicators increase confidence
```

---

## Scoring Algorithm

### Tier 1: Hard Evidence (Max: 130 points)

**Clone Detection (Copy-Move Forgery)**:
- `> 5 matches` → **+100 points** (CRITICAL - Smoking gun)
- `1-5 matches` → **+20 points** (Minor indicators)

**Metadata Analysis**:
- Editing software detected (Photoshop/GIMP/etc.) → **+30 points**
- Missing EXIF data → Trigger recorded (low weight, informational)

### Tier 2: AI Detection (Max: 85 points)

**AI Generation Detection**:
- `score > 0.8` → **+60 points** (High confidence AI-generated)
- `score > 0.5` → **+25 points** (Moderate confidence)

**Splicing Detection**:
- `score > 0.8` → **+40 points** (High confidence splicing)
- `score > 0.5` → **+20 points** (Moderate confidence)

### Tier 3: Statistical Corroboration (Max: 40 points)

**Cross-Validation Logic**:
- **2+ analyzers** with `score > 0.6` → **+40 points** (Strong corroboration)
- **1 analyzer** with `score > 0.6` → **+10 points** (Possible outlier)

Statistical analyzers checked:
- ELAAnalyzerV2 (compression artifacts)
- NoiseAnalyzer (noise inconsistencies)
- PCAAnalyzer (statistical anomalies)

**Total Maximum**: 100 points (capped)

---

## Verdict Thresholds

| Risk Score | Verdict | Color | Meaning |
|-----------|---------|-------|---------|
| **0-39** | Likely Authentic | 🟢 Green | Low manipulation indicators |
| **40-79** | Suspicious / Inconclusive | 🟠 Orange | Moderate indicators, inconclusive |
| **80-100** | Likely Manipulated | 🔴 Red | High confidence forgery |

---

## Output Format

The verdict engine returns a comprehensive result:

```json
{
  "score": 65,
  "text": "Suspicious / Inconclusive",
  "color": "orange",
  "triggers": [
    "Editing software detected: Adobe Photoshop",
    "Multiple statistical anomalies detected: ELA, Noise (2 indicators)",
    "EXIF metadata stripped (common in social media images)"
  ],
  "breakdown": {
    "tier1_hard_evidence": 30,
    "tier2_ai_detection": 0,
    "tier3_statistical": 40
  },
  "confidence": "Moderate Confidence",
  "recommendation": "This image shows some suspicious indicators. Exercise caution...",
  "methodology": "Weighted Tiered Risk Assessment (Tier 1: Hard Evidence, Tier 2: AI Detection, Tier 3: Statistical Corroboration)"
}
```

---

## Frontend Display

The verdict is displayed as a **Cyberpunk-style System Alert** with:

### Components

1. **Header**
   - Verdict icon (✓/⚠/✗)
   - "FORENSIC VERDICT" label
   - Confidence level badge

2. **Main Display**
   - Large risk score (0-100)
   - Verdict text with color coding
   - Animated progress bar with thresholds

3. **Triggers Section**
   - List of all detection triggers
   - Clear explanations for each flag
   - Total count badge

4. **Scoring Breakdown**
   - Tier 1: Hard Evidence (X points)
   - Tier 2: AI Detection (X points)
   - Tier 3: Statistical (X points)

5. **Recommendation**
   - Actionable advice based on risk level
   - Clear guidance for users

---

## Example Scenarios

### Scenario 1: Authentic Image (Score: 10)
```
Triggers:
- No significant manipulation indicators detected

Breakdown:
- Tier 1: 0 pts
- Tier 2: 0 pts
- Tier 3: 10 pts (single statistical outlier)

Verdict: Likely Authentic (Green)
Recommendation: Standard verification practices recommended
```

### Scenario 2: Social Media Image (Score: 35)
```
Triggers:
- EXIF metadata stripped (common in social media images)
- Statistical anomaly in ELA (possible outlier)

Breakdown:
- Tier 1: 0 pts (no editing software detected)
- Tier 2: 25 pts (moderate AI generation indicators)
- Tier 3: 10 pts

Verdict: Likely Authentic (Green)
Recommendation: Low indicators, likely compression artifacts
```

### Scenario 3: Edited Photo (Score: 70)
```
Triggers:
- Editing software detected: Adobe Photoshop
- Multiple statistical anomalies: ELA, Noise (2 indicators)
- Timestamp mismatch

Breakdown:
- Tier 1: 30 pts (Photoshop signature)
- Tier 2: 0 pts
- Tier 3: 40 pts (corroborated statistical evidence)

Verdict: Suspicious / Inconclusive (Orange)
Recommendation: Exercise caution and verify source
```

### Scenario 4: AI-Generated Image (Score: 85)
```
Triggers:
- AI generation detected (confidence: 89.2%) - Possible Midjourney/DALL-E
- Multiple statistical anomalies: ELA, Noise, PCA (3 indicators)

Breakdown:
- Tier 1: 0 pts
- Tier 2: 60 pts (high confidence AI)
- Tier 3: 25 pts

Verdict: Likely Manipulated (Red)
Recommendation: Strong indicators of manipulation. Further investigation recommended.
```

### Scenario 5: Clone Forgery (Score: 100)
```
Triggers:
- CRITICAL: Copy-move forgery detected (12 duplicate regions found)
- Editing software detected: GIMP

Breakdown:
- Tier 1: 100 pts (smoking gun + editing software)
- Tier 2: 0 pts
- Tier 3: 0 pts

Verdict: Likely Manipulated (Red)
Recommendation: Definitive manipulation evidence. Do not use this image.
```

---

## Integration Points

### Backend (`pixel_trace_engine.py`)
```python
from verdict_engine import VerdictEngine

# After all analyzers run
verdict = VerdictEngine.calculate_verdict(analyzer_results)

# Add to summary
results['summary']['risk_score'] = verdict['score']
results['summary']['risk_verdict'] = verdict['text']
results['summary']['triggers'] = verdict['triggers']
# ... etc
```

### Frontend (`client.js`)
```javascript
// Render verdict before analyzer cards
renderVerdict(results.summary);

// Function creates cyberpunk-styled verdict box
// with color-coded display, triggers, breakdown
```

### API Response
```json
{
  "summary": {
    "risk_score": 65,
    "risk_verdict": "Suspicious / Inconclusive",
    "risk_color": "orange",
    "triggers": [...],
    "breakdown": {...},
    "confidence": "Moderate Confidence",
    "recommendation": "...",

    // Legacy fields (backward compatibility)
    "overall_score": 0.45,
    "verdict": "SUSPICIOUS - Moderate manipulation indicators detected"
  }
}
```

---

## Design Philosophy

### Why Weighted Tiers?

1. **Hard Evidence > Statistical Anomalies**
   - Clone detection (copy-move) is definitive proof
   - Editing software signatures are strong indicators
   - These deserve highest weight

2. **AI Models = High Confidence**
   - Deep learning models trained on millions of images
   - High accuracy for specific forgery types
   - Deserve moderate-high weight

3. **Statistical Methods = Corroborative**
   - ELA, Noise, PCA can have false positives
   - Multiple indicators together = strong evidence
   - Single outlier = low weight

### Why 0-100 Scale?

- **Intuitive**: Users understand percentage-like scores
- **Granular**: Enough resolution to distinguish risk levels
- **Standardized**: Common scoring system across industries

### Why 3 Thresholds?

- **0-39 (Green)**: Low risk, likely safe to use
- **40-79 (Orange)**: Caution zone, needs verification
- **80-100 (Red)**: High risk, avoid using

Clear, actionable categories for decision-making.

---

## Confidence Levels

Based on final score:

| Score | Confidence |
|-------|-----------|
| 90-100 | Very High Confidence |
| 70-89 | High Confidence |
| 50-69 | Moderate Confidence |
| 30-49 | Low Confidence |
| 0-29 | Very Low Confidence |

---

## Customization

### Adjusting Weights

Edit `backend/verdict_engine.py`:

```python
class VerdictEngine:
    # Modify these constants
    WEIGHT_CLONE_CRITICAL = 100  # Clone detection
    WEIGHT_EDITING_SOFTWARE = 30  # Metadata editing signature
    WEIGHT_AI_GENERATION = 60     # AI detection
    WEIGHT_SPLICING_HIGH = 40     # Splicing detection
    WEIGHT_STATISTICAL_CORROBORATION = 40  # Multiple stats
    WEIGHT_STATISTICAL_SINGLE = 10  # Single outlier
```

### Adjusting Thresholds

```python
class VerdictEngine:
    # Modify verdict boundaries
    THRESHOLD_AUTHENTIC = 39   # 0-39 = Green
    THRESHOLD_SUSPICIOUS = 79  # 40-79 = Orange
                              # 80-100 = Red
```

---

## Best Practices

### For Users

1. **Check Triggers**: Understand WHY the verdict was reached
2. **Review Breakdown**: See which tiers contributed most
3. **Use Confidence**: Factor in the confidence level
4. **Read Recommendation**: Follow the actionable advice

### For Developers

1. **Trust the Weights**: They're based on forensic research
2. **Test Edge Cases**: Social media images, screenshots, etc.
3. **Monitor False Positives**: Adjust weights if needed
4. **Log Verdicts**: Track performance over time

---

## Future Enhancements

Potential improvements:

1. **Machine Learning Calibration**
   - Train a meta-model to optimize weights
   - Learn from user feedback

2. **Contextual Adjustments**
   - Different weights for different image types
   - Social media vs. forensic evidence

3. **Explainable AI**
   - Visual heatmaps for verdict triggers
   - Region-specific risk scores

4. **Custom Profiles**
   - User-defined weight profiles
   - Industry-specific configurations

---

## Technical Notes

- **Thread-Safe**: All methods are static, no shared state
- **Fast**: O(n) complexity, n = number of analyzers
- **Extensible**: Easy to add new tiers or weights
- **Backward Compatible**: Legacy scores still available

---

## Support

For questions or issues:
- Check the verdict breakdown in the UI
- Review the triggers list for explanations
- Consult this guide for weight logic
- Test with known authentic/manipulated images

---

**Built with 20 years of Image Forensics expertise.**
