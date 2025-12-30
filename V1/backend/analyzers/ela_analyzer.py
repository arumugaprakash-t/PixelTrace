"""
Error Level Analysis (ELA) Analyzer Module

ELA detects image manipulation by analyzing compression artifacts.
When an image is edited and re-saved, different areas show different error levels.
"""

import os
import tempfile
from typing import Dict, Optional
from pathlib import Path

import numpy as np
from PIL import Image

from analyzers.base_analyzer import PixelAnalyzer


class ELAAnalyzer(PixelAnalyzer):
    """
    Error Level Analysis implementation.

    ELA works by:
    1. Re-saving the image at a known JPEG quality (90%)
    2. Computing the absolute difference between original and re-saved
    3. Scaling the difference to make manipulation artifacts visible
    4. Higher differences may indicate tampered regions
    """

    def __init__(self, quality: int = 90, scale: int = 10):
        """
        Initialize ELA analyzer.

        Args:
            quality: JPEG quality for re-compression (default: 90)
            scale: Scaling factor to amplify differences (default: 10)
        """
        self.quality = quality
        self.scale = scale

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform Error Level Analysis on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save the ELA heatmap

        Returns:
            Analysis results with score, evidence path, and details
        """
        # Load the original image
        original = Image.open(image_path).convert('RGB')

        # Create temporary file for re-compressed version
        with tempfile.NamedTemporaryFile(suffix='.jpg', delete=False) as tmp:
            temp_path = tmp.name

        try:
            # Re-save at specified quality
            original.save(temp_path, 'JPEG', quality=self.quality)

            # Load the re-compressed version
            compressed = Image.open(temp_path).convert('RGB')

            # Convert to numpy arrays for computation
            original_array = np.array(original, dtype=np.float32)
            compressed_array = np.array(compressed, dtype=np.float32)

            # Calculate absolute difference
            diff = np.abs(original_array - compressed_array)

            # Scale the difference to make it visible
            scaled_diff = np.clip(diff * self.scale, 0, 255).astype(np.uint8)

            # Convert back to PIL Image
            ela_image = Image.fromarray(scaled_diff)

            # Generate output filename
            input_filename = Path(image_path).stem
            output_filename = f"ela_result_{input_filename}.png"
            output_path = os.path.join(output_dir, output_filename)

            # Save the ELA heatmap
            ela_image.save(output_path)

            # Calculate score (mean intensity normalized to 0-1)
            mean_intensity = np.mean(diff)
            # Normalize: typical max difference is around 50-100 for heavily edited images
            score = min(mean_intensity / 50.0, 1.0)

            # Calculate additional statistics
            max_diff = np.max(diff)
            std_diff = np.std(diff)

            return {
                'score': float(score),
                'module_name': self.get_analyzer_name(),
                'evidence_path': output_path,
                'details': {
                    'mean_error_level': float(mean_intensity),
                    'max_error_level': float(max_diff),
                    'std_error_level': float(std_diff),
                    'quality_used': self.quality,
                    'scale_factor': self.scale,
                    'interpretation': self._interpret_score(score)
                }
            }

        finally:
            # Clean up temporary file
            if os.path.exists(temp_path):
                os.unlink(temp_path)

    def _interpret_score(self, score: float) -> str:
        """
        Provide human-readable interpretation of the score.

        Args:
            score: The calculated ELA score (0.0-1.0)

        Returns:
            Interpretation string
        """
        if score < 0.2:
            return "Low manipulation likelihood - compression artifacts appear uniform"
        elif score < 0.5:
            return "Moderate manipulation likelihood - some irregularities detected"
        elif score < 0.8:
            return "High manipulation likelihood - significant error level variations"
        else:
            return "Very high manipulation likelihood - extreme compression inconsistencies"
