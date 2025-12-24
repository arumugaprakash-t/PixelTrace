# Clone Detection (Copy-Move Forgery) - Technical Guide

## Overview

The **Clone Analyzer** detects **copy-move forgery** where regions of an image have been duplicated to hide objects, remove elements, or alter the scene composition.

This technique is **deterministic** (unlike statistical noise analysis) and has **fewer false positives** on textured images like nature photos.

## What is Copy-Move Forgery?

### Definition
**Copy-Move Forgery**: Copying a region from one part of an image and pasting it to another part of the **same image**.

### Common Use Cases

| Manipulation | Purpose | Example |
|--------------|---------|---------|
| **Object Removal** | Hide unwanted elements | Clone background over a person |
| **Object Duplication** | Add more instances | Copy a bird to make a flock |
| **Scene Alteration** | Change composition | Clone grass to hide a path |
| **Evidence Tampering** | Forensic fraud | Duplicate/remove crime scene evidence |

### Why Clone Detection Matters

Traditional editing tools like "Clone Stamp" in Photoshop work by:
1. Selecting a source region
2. "Painting" it onto a target region
3. The result: **two identical or very similar regions** in the image

**Our detector finds these duplicated regions!**

---

## Technical Implementation

### Algorithm: ORB + Feature Matching

**Why ORB?**
- **ORB** (Oriented FAST and Rotated BRIEF)
- **Patent-free** (unlike SIFT which has licensing issues)
- **Fast** computation
- **Robust** to rotation, scaling, and minor transformations

**Alternative**: SIFT is more accurate but slower and patent-encumbered.

---

### Step-by-Step Process

#### **Step 1: Feature Detection**

```python
orb = cv2.ORB_create(nfeatures=2000)
keypoints, descriptors = orb.detectAndCompute(grayscale_image, None)
```

**What are keypoints?**
- Distinctive points in the image (corners, edges, blobs)
- Each keypoint has a **descriptor** (numerical fingerprint)
- Similar descriptors = similar image regions

**Parameters**:
- `nfeatures=2000`: Detect up to 2000 keypoints
- More features = better detection but slower

---

#### **Step 2: Feature Matching**

```python
bf_matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
matches = bf_matcher.knnMatch(descriptors, descriptors, k=2)
```

**What's happening?**
- Match **each keypoint with every other keypoint**
- Look for similar descriptors (similar regions)
- Use **KNN (k-Nearest Neighbors)** with k=2 for robust matching

**Why k=2?**
- Need 2 nearest matches for **Lowe's ratio test** (next step)

---

#### **Step 3: Lowe's Ratio Test**

```python
for m, n in matches:
    if m.distance < 0.75 * n.distance:
        good_matches.append(m)
```

**Purpose**: Filter out ambiguous matches

**How it works**:
- `m` = best match (smallest distance)
- `n` = second-best match
- If best match is **significantly better** than second-best → keep it
- Threshold: **0.75** (configurable)

**Why this matters**:
- Eliminates matches in repetitive patterns (bricks, tiles)
- Keeps only **distinctive** matches (likely clones)

---

#### **Step 4: Spatial Filtering**

```python
distance = sqrt((pt1_x - pt2_x)² + (pt1_y - pt2_y)²)
if distance >= min_distance:  # Default: 30 pixels
    valid_clone_matches.append(match)
```

**Purpose**: Eliminate false positives from noise/texture

**Criteria**:
1. **Not the same point** (obvious!)
2. **Distance ≥ 30 pixels** (default, configurable)

**Why distance matters**:
- Close matches (< 30px) are likely noise or texture repetition
- **Long-distance matches** = intentional cloning
- Example: Cloning left side to right side = 500+ pixel distance

---

#### **Step 5: Clustering Analysis**

```python
clusters = find_clone_clusters(clone_regions, threshold=50)
```

**Purpose**: Group nearby clones into coherent regions

**Why clusters?**
- Single clone operation creates **many nearby matched keypoints**
- Clustering groups them into **distinct cloned regions**
- Helps identify **number of clone operations**

**Example**:
```
100 matches, 3 clusters = 3 separate clone operations
```

---

#### **Step 6: Visualization**

