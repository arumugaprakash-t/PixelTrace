# Noise Variance Analyzer - Technical Guide

## Overview

The **Noise Analyzer** detects manual manipulations (cloning, healing, splicing, smoothing) by analyzing **Local Noise Variance** using **SRM (Spatial Rich Model) Filters**.

## Core Principle

### Why Noise Variance Matters

**Natural Camera Noise**:
- All digital cameras have sensor noise (random pixel variations)
- This noise has a **specific statistical pattern** unique to the camera
- Noise is **uniform across the entire image** (at similar ISO/exposure)

**What Editing Tools Do**:
- **Clone Stamp**: Copies noise pattern from one area to another → creates **duplicated noise**
- **Healing Brush**: Smooths/blurs the area → **destroys noise** → lower variance
- **Content-Aware Fill**: AI-generated pixels → **artificial noise** → different statistics
- **Splicing**: Pasting from another image → **mismatched noise patterns**
- **Gaussian Blur**: Smoothing → **reduced noise variance**

**Detection Strategy**:
> Analyze local noise variance across the image. Regions with significantly different noise patterns are likely manipulated.

---

## Technical Implementation

### Step 1: Isolate Noise Using SRM Filters

**What are SRM Filters?**
- High-pass filters used in steganalysis and forgery detection
- Suppress image content (edges, textures) and **isolate noise residuals**
- Designed to be sensitive to subtle pixel-level changes

**Kernels Used**:

**3x3 Basic (Laplacian-like)**:
```
[  0, -1,  0 ]
[ -1,  4, -1 ]
[  0, -1,  0 ]
```

**3x3 Enhanced SRM**:
```
[ -1,  2, -1 ]
[  2, -4,  2 ]
[ -1,  2, -1 ]
```

**5x5 SRM Kernel (Most Robust)**:
```
[ -1,  2, -2,  2, -1 ]
[  2, -6,  8, -6,  2 ]
[ -2,  8,-12,  8, -2 ]
[  2, -6,  8, -6,  2 ]
[ -1,  2, -2,  2, -1 ]
```

**Application**:
```python
noise_residual = cv2.filter2D(grayscale_image, -1, srm_kernel)
```

---

### Step 2: Calculate Local Variance

**Why Local?**
- Global variance would average out localized edits
- Need to check **each region independently**

**Sliding Window Approach**:
- Window size: **25×25 pixels** (configurable)
- For each window, calculate noise variance
- Uses efficient formula: `Var(X) = E[X²] - E[X]²`

**Implementation**:
```python
local_mean = uniform_filter(noise_residual, size=25)
local_mean_sq = uniform_filter(noise_residual**2, size=25)
local_variance = local_mean_sq - local_mean**2
```

---

### Step 3: Statistical Anomaly Detection

**Key Metrics**:

1. **Mean Variance** (`mean_noise_variance`):
   - Average noise variance across entire image
   - Baseline for comparison

2. **Standard Deviation** (`std_noise_variance`):
   - How much variance fluctuates
   - High std = inconsistent noise

3. **Max Deviation** (`max_deviation`):
   - How far the most extreme region deviates from mean
   - **Primary score indicator**

4. **Thresholds**:
   ```python
   threshold_high = mean + (2.0 × std)  # Over-noisy regions
   threshold_low = mean - (2.0 × std)   # Over-smooth regions
   ```

5. **Suspicious Percentage**:
   - % of pixels exceeding thresholds
   - Even 5-10% is highly suspicious

---

### Step 4: Multi-Kernel Analysis

**Why Test Multiple Kernels?**
- Different manipulations show up better with different filters
- 3×3 kernels: faster, good for subtle edits
- 5×5 kernels: more robust, better for splicing

**Strategy**:
- Run analysis with all 3 kernels
- Return the **best (highest score) result**
- Ensures we catch different types of edits

---

## Interpretation Guide

### Scores Explained

