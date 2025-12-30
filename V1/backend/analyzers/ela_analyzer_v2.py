"""
Enhanced Error Level Analysis (ELA) Analyzer - Version 2

Improved detection of localized manipulations through:
- Percentile-based scoring (detects hot spots)
- Multi-quality level testing
- Regional analysis
- Statistical anomaly detection
"""

import os
import tempfile
from typing import Dict, Optional, Tuple
from pathlib import Path

import numpy as np
from PIL import Image
from scipy import ndimage

from analyzers.base_analyzer import PixelAnalyzer


class ELAAnalyzerV2(PixelAnalyzer):
    """
    Enhanced Error Level Analysis implementation.

    Improvements over V1:
    - Uses percentile analysis to detect localized edits
    - Tests multiple quality levels
    - Detects high-error regions (hot spots)
    - Better scoring for AI-edited images
    """

    def __init__(self, qualities: list = [90, 95, 85], scale: int = 15):
        """
        Initialize enhanced ELA analyzer.

        Args:
            qualities: List of JPEG quality levels to test (default: [90, 95, 85])
            scale: Scaling factor to amplify differences (default: 15)
        """
        self.qualities = qualities
        self.scale = scale

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform enhanced Error Level Analysis on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save the ELA heatmap

        Returns:
            Analysis results with improved scoring
        """
        # Load the original image
        original = Image.open(image_path).convert('RGB')

        # Test multiple quality levels and get the best result
        best_result = None
        best_score = 0.0

        for quality in self.qualities:
            result = self._analyze_at_quality(original, quality, image_path, output_dir)
            if result['score'] > best_score:
                best_score = result['score']
                best_result = result

        return best_result

    def _analyze_at_quality(self, original: Image.Image, quality: int,
                           image_path: str, output_dir: str) -> Dict:
        """
        Analyze image at a specific quality level.

        Args:
            original: PIL Image object
            quality: JPEG quality to use
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Analysis results for this quality level
        """
        # Create temporary file for re-compressed version
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            temp_path = tmp.name

        try:
            # Re-save at specified quality
            original.save(temp_path, 'JPEG', quality=quality)

            # Load the re-compressed version
            compressed = Image.open(temp_path).convert('RGB')

            # Convert to numpy arrays
            original_array = np.array(original, dtype=np.float32)
            compressed_array = np.array(compressed, dtype=np.float32)

            # Calculate absolute difference
            diff = np.abs(original_array - compressed_array)

            # Convert to grayscale for analysis
            diff_gray = np.mean(diff, axis=2)

            # Scale the difference for visualization
            scaled_diff = np.clip(diff * self.scale, 0, 255).astype(np.uint8)
            ela_image = Image.fromarray(scaled_diff)

            # Generate output filename (only save the best one later)
            input_filename = Path(image_path).stem
            output_filename = f"ela_result_{input_filename}_q{quality}.png"
            output_path = os.path.join(output_dir, output_filename)

            # === IMPROVED SCORING ===

            # 1. Basic statistics
            mean_error = np.mean(diff_gray)
            max_error = np.max(diff_gray)
            std_error = np.std(diff_gray)

            # 2. Percentile analysis (detects localized edits!)
            p50 = np.percentile(diff_gray, 50)  # Median
            p75 = np.percentile(diff_gray, 75)
            p90 = np.percentile(diff_gray, 90)
            p95 = np.percentile(diff_gray, 95)
            p99 = np.percentile(diff_gray, 99)

            # 3. Hot spot detection (high-error regions)
            threshold = p75 + (2 * std_error)  # Adaptive threshold
            hot_spots = diff_gray > threshold
            hot_spot_percentage = (np.sum(hot_spots) / diff_gray.size) * 100

            # 4. Edge analysis (detect editing boundaries)
            edges = ndimage.sobel(diff_gray)
            edge_intensity = np.mean(edges)

            # 5. Regional variance (inconsistent compression)
            # Divide image into blocks and check variance
            block_size = 64
            regional_scores = self._analyze_blocks(diff_gray, block_size)
            regional_variance = np.std(regional_scores)

            # === CALCULATE FINAL SCORE ===
            score = self._calculate_enhanced_score(
                mean_error=mean_error,
                p90=p90,
                p95=p95,
                p99=p99,
                hot_spot_percentage=hot_spot_percentage,
                std_error=std_error,
                edge_intensity=edge_intensity,
                regional_variance=regional_variance
            )

            # Save the ELA heatmap (Only if output dir is provided)
            if output_dir:
                ela_image.save(output_path)
            else:
                output_path = None

            return {
                'score': float(score),
                'module_name': self.get_analyzer_name(),
                'evidence_path': output_path,
                'details': {
                    'quality_tested': quality,
                    'mean_error_level': float(mean_error),
                    'max_error_level': float(max_error),
                    'std_error_level': float(std_error),
                    'p50_error': float(p50),
                    'p75_error': float(p75),
                    'p90_error': float(p90),
                    'p95_error': float(p95),
                    'p99_error': float(p99),
                    'hot_spot_percentage': float(hot_spot_percentage),
                    'edge_intensity': float(edge_intensity),
                    'regional_variance': float(regional_variance),
                    'scale_factor': self.scale,
                    'interpretation': self._interpret_score(score, hot_spot_percentage)
                }
            }

        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def _analyze_blocks(self, diff_gray: np.ndarray, block_size: int) -> list:
        """
        Divide image into blocks and analyze each block.

        Args:
            diff_gray: Grayscale difference array
            block_size: Size of blocks to analyze

        Returns:
            List of block scores
        """
        h, w = diff_gray.shape
        block_scores = []

        for y in range(0, h - block_size, block_size):
            for x in range(0, w - block_size, block_size):
                block = diff_gray[y:y+block_size, x:x+block_size]
                block_score = np.mean(block)
                block_scores.append(block_score)

        return block_scores

    def _calculate_enhanced_score(self, mean_error: float, p90: float, p95: float,
                                 p99: float, hot_spot_percentage: float,
                                 std_error: float, edge_intensity: float,
                                 regional_variance: float) -> float:
        """
        Calculate enhanced manipulation score using multiple factors.

        Args:
            mean_error: Mean error level
            p90, p95, p99: Error level percentiles
            hot_spot_percentage: Percentage of hot spot pixels
            std_error: Standard deviation of errors
            edge_intensity: Edge detection intensity
            regional_variance: Variance across regions

        Returns:
            Score from 0.0 to 1.0
        """
        score = 0.0

        # Factor 1: High percentile errors (detects localized edits!)
        # If p95 or p99 are high, there are suspicious regions
        if p95 > 30:
            score += 0.25
        if p99 > 50:
            score += 0.25

        # Factor 2: Hot spot percentage
        # Even 1-5% hot spots can indicate manipulation
        if hot_spot_percentage > 1.0:
            score += 0.15
        if hot_spot_percentage > 3.0:
            score += 0.15
        if hot_spot_percentage > 5.0:
            score += 0.10

        # Factor 3: High standard deviation (inconsistent compression)
        if std_error > 8:
            score += 0.10
        if std_error > 12:
            score += 0.10

        # Factor 4: Edge intensity (editing boundaries)
        if edge_intensity > 3.0:
            score += 0.10

        # Factor 5: Regional variance (patchy editing)
        if regional_variance > 4.0:
            score += 0.10

        # Factor 6: Overall mean (still useful)
        if mean_error > 15:
            score += 0.05

        return min(score, 1.0)

    def _interpret_score(self, score: float, hot_spot_percentage: float) -> str:
        """
        Provide human-readable interpretation.

        Args:
            score: The calculated ELA score
            hot_spot_percentage: Percentage of hot spot pixels

        Returns:
            Interpretation string
        """
        if score < 0.3:
            if hot_spot_percentage > 2.0:
                return f"Low overall score BUT {hot_spot_percentage:.1f}% hot spots detected - possible localized editing"
            return "Low manipulation likelihood - compression artifacts appear uniform"
        elif score < 0.6:
            return f"Moderate manipulation likelihood - {hot_spot_percentage:.1f}% suspicious regions detected"
        elif score < 0.8:
            return f"High manipulation likelihood - {hot_spot_percentage:.1f}% of image shows significant compression inconsistencies"
        else:
            return f"Very high manipulation likelihood - {hot_spot_percentage:.1f}% hot spots with extreme error levels"