**Output Image**:
- **Cyan lines**: Connect cloned regions
- **Green circles**: Source keypoints
- **Red circles**: Target (cloned) keypoints
- **Text overlay**: Number of clone matches

**Interpretation**:
- Many lines in one area = concentrated cloning
- Lines across image = long-distance cloning (suspicious!)
- Clustered patterns = systematic manipulation

---

## Scoring System

### Score Calculation

```python
score = f(num_clones, avg_distance, image_size)
```

**Factors**:

1. **Number of Clone Matches**:
   ```
   ≥ 5 matches:  +0.20
   ≥ 10 matches: +0.15
   ≥ 20 matches: +0.15
   ≥ 30 matches: +0.10
   ≥ 50 matches: +0.10
   ```

2. **Relative Clone Distance**:
   ```
   distance > 10% of image diagonal: +0.10
   distance > 20% of image diagonal: +0.10
   distance > 30% of image diagonal: +0.10
   ```

**Maximum Score**: 1.0

---

### Score Interpretation

| Score Range | Likelihood | Interpretation |
|-------------|------------|----------------|
| 0.0 - 0.3 | Low | No cloning OR natural repetitive patterns |
| 0.3 - 0.6 | Moderate | Possible clone stamp or copy-paste |
| 0.6 - 0.8 | High | Strong evidence of copy-move forgery |
| 0.8 - 1.0 | Very High | Extensive systematic cloning detected |

---

## Understanding Results

### Key Metrics

#### 1. **Total Keypoints**
```
Example: 1523 keypoints
```
**What it means**:
- Number of distinctive features found
- More keypoints = more texture/detail in image
- Low keypoints (< 100) = smooth/simple image

#### 2. **Total Matches**
```
Example: 487 matches
```
**What it means**:
- All feature matches before filtering
- Includes noise, textures, and actual clones
- High number = repetitive patterns exist

#### 3. **Valid Clone Matches** ⭐
```
Example: 23 valid matches
```
**Most Important Metric**:
- Matches that passed **all filters**:
  - Lowe's ratio test
  - Spatial distance check (≥ 30px)
- This is the **actual clone count**

**Thresholds**:
```
0-5:   Normal (texture/noise)
5-15:  Investigate (possible cloning)
15-30: Likely cloned
30+:   Definitely cloned
```

#### 4. **Clone Clusters**
```
Example: 2 clusters
```
**What it means**:
- Number of **distinct cloned regions**
- More clusters = multiple clone operations

**Example**:
```
1 cluster:  One cloning operation
3 clusters: Three separate clone stamps
```

#### 5. **Average Clone Distance**
```
Example: 245.3 pixels
```
**What it means**:
- Average distance between cloned regions
- Longer distance = more intentional cloning

**Interpretation**:
```
< 50px:   Might be texture/noise
50-200px: Moderate-distance cloning
200-500px: Long-distance cloning (suspicious!)
> 500px:  Cross-image cloning (very suspicious!)
```

#### 6. **Max Clone Distance**
```
Example: 782.5 pixels
```
**What it means**:
- Furthest clone detected
- Extreme values indicate deliberate manipulation

---

## Visualization Interpretation

### Reading the Clone Map

**Color Coding**:
```
Cyan Lines:   Connect cloned regions
Green Dots:   Source keypoints
Red Dots:     Target (cloned) keypoints
```

### Patterns to Look For

#### **Parallel Lines** (Systematic Cloning)
```
   ------>
   ------>
   ------>
```
**Interpretation**:
- Multiple regions cloned in same direction
- Likely clone stamp used repeatedly
- **High confidence manipulation**

#### **Scattered Lines** (Natural Texture)
```
  -->  <--
    ^
  <--  -->
```
**Interpretation**:
- Random matches in all directions
- Likely natural repetitive patterns (bricks, grass, etc.)
- **Low confidence** (might be false positive)

#### **Clustered Star Pattern**
```
    \  |  /
     \ | /
  ----***----
     / | \
    /  |  \
```
**Interpretation**:
- Many lines converging on one area
- Likely **source** region that was cloned multiple times
- **Very high confidence manipulation**

