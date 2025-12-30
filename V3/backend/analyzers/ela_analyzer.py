"""
Enhanced Error Level Analysis (ELA) Analyzer

Superior to basic ELA implementations with:
- Multiple quality compressions (harder to evade)
- Block-based localization (shows WHERE tampering occurred)
- Statistical scoring (variance-based, not just threshold)
"""

import os
import numpy as np
from PIL import Image
import cv2
from typing import Dict, Optional
from .base_analyzer import ForensicAnalyzer


class ELAAnalyzer(ForensicAnalyzer):
    """
    Enhanced Error Level Analysis for detecting image manipulation.

    Improvements over basic ELA:
    1. Multi-quality analysis (90%, 95%, 85%) - averages results
    2. Block-based analysis - identifies specific suspicious regions
    3. Statistical scoring - uses variance and percentile analysis
    4. Proper heatmap generation with color mapping
    """

    def __init__(self, qualities=[90, 95, 85], scale=15, block_size=16):
        """
        Initialize ELA analyzer.

        Args:
            qualities: List of JPEG quality values to test
            scale: Amplification factor for visualization (default 15)
            block_size: Size of blocks for localized analysis
        """
        self.qualities = qualities
        self.scale = scale
        self.block_size = block_size

    def analyze(self, image_path: str, output_dir: Optional[str] = None) -> Dict:
        """Run ELA analysis on image."""
        try:
            # Load image
            img = Image.open(image_path).convert('RGB')
            img_array = np.array(img)

            # Run ELA for each quality level
            ela_results = []
            for quality in self.qualities:
                ela_map = self._compute_ela(img, quality)
                ela_results.append(ela_map)

            # Average the ELA maps
            avg_ela = np.mean(ela_results, axis=0)

            # Analyze for suspicious regions
            suspicious_blocks = self._find_suspicious_blocks(avg_ela)

            # Calculate score
            score, confidence = self._calculate_score(avg_ela, suspicious_blocks)

            # Generate evidence heatmap
            evidence_path = None
            if output_dir:
                evidence_path = self._generate_heatmap(
                    img_array, avg_ela, suspicious_blocks, output_dir, image_path
                )

            return {
                'score': score,
                'confidence': confidence,
                'evidence': evidence_path,
                'details': {
                    'method': 'Enhanced ELA (Multi-Quality)',
                    'qualities_tested': self.qualities,
                    'suspicious_regions': len(suspicious_blocks),
                    'avg_error_level': float(np.mean(avg_ela)),
                    'max_error_level': float(np.max(avg_ela)),
                    'interpretation': self._interpret_score(score, len(suspicious_blocks))
                }
            }

        except Exception as e:
            return {
                'score': 0.0,
                'confidence': 'Error',
                'evidence': None,
                'details': {'error': str(e)}
            }

    def _compute_ela(self, img: Image.Image, quality: int) -> np.ndarray:
        """Compute ELA map for given quality."""
        # Save to temp buffer with compression
        import io
        buffer = io.BytesIO()
        img.save(buffer, format='JPEG', quality=quality)
        buffer.seek(0)

        # Reload compressed image
        compressed_img = Image.open(buffer).convert('RGB')

        # Calculate pixel differences
        original = np.array(img).astype(np.float32)
        compressed = np.array(compressed_img).astype(np.float32)

        # Compute absolute difference per channel, then average
        diff = np.abs(original - compressed)
        ela_map = np.mean(diff, axis=2)

        return ela_map

    def _find_suspicious_blocks(self, ela_map: np.ndarray) -> list:
        """Identify blocks with unusually high error levels."""
        h, w = ela_map.shape
        suspicious = []

        # Calculate global statistics
        global_mean = np.mean(ela_map)
        global_std = np.std(ela_map)
        threshold = global_mean + 2 * global_std  # 2 sigma threshold

        # Analyze blocks
        for y in range(0, h - self.block_size, self.block_size):
            for x in range(0, w - self.block_size, self.block_size):
                block = ela_map[y:y+self.block_size, x:x+self.block_size]
                block_mean = np.mean(block)

                if block_mean > threshold:
                    suspicious.append({
                        'x': x, 'y': y,
                        'width': self.block_size,
                        'height': self.block_size,
                        'error_level': float(block_mean)
                    })

        return suspicious

    def _calculate_score(self, ela_map: np.ndarray, suspicious_blocks: list) -> tuple:
        """
        Calculate tampering score and confidence.

        Returns:
            (score, confidence) where score is 0.0-1.0
        """
        # Factor 1: Average error level (normalized)
        avg_error = np.mean(ela_map)
        max_expected_error = 15.0  # Typical max for authentic images
        error_score = min(avg_error / max_expected_error, 1.0)

        # Factor 2: Number of suspicious blocks
        total_blocks = (ela_map.shape[0] // self.block_size) * (ela_map.shape[1] // self.block_size)
        if total_blocks > 0:
            suspicious_ratio = len(suspicious_blocks) / total_blocks
        else:
            suspicious_ratio = 0

        # Factor 3: Variance (inconsistent error levels suggest tampering)
        variance_score = min(np.std(ela_map) / 10.0, 1.0)

        # Weighted combination
        score = (
            0.4 * error_score +
            0.4 * suspicious_ratio +
            0.2 * variance_score
        )

        # Determine confidence
        if score > 0.7:
            confidence = 'High'
        elif score > 0.4:
            confidence = 'Medium'
        else:
            confidence = 'Low'

        return float(score), confidence

    def _generate_heatmap(self, original: np.ndarray, ela_map: np.ndarray,
                          suspicious_blocks: list, output_dir: str,
                          image_path: str) -> str:
        """Generate visual heatmap showing ELA results."""
        # Normalize ELA to 0-255
        ela_normalized = np.clip(ela_map * self.scale, 0, 255).astype(np.uint8)

        # Apply color map (COLORMAP_JET for heatmap effect)
        heatmap = cv2.applyColorMap(ela_normalized, cv2.COLORMAP_JET)

        # Overlay suspicious blocks
        overlay = heatmap.copy()
        for block in suspicious_blocks:
            cv2.rectangle(
                overlay,
                (block['x'], block['y']),
                (block['x'] + block['width'], block['y'] + block['height']),
                (0, 0, 255),  # Red rectangle
                2
            )

        # Blend original with heatmap for context
        original_resized = cv2.resize(original, (ela_normalized.shape[1], ela_normalized.shape[0]))
        blended = cv2.addWeighted(original_resized, 0.4, overlay, 0.6, 0)

        # Save
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        output_path = os.path.join(output_dir, f'ela_{base_name}.jpg')
        cv2.imwrite(output_path, blended)

        return output_path

    def _interpret_score(self, score: float, suspicious_count: int) -> str:
        """Generate human-readable interpretation."""
        if score > 0.7:
            return f"HIGH tampering likelihood. {suspicious_count} suspicious regions detected with inconsistent error levels."
        elif score > 0.4:
            return f"MODERATE tampering indicators. {suspicious_count} regions show elevated error levels."
        else:
            return f"LOW tampering likelihood. Compression signature appears consistent across image."
