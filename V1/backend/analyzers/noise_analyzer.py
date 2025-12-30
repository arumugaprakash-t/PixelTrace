"""
Noise Variance Analyzer Module

Detects manual manipulations (splicing, cloning, healing, blurring) by analyzing
Local Noise Variance using SRM (Spatial Rich Model) Filters.

Key Principle:
- Natural camera sensors add specific noise patterns
- Editing tools (clone stamp, healing brush, blur) DESTROY these patterns
- Analyzing local noise variance reveals manipulated regions
"""

import os
import uuid
from typing import Dict, Optional, Tuple
from pathlib import Path

import numpy as np
import cv2
from scipy import ndimage
from scipy.ndimage import uniform_filter

from analyzers.base_analyzer import PixelAnalyzer


class NoiseAnalyzer(PixelAnalyzer):
    """
    Analyzes local noise variance to detect manual manipulations.

    Detects:
    - Clone stamp artifacts
    - Healing brush smoothing
    - Content-aware fill
    - Spliced regions with different noise characteristics
    - Over-smoothed/blurred areas
    """

    def __init__(self, window_size: int = 25, threshold_factor: float = 2.0):
        """
        Initialize Noise Analyzer.

        Args:
            window_size: Size of sliding window for local variance (default: 25)
            threshold_factor: Multiplier for standard deviation threshold (default: 2.0)
        """
        self.window_size = window_size
        self.threshold_factor = threshold_factor

        # Define SRM filter kernels
        self.kernels = self._define_srm_kernels()

    def _define_srm_kernels(self) -> Dict[str, np.ndarray]:
        """
        Define SRM (Spatial Rich Model) filter kernels.

        These high-pass filters suppress image content and isolate noise.

        Returns:
            Dictionary of named kernels
        """
        kernels = {}

        # 3x3 Basic high-pass (Laplacian-like)
        kernels['basic_3x3'] = np.array([
            [0, -1, 0],
            [-1, 4, -1],
            [0, -1, 0]
        ], dtype=np.float32)

        # 3x3 Enhanced SRM kernel
        kernels['srm_3x3'] = np.array([
            [-1, 2, -1],
            [2, -4, 2],
            [-1, 2, -1]
        ], dtype=np.float32)

        # 5x5 SRM kernel (more robust)
        kernels['srm_5x5'] = np.array([
            [-1, 2, -2, 2, -1],
            [2, -6, 8, -6, 2],
            [-2, 8, -12, 8, -2],
            [2, -6, 8, -6, 2],
            [-1, 2, -2, 2, -1]
        ], dtype=np.float32)

        # Normalize kernels
        for name in kernels:
            kernels[name] = kernels[name] / np.sum(np.abs(kernels[name]))

        return kernels

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform noise variance analysis on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save noise variance heatmap

        Returns:
            Analysis results with score, heatmap path, and statistics
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)

        # Apply multiple SRM filters and analyze
        best_result = None
        best_score = 0.0

        for kernel_name, kernel in self.kernels.items():
            result = self._analyze_with_kernel(
                gray, kernel, kernel_name, image_path, output_dir
            )

            if result['score'] > best_score:
                best_score = result['score']
                best_result = result

        return best_result

    def _analyze_with_kernel(self, gray: np.ndarray, kernel: np.ndarray,
                            kernel_name: str, image_path: str,
                            output_dir: str) -> Dict:
        """
        Analyze image with a specific SRM kernel.

        Args:
            gray: Grayscale image array
            kernel: SRM filter kernel
            kernel_name: Name of the kernel
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Analysis results for this kernel
        """
        # Step 1: Apply SRM filter to isolate noise
        noise_residual = cv2.filter2D(gray, -1, kernel)

        # Take absolute value (we care about noise magnitude)
        noise_residual = np.abs(noise_residual)

        # Step 2: Calculate local variance using sliding window
        local_variance = self._compute_local_variance(noise_residual)

        # Step 3: Statistical analysis
        mean_variance = np.mean(local_variance)
        std_variance = np.std(local_variance)
        max_variance = np.max(local_variance)
        min_variance = np.min(local_variance)

        # Step 4: Detect anomalous regions
        # Regions with variance significantly different from mean
        threshold_high = mean_variance + (self.threshold_factor * std_variance)
        threshold_low = max(0, mean_variance - (self.threshold_factor * std_variance))

        # Find suspicious regions (both too smooth AND too noisy)
        suspicious_high = local_variance > threshold_high  # Over-noisy (splicing)
        suspicious_low = local_variance < threshold_low    # Over-smooth (cloning/healing)

        suspicious_pixels = suspicious_high | suspicious_low
        suspicious_percentage = (np.sum(suspicious_pixels) / suspicious_pixels.size) * 100

        # Step 5: Calculate max deviation score
        deviation_high = max_variance - mean_variance
        deviation_low = mean_variance - min_variance
        max_deviation = max(deviation_high, deviation_low)

        # Normalize max deviation to 0-1 score
        # Typical camera noise variance: 5-20
        # Manipulated regions can deviate by 50-200+
        score = min(max_deviation / 100.0, 1.0)

        # Step 6: Create visualization heatmap
        heatmap_path = self._create_heatmap(
            local_variance, image_path, output_dir, kernel_name
        )

        return {
            'score': float(score),
            'module_name': self.get_analyzer_name(),
            'evidence_path': heatmap_path,
            'details': {
                'kernel_used': kernel_name,
                'mean_noise_variance': float(mean_variance),
                'std_noise_variance': float(std_variance),
                'max_noise_variance': float(max_variance),
                'min_noise_variance': float(min_variance),
                'max_deviation': float(max_deviation),
                'suspicious_percentage': float(suspicious_percentage),
                'threshold_high': float(threshold_high),
                'threshold_low': float(threshold_low),
                'window_size': self.window_size,
                'interpretation': self._interpret_score(
                    score, suspicious_percentage, max_deviation
                )
            }
        }

    def _compute_local_variance(self, noise_residual: np.ndarray) -> np.ndarray:
        """
        Compute local variance using sliding window.

        This is memory-efficient and uses the formula:
        Var(X) = E[X²] - E[X]²

        Args:
            noise_residual: Noise residual array

        Returns:
            Local variance map
        """
        # Calculate local mean using uniform filter
        local_mean = uniform_filter(noise_residual, size=self.window_size, mode='reflect')

        # Calculate local mean of squares
        local_mean_sq = uniform_filter(noise_residual**2, size=self.window_size, mode='reflect')

        # Variance = E[X²] - E[X]²
        local_variance = local_mean_sq - local_mean**2

        # Ensure non-negative (numerical errors can cause tiny negatives)
        local_variance = np.maximum(local_variance, 0)

        return local_variance

    def _create_heatmap(self, local_variance: np.ndarray, image_path: str,
                       output_dir: str, kernel_name: str) -> str:
        """
        Create visualization heatmap of noise variance.

        Args:
            local_variance: Local variance array
            image_path: Original image path
            output_dir: Output directory
            kernel_name: Name of kernel used

        Returns:
            Path to saved heatmap
        """
        # Normalize variance to 0-255 for visualization
        variance_normalized = cv2.normalize(
            local_variance, None, 0, 255, cv2.NORM_MINMAX
        ).astype(np.uint8)

        # Apply color map (jet colormap: blue=low, red=high)
        heatmap = cv2.applyColorMap(variance_normalized, cv2.COLORMAP_JET)

        if output_dir:
            # Generate unique filename
            input_filename = Path(image_path).stem
            unique_id = str(uuid.uuid4())[:8]
            output_filename = f"noise_map_{input_filename}_{unique_id}.png"
            output_path = os.path.join(output_dir, output_filename)

            # Save heatmap
            cv2.imwrite(output_path, heatmap)
            return output_path
        
        return None

    def _interpret_score(self, score: float, suspicious_percentage: float,
                        max_deviation: float) -> str:
        """
        Provide human-readable interpretation.

        Args:
            score: The calculated score
            suspicious_percentage: Percentage of suspicious pixels
            max_deviation: Maximum deviation from mean

        Returns:
            Interpretation string
        """
        if score < 0.3:
            if suspicious_percentage > 5.0:
                return f"Low score but {suspicious_percentage:.1f}% pixels show noise inconsistencies - possible minor editing"
            return "Noise variance appears consistent - likely no cloning/healing detected"

        elif score < 0.6:
            interpretation = f"Moderate manipulation likelihood - {suspicious_percentage:.1f}% of image shows abnormal noise patterns. "
            if max_deviation > 50:
                interpretation += "Significant deviation detected (possible splicing or cloning)."
            else:
                interpretation += "May indicate healing brush or subtle smoothing."
            return interpretation

        elif score < 0.8:
            return f"High manipulation likelihood - {suspicious_percentage:.1f}% suspicious regions with max deviation of {max_deviation:.1f}. Strong evidence of cloning, healing, or splicing."

        else:
            return f"Very high manipulation likelihood - {suspicious_percentage:.1f}% of image exhibits severe noise inconsistencies (max deviation: {max_deviation:.1f}). Likely extensive use of clone stamp, healing brush, or content-aware fill."
