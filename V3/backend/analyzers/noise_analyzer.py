"""
Noise Analysis Analyzer

Detects inconsistent noise patterns indicating image manipulation.
Editing tools (clone stamp, healing brush) often create unnaturally smooth regions.
"""

import os
import numpy as np
import cv2
from typing import Dict, Optional
from .base_analyzer import ForensicAnalyzer


class NoiseAnalyzer(ForensicAnalyzer):
    """
    Detects manipulation by analyzing noise inconsistencies.

    Natural images have consistent noise. Edited regions often have:
    - Lower noise (healing brush, clone stamp)
    - Different noise distribution (spliced from another image)
    - Unnatural smoothing
    """

    def __init__(self, window_size=25, threshold_factor=2.0):
        """
        Initialize Noise Analyzer.

        Args:
            window_size: Size of sliding window for local noise analysis
            threshold_factor: Multiplier for standard deviation threshold
        """
        self.window_size = window_size
        self.threshold_factor = threshold_factor

    def analyze(self, image_path: str, output_dir: Optional[str] = None) -> Dict:
        """Analyze noise patterns in image."""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to load image: {image_path}")

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)

            # Compute local noise variance map
            noise_map = self._compute_noise_variance(gray)

            # Find suspicious regions (outliers)
            suspicious_regions = self._find_anomalies(noise_map)

            # Calculate score
            score, confidence = self._calculate_score(noise_map, suspicious_regions)

            # Generate heatmap
            evidence_path = None
            if output_dir:
                evidence_path = self._generate_heatmap(
                    image, noise_map, suspicious_regions, image_path, output_dir
                )

            return {
                'score': score,
                'confidence': confidence,
                'evidence': evidence_path,
                'details': {
                    'method': 'Noise Variance Analysis',
                    'suspicious_regions': len(suspicious_regions),
                    'avg_noise_variance': float(np.mean(noise_map)),
                    'noise_std': float(np.std(noise_map)),
                    'interpretation': self._interpret_score(score, len(suspicious_regions))
                }
            }

        except Exception as e:
            return {
                'score': 0.0,
                'confidence': 'Error',
                'evidence': None,
                'details': {'error': str(e)}
            }

    def _compute_noise_variance(self, gray_image: np.ndarray) -> np.ndarray:
        """
        Compute local noise variance using sliding window.

        Returns variance map highlighting noise inconsistencies.
        """
        h, w = gray_image.shape
        noise_map = np.zeros_like(gray_image)

        half_window = self.window_size // 2

        for y in range(half_window, h - half_window):
            for x in range(half_window, w - half_window):
                # Extract window
                window = gray_image[
                    y - half_window:y + half_window + 1,
                    x - half_window:x + half_window + 1
                ]

                # Calculate local variance
                noise_map[y, x] = np.var(window)

        return noise_map

    def _find_anomalies(self, noise_map: np.ndarray) -> list:
        """Find regions with abnormal noise levels."""
        # Calculate global statistics
        mean_noise = np.mean(noise_map)
        std_noise = np.std(noise_map)

        # Threshold for outliers
        lower_threshold = mean_noise - self.threshold_factor * std_noise
        upper_threshold = mean_noise + self.threshold_factor * std_noise

        # Find suspicious pixels
        anomalies_low = noise_map < lower_threshold  # Too smooth
        anomalies_high = noise_map > upper_threshold  # Too noisy

        # Count regions
        num_low = np.sum(anomalies_low)
        num_high = np.sum(anomalies_high)

        suspicious = []
        if num_low > 0:
            suspicious.append({
                'type': 'low_noise',
                'count': int(num_low),
                'description': 'Unnaturally smooth regions (possible cloning/healing)'
            })
        if num_high > 0:
            suspicious.append({
                'type': 'high_noise',
                'count': int(num_high),
                'description': 'Excessive noise (possible splicing/compression mismatch)'
            })

        return suspicious

    def _calculate_score(self, noise_map: np.ndarray, suspicious_regions: list) -> tuple:
        """Calculate tampering score based on noise analysis."""
        # Calculate coefficient of variation (std/mean)
        mean_noise = np.mean(noise_map)
        std_noise = np.std(noise_map)

        if mean_noise > 0:
            cv = std_noise / mean_noise
        else:
            cv = 0

        # High CV = inconsistent noise = likely tampered
        # Typical authentic images: CV < 0.8
        # Tampered images: CV > 1.2

        if cv > 1.5:
            score = 0.9
            confidence = 'High'
        elif cv > 1.0:
            score = 0.7
            confidence = 'Medium'
        elif cv > 0.8:
            score = 0.5
            confidence = 'Medium'
        else:
            score = 0.2
            confidence = 'Low'

        # Adjust based on number of suspicious regions
        if len(suspicious_regions) >= 2:
            score = min(score + 0.1, 1.0)

        return float(score), confidence

    def _generate_heatmap(self, original: np.ndarray, noise_map: np.ndarray,
                          suspicious_regions: list, image_path: str, output_dir: str) -> str:
        """Generate visual heatmap of noise distribution."""
        # Normalize noise map to 0-255
        noise_normalized = cv2.normalize(noise_map, None, 0, 255, cv2.NORM_MINMAX).astype(np.uint8)

        # Apply color map
        heatmap = cv2.applyColorMap(noise_normalized, cv2.COLORMAP_JET)

        # Blend with original
        original_resized = cv2.resize(original, (noise_map.shape[1], noise_map.shape[0]))
        blended = cv2.addWeighted(original_resized, 0.4, heatmap, 0.6, 0)

        # Add text
        text = f"Suspicious Regions: {len(suspicious_regions)}"
        cv2.putText(blended, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                   1, (255, 255, 255), 2, cv2.LINE_AA)

        # Save
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        output_path = os.path.join(output_dir, f'noise_{base_name}.jpg')
        cv2.imwrite(output_path, blended)

        return output_path

    def _interpret_score(self, score: float, suspicious_count: int) -> str:
        """Generate human-readable interpretation."""
        if score > 0.7:
            return f"HIGH inconsistency detected. {suspicious_count} suspicious noise patterns suggest editing tools were used."
        elif score > 0.4:
            return f"MODERATE noise inconsistency. {suspicious_count} regions show abnormal noise distribution."
        else:
            return "LOW inconsistency. Noise patterns appear natural and consistent across image."