| Score Range | Interpretation | Likely Manipulation |
|-------------|----------------|---------------------|
| 0.0 - 0.3 | Low suspicion | Natural camera noise, minimal editing |
| 0.3 - 0.6 | Moderate | Possible healing brush, minor cloning |
| 0.6 - 0.8 | High | Clone stamp, content-aware fill detected |
| 0.8 - 1.0 | Very High | Extensive manipulation, splicing |

### Key Metrics to Watch

#### 1. **Max Deviation**
```
Typical Values:
- Natural images: 5-20
- Minor edits: 30-50
- Heavy manipulation: 100-300+
```

**What it means**:
- How far the worst region deviates from average
- Higher = more suspicious

#### 2. **Suspicious Percentage**
```
Thresholds:
- < 2%: Normal variation
- 2-5%: Investigate further
- 5-10%: Likely edited
- > 10%: Definitely manipulated
```

**What it means**:
- % of image with abnormal noise
- Even small percentages are significant!

#### 3. **Variance Range**
```
Min vs Max Noise Variance:
- Natural: Similar throughout
- Edited: Large gap between min/max
```

---

## What Each Tool Does to Noise

### Clone Stamp Tool
**Effect on Noise**:
- Copies noise pattern from source to target
- Creates **duplicated noise regions**
- Both regions will have **identical variance** (suspicious!)

**Detection**:
```
suspicious_percentage: 8-15%
max_deviation: 50-100
Interpretation: "Regions with duplicated noise patterns"
```

### Healing Brush / Spot Healing
**Effect on Noise**:
- **Smooths the area** → destroys natural noise
- Creates **artificially low variance** regions

**Detection**:
```
suspicious_percentage: 5-10%
max_deviation: 40-80
Variance map: Dark spots (low variance)
```

### Content-Aware Fill (Photoshop)
**Effect on Noise**:
- AI-generated pixels
- **Different noise statistics** than camera
- Often **too smooth** or **too uniform**

**Detection**:
```
suspicious_percentage: 10-20%
max_deviation: 80-150
Regional_variance: High
```

### Splicing (Paste from Another Image)
**Effect on Noise**:
- Different camera = **different noise pattern**
- Even same camera: different ISO/lighting = **different noise**

**Detection**:
```
suspicious_percentage: 15-30%
max_deviation: 100-300
Clear boundaries in variance map
```

### Gaussian Blur / Smoothing
**Effect on Noise**:
- **Drastically reduces noise variance**
- Creates very obvious low-variance regions

**Detection**:
```
suspicious_percentage: 5-15%
max_deviation: 60-120
Heatmap: Large dark (blue) areas
```

---

## Heatmap Interpretation

### Color Coding (COLORMAP_JET)

```
Blue → Cyan → Green → Yellow → Red

Low Variance                 High Variance
(Over-smooth)                (Over-noisy)
```

### What to Look For

**Blue/Dark Cyan Areas**:
- **Low noise variance**
- Possible causes:
  - Healing brush
  - Clone stamp (if source was smoother)
  - Gaussian blur
  - Content-aware fill (sometimes)

**Red/Bright Yellow Areas**:
- **High noise variance**
- Possible causes:
  - Spliced from noisier image
  - Different camera/sensor
  - Artificially added noise (trying to hide edits)

**Uniform Green**:
- **Normal, consistent noise**
- Likely authentic

**Patches of Different Colors**:
- **Inconsistent noise patterns**
- Strong evidence of editing

---

## Limitations & Caveats

### When Noise Analysis Works Well ✅

1. **Original Photos**:
   - Direct from camera
   - Contains natural sensor noise

2. **Manual Editing**:
   - Clone stamp
   - Healing brush
   - Photoshop tools

3. **Simple Splicing**:
   - Pasting from different images

### When It May Fail ❌

1. **Already Compressed Images**:
   - Heavy JPEG compression destroys noise
   - WhatsApp/Instagram already compressed

2. **AI-Generated Images**:
   - No "real" camera noise to begin with
   - Need different detection methods