#### **Long Lines Across Image**
```
Source -----------------------> Target
(left)                          (right)
```
**Interpretation**:
- Long-distance cloning (> 50% of image)
- **Definitely intentional** (not noise)
- **High confidence manipulation**

---

## False Positives: When It Fails

### Natural Repetitive Patterns

**Problem**: Some natural scenes have **legitimate repetitive patterns**

**Examples**:

1. **Brick Walls / Tiles**:
   ```
   [BRICK][BRICK][BRICK][BRICK]
   [BRICK][BRICK][BRICK][BRICK]
   ```
   - All bricks look similar → many matches
   - **Solution**: Check avg_distance and clusters
   - Real clones: longer distances, clustered patterns

2. **Grass / Foliage**:
   ```
   ∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼
   ∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼∼
   ```
   - Grass blades look similar
   - **Solution**: Lowe's ratio test filters most of these
   - Real clones: clearer directional patterns

3. **Fence Posts / Columns**:
   ```
   |  |  |  |  |  |  |
   ```
   - Identical repeated elements
   - **Solution**: Check if matches are evenly spaced
   - Real clones: irregular spacing/positioning

### Mitigation Strategies

**Parameter Tuning**:

1. **Increase `min_distance`**:
   ```python
   CloneAnalyzer(min_distance=50)  # Default: 30
   ```
   - Eliminates short-distance texture matches
   - Focuses on long-distance clones

2. **Decrease `ratio_threshold`**:
   ```python
   CloneAnalyzer(ratio_threshold=0.65)  # Default: 0.75
   ```
   - More strict Lowe's ratio test
   - Keeps only very distinctive matches
   - Fewer false positives but might miss subtle clones

3. **Reduce `nfeatures`**:
   ```python
   CloneAnalyzer(nfeatures=1000)  # Default: 2000
   ```
   - Detect fewer keypoints (only most distinctive)
   - Faster computation
   - Less sensitive but more accurate

---

## Comparison with Other Analyzers

### Clone vs. Noise vs. ELA

| Analyzer | Detects | Best For | Limitations |
|----------|---------|----------|-------------|
| **Clone** | Duplicated regions | Clone stamp, copy-paste | False positives on textures |
| **Noise** | Smooth/inconsistent noise | Healing brush, blur | Fails on compressed images |
| **ELA** | Compression artifacts | Splicing, re-saving | Misses single-compression edits |

### Best Combination Strategy

**Comprehensive Detection**:
```
1. ELA: Check compression inconsistencies
2. Clone: Look for duplicated regions
3. Noise: Verify noise patterns
4. Metadata: Check for editing software

Verdict = Aggregate all scores
```

**Example Scenario**:
```
Removing a person by cloning background:

ELA Score:       0.3 (slight compression at edges)
Clone Score:     0.7 (strong cloning detected)
Noise Score:     0.5 (moderate smoothing)
Metadata Score:  0.8 (Photoshop detected)

Overall:         HIGH CONFIDENCE MANIPULATION
```

---

## Example Results

### Case 1: Natural Texture (False Positive Prevention)

```json
{
  "score": 0.15,
  "details": {
    "total_keypoints": 1842,
    "total_matches": 523,
    "valid_clone_matches": 4,
    "clone_clusters": 2,
    "avg_clone_distance": 18.3,
    "interpretation": "Low score with 4 matches detected - may be natural repetitive patterns (e.g., textures, tiles)"
  }
}
```

**Analysis**:
- Many total matches (523) but few valid (4)
- Short average distance (18.3px)
- **Likely natural texture, not cloning**

---

### Case 2: Moderate Cloning (Clone Stamp)

```json
{
  "score": 0.52,
  "details": {
    "total_keypoints": 1345,
    "total_matches": 234,
    "valid_clone_matches": 18,
    "clone_clusters": 2,
    "avg_clone_distance": 156.7,
    "max_clone_distance": 284.2,
    "interpretation": "Moderate cloning likelihood - 18 clone matches across 2 region(s). Possible use of clone stamp or copy-paste."
  }
}
```

**Analysis**:
- 18 valid matches (significant)
- 2 distinct clusters (2 clone operations)
- Medium distance (156.7px) - intentional
- **Likely used clone stamp tool**

---

### Case 3: Extensive Cloning (Systematic Manipulation)

```json
{
  "score": 0.85,
  "details": {
    "total_keypoints": 1923,
    "total_matches": 687,
    "valid_clone_matches": 67,
    "clone_clusters": 5,
    "avg_clone_distance": 342.8,
    "max_clone_distance": 651.3,
    "interpretation": "Very high cloning likelihood - 67 extensive clone matches across 5 regions. Clear evidence of systematic cloning/duplication."
  }
}
```

**Analysis**:
- 67 valid matches (very high!)
- 5 clusters (multiple clone operations)
- Long distances (342.8px average, 651.3px max)
- **Definite systematic manipulation**

---

## Advanced Configuration

### Parameter Reference

```python
CloneAnalyzer(
    nfeatures=2000,         # Number of ORB features to detect
    ratio_threshold=0.75,   # Lowe's ratio test threshold
    min_distance=30,        # Minimum pixel distance for valid clone
    min_matches=5           # Minimum matches to flag as cloning
)
```

### Tuning Recommendations

**For High-Texture Images** (nature photos, fabrics):
```python
CloneAnalyzer(
    nfeatures=1500,        # Fewer features
    ratio_threshold=0.65,  # Stricter matching
    min_distance=50        # Longer distance required
)
```
- Reduces false positives from textures
- Focuses on clear long-distance clones

**For Low-Texture Images** (portraits, simple scenes):
```python
CloneAnalyzer(
    nfeatures=2500,        # More features
    ratio_threshold=0.80,  # Looser matching
    min_distance=20        # Shorter distance allowed
)
```
- More sensitive detection
- Catches subtle cloning

**For Fast Processing** (real-time, large batches):
```python
CloneAnalyzer(
    nfeatures=1000,        # Minimal features
    ratio_threshold=0.70,  # Moderate strictness
    min_distance=40        # Skip small clones
)
```
- Faster computation
- Less sensitive but adequate for obvious forgeries

---

## Testing Recommendations

### Create Test Cases

1. **Original Photo** (should score LOW):
   ```
   Expected: score < 0.3, few matches
   ```

2. **Clone Stamp Test**:
   - Use Photoshop clone stamp to remove an object
   - Expected: score 0.4-0.7, clear match patterns

3. **Duplicate Object**:
   - Copy-paste a region (e.g., duplicate a bird)
   - Expected: score 0.6-0.9, clustered matches

4. **Texture Photo** (brick wall, grass):
   - Test false positive handling
   - Expected: score < 0.3 (if algorithm works correctly)

---

## Limitations & Future Improvements

### Current Limitations

❌ **Cannot Detect**:
- Rotation > 45° (ORB has limits)
- Extreme scaling (> 2x)
- Clones from **different images** (not copy-move)
- Heavily compressed/blurred clones

❌ **False Positives**:
- Natural repetitive textures (bricks, tiles)
- Symmetrical scenes (reflections)
- Panoramas (stitched images)

### Possible Improvements

1. **Scale-Invariant Matching**:
   - Use SIFT instead of ORB (more robust but slower)

2. **RANSAC Geometric Verification**:
   - Verify spatial consistency of matches
   - Eliminate scattered false positives

3. **Block-Based Matching**:
   - Divide image into blocks
   - Match entire blocks instead of keypoints
   - Better for large cloned regions

4. **Deep Learning**:
   - Use CNN-based clone detection
   - More robust to transformations
   - Examples: BusterNet, ManTra-Net

---

## Conclusion

The **Clone Analyzer** is a powerful, deterministic tool for detecting:
- ✅ Clone stamp manipulation
- ✅ Copy-paste forgery
- ✅ Object duplication/removal
- ✅ Scene composition alterations

**Strengths**:
- Deterministic (not statistical)
- Fewer false positives than noise analysis on textured images
- Visual proof (shows exact cloned regions)
- Fast computation with ORB

**Best Used With**:
- ELA (compression detection)
- Noise Analysis (smoothing detection)
- Metadata (software detection)

**Test It Now**:
1. Go to http://localhost:8000
2. Upload an image
3. Check **CloneAnalyzer** results
4. Look for cyan lines connecting cloned regions!