3. **Sophisticated Attacks**:
   - Attacker adds synthetic noise after editing
   - Noise simulation tools

4. **Low-Light Photos**:
   - High ISO = high noise everywhere
   - Harder to detect localized changes

5. **Uniform Edits**:
   - Brightness/contrast applied to entire image
   - Doesn't create localized variance changes

---

## Advanced Configuration

### Window Size (Default: 25)

```python
NoiseAnalyzer(window_size=25)
```

**Smaller (15-20)**:
- More sensitive to tiny edits
- Better spatial resolution
- More false positives

**Larger (30-40)**:
- Better statistical reliability
- Misses very small edits
- Fewer false positives

### Threshold Factor (Default: 2.0)

```python
NoiseAnalyzer(threshold_factor=2.0)
```

**Lower (1.5)**:
- More sensitive
- Flags more regions as suspicious
- Higher false positive rate

**Higher (2.5-3.0)**:
- Less sensitive
- Only extreme outliers flagged
- More conservative

---

## Example Results

### Natural Image (Unedited)
```json
{
  "score": 0.15,
  "details": {
    "mean_noise_variance": 12.3,
    "max_deviation": 15.8,
    "suspicious_percentage": 1.2,
    "interpretation": "Noise variance appears consistent - likely no cloning/healing detected"
  }
}
```

### Clone Stamp Edit
```json
{
  "score": 0.58,
  "details": {
    "mean_noise_variance": 14.7,
    "max_deviation": 78.2,
    "suspicious_percentage": 8.4,
    "interpretation": "8.4% of image shows abnormal noise patterns. May indicate healing brush or subtle smoothing."
  }
}
```

### Heavy Splicing
```json
{
  "score": 0.82,
  "details": {
    "mean_noise_variance": 16.2,
    "max_deviation": 185.6,
    "suspicious_percentage": 18.7,
    "interpretation": "18.7% suspicious regions with max deviation of 185.6. Strong evidence of splicing."
  }
}
```

---

## Combining with Other Analyzers

### Noise + ELA (Best Combination!)

**Use Both Because**:
- **ELA**: Detects compression inconsistencies
- **Noise**: Detects noise pattern inconsistencies
- **Together**: Very robust detection

**Example Scenario**:
```
Clone Stamp Edit:
- ELA Score: 0.4 (moderate - some compression differences)
- Noise Score: 0.7 (high - noise patterns duplicated)
- Combined: High confidence manipulation
```

### Noise + Metadata

**Cross-Reference**:
- Metadata shows "Photoshop" → expect noise abnormalities
- Metadata missing → if noise is suspicious, likely edited

---

## Testing Recommendations

### Create Test Cases

1. **Original Photo** (should score LOW):
   ```
   Direct from camera, no edits
   Expected: score < 0.3
   ```

2. **Clone Stamp Test**:
   ```
   Use Photoshop clone stamp to copy a region
   Expected: score 0.4-0.7, hot spots visible
   ```

3. **Healing Brush Test**:
   ```
   Remove an object with healing brush
   Expected: score 0.3-0.6, dark spots in heatmap
   ```

4. **Splicing Test**:
   ```
   Paste object from different photo
   Expected: score 0.6-0.9, clear boundaries
   ```

---

## Conclusion

The **Noise Variance Analyzer** is a powerful tool for detecting:
- ✅ Clone stamp artifacts
- ✅ Healing brush smoothing
- ✅ Content-aware fill
- ✅ Spliced regions
- ✅ Over-smoothing/blurring

**Best Results When**:
- Combined with ELA and Metadata analysis
- Applied to original/lightly compressed images
- Looking for manual Photoshop-style edits

**Limitations**:
- Less effective on heavily compressed images
- May miss sophisticated noise-matching attacks
- Requires natural camera noise to be present

**Next Steps**:
1. Upload test images to http://localhost:8000
2. Check Noise Analyzer results
3. Compare heatmap with original image
4. Look for blue (over-smooth) or red (over-noisy) regions
