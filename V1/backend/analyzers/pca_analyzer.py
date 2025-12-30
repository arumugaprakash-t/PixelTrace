"""
PCA (Principal Component Analysis) Anomaly Detector

Detects manipulated regions by analyzing statistical inconsistencies that
standard compression-based methods (like ELA) might miss.

Core Principle:
- Natural images have consistent statistical properties across regions
- Spliced/pasted content has DIFFERENT statistical distributions
- PCA reconstruction error reveals these inconsistencies

How It Works:
1. Divide image into blocks (16×16 pixels)
2. Each block has a statistical "fingerprint"
3. PCA learns the "global style" of the image
4. Blocks that don't fit this style = high reconstruction error
5. High error = likely manipulated

Detects:
- Splicing from different images
- Pasted content with different lighting/quality
- AI-generated regions inserted into real photos
- Copy-paste from images with different noise/compression
"""

import os
import uuid
from typing import Dict, Tuple
from pathlib import Path

import numpy as np
import cv2
from sklearn.decomposition import PCA

from analyzers.base_analyzer import PixelAnalyzer


class PCAAnalyzer(PixelAnalyzer):
    """
    Detects anomalies using PCA reconstruction error analysis.

    Based on techniques used by forensic tools like 29a.ch
    """

    def __init__(self, block_size: int = 16, n_components: int = 3):
        """
        Initialize PCA Analyzer.

        Args:
            block_size: Size of blocks to analyze (default: 16×16)
            n_components: Number of PCA components to keep (default: 3)
                         Lower = more aggressive anomaly detection
                         Higher = more tolerant of variation
        """
        self.block_size = block_size
        self.n_components = n_components

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform PCA-based anomaly detection.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save PCA heatmap

        Returns:
            Analysis results with score, heatmap path, and statistics
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY).astype(np.float32)

        # Step 1: Divide image into blocks
        blocks, positions = self._extract_blocks(gray)

        if len(blocks) < 10:
            # Too few blocks for meaningful PCA
            return self._insufficient_data_result(image_path, output_dir)

        # Step 2: Flatten blocks into vectors
        # Each block becomes a 1D vector (e.g., 16×16 = 256 values)
        block_vectors = blocks.reshape(len(blocks), -1)

        # Step 3: Perform PCA
        # Learn the "global statistical style" of the image
        pca = PCA(n_components=self.n_components)

        try:
            # Fit PCA to all blocks
            pca.fit(block_vectors)

            # Transform blocks to reduced space
            transformed = pca.transform(block_vectors)

            # Reconstruct blocks from reduced representation
            reconstructed = pca.inverse_transform(transformed)

        except Exception as e:
            # PCA can fail on certain images (e.g., all-black)
            return self._insufficient_data_result(image_path, output_dir)

        # Step 4: Calculate reconstruction error for each block
        # High error = block doesn't fit global style = anomaly
        reconstruction_errors = np.mean((block_vectors - reconstructed) ** 2, axis=1)

        # Step 5: Map errors back to image dimensions
        error_map = self._create_error_map(
            reconstruction_errors, positions, gray.shape
        )

        # Step 6: Statistical analysis
        mean_error = np.mean(reconstruction_errors)
        std_error = np.std(reconstruction_errors)
        max_error = np.max(reconstruction_errors)
        min_error = np.min(reconstruction_errors)

        # Percentile analysis
        p75 = np.percentile(reconstruction_errors, 75)
        p90 = np.percentile(reconstruction_errors, 90)
        p95 = np.percentile(reconstruction_errors, 95)
        p99 = np.percentile(reconstruction_errors, 99)

        # Detect high-error blocks (anomalies)
        threshold = mean_error + (2 * std_error)
        anomalous_blocks = reconstruction_errors > threshold
        anomaly_percentage = (np.sum(anomalous_blocks) / len(blocks)) * 100

        # Calculate explained variance
        explained_variance = np.sum(pca.explained_variance_ratio_) * 100

        # Step 7: Calculate score
        score = self._calculate_score(
            mean_error, max_error, p95, p99,
            anomaly_percentage, explained_variance
        )

        # Step 8: Create visualization heatmap (Only if output dir is provided)
        heatmap_path = None
        if output_dir:
            heatmap_path = self._create_heatmap(
                error_map, image_path, output_dir
            )

        return {
            'score': float(score),
            'module_name': self.get_analyzer_name(),
            'evidence_path': heatmap_path,
            'details': {
                'block_size': self.block_size,
                'n_components': self.n_components,
                'total_blocks': len(blocks),
                'mean_error': float(mean_error),
                'std_error': float(std_error),
                'max_error': float(max_error),
                'p75_error': float(p75),
                'p90_error': float(p90),
                'p95_error': float(p95),
                'p99_error': float(p99),
                'anomaly_percentage': float(anomaly_percentage),
                'explained_variance': float(explained_variance),
                'interpretation': self._interpret_score(
                    score, anomaly_percentage, explained_variance
                )
            }
        }

    def _extract_blocks(self, image: np.ndarray) -> Tuple[np.ndarray, list]:
        """
        Divide image into non-overlapping blocks.

        Args:
            image: Grayscale image array

        Returns:
            Tuple of (blocks array, block positions)
        """
        h, w = image.shape
        blocks = []
        positions = []

        # Iterate over image in block_size steps
        for y in range(0, h - self.block_size + 1, self.block_size):
            for x in range(0, w - self.block_size + 1, self.block_size):
                # Extract block
                block = image[y:y+self.block_size, x:x+self.block_size]

                # Store block and position
                blocks.append(block)
                positions.append((y, x))

        return np.array(blocks), positions

    def _create_error_map(self, errors: np.ndarray, positions: list,
                         image_shape: Tuple) -> np.ndarray:
        """
        Map reconstruction errors back to image dimensions.

        Args:
            errors: Array of reconstruction errors (one per block)
            positions: List of block positions
            image_shape: Original image shape

        Returns:
            2D error map matching image dimensions
        """
        error_map = np.zeros(image_shape, dtype=np.float32)

        for error, (y, x) in zip(errors, positions):
            # Fill block region with error value
            error_map[y:y+self.block_size, x:x+self.block_size] = error

        return error_map

    def _calculate_score(self, mean_error: float, max_error: float,
                        p95: float, p99: float, anomaly_percentage: float,
                        explained_variance: float) -> float:
        """
        Calculate manipulation score based on PCA analysis.

        Args:
            mean_error: Mean reconstruction error
            max_error: Maximum reconstruction error
            p95, p99: Error percentiles
            anomaly_percentage: % of anomalous blocks
            explained_variance: % variance explained by PCA

        Returns:
            Score from 0.0 to 1.0
        """
        score = 0.0

        # Factor 1: High percentile errors (indicates outliers)
        if p95 > 100:
            score += 0.15
        if p95 > 200:
            score += 0.10
        if p99 > 300:
            score += 0.15
        if p99 > 500:
            score += 0.10

        # Factor 2: Anomaly percentage
        if anomaly_percentage > 5:
            score += 0.10
        if anomaly_percentage > 10:
            score += 0.10
        if anomaly_percentage > 15:
            score += 0.10

        # Factor 3: Low explained variance (inconsistent image)
        # Natural images: PCA explains 80-95% with few components
        # Manipulated: Lower explained variance (mixed sources)
        if explained_variance < 70:
            score += 0.10
        if explained_variance < 60:
            score += 0.10

        # Factor 4: Extreme max error
        if max_error > 500:
            score += 0.10

        return min(score, 1.0)

    def _create_heatmap(self, error_map: np.ndarray, image_path: str,
                       output_dir: str) -> str:
        """
        Create visualization heatmap of PCA reconstruction errors.

        Args:
            error_map: 2D array of reconstruction errors
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Path to saved heatmap
        """
        # Normalize error map to 0-255
        error_normalized = cv2.normalize(
            error_map, None, 0, 255, cv2.NORM_MINMAX
        ).astype(np.uint8)

        # Apply color map (hot: black=low, white=high)
        # High errors appear BRIGHT WHITE (anomalies)
        heatmap = cv2.applyColorMap(error_normalized, cv2.COLORMAP_HOT)

        # Generate unique filename
        input_filename = Path(image_path).stem
        unique_id = str(uuid.uuid4())[:8]
        output_filename = f"pca_map_{input_filename}_{unique_id}.png"
        output_path = os.path.join(output_dir, output_filename)

        # Save heatmap
        cv2.imwrite(output_path, heatmap)

        return output_path

    def _insufficient_data_result(self, image_path: str,
                                  output_dir: str) -> Dict:
        """
        Return result when PCA analysis cannot be performed.

        Args:
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Result dictionary with minimal score
        """
        # Create empty heatmap (Only if output dir is provided)
        output_path = None
        if output_dir:
            image = cv2.imread(image_path)
            text_img = image.copy()
            cv2.putText(text_img, "Insufficient Data for PCA", (50, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)

            input_filename = Path(image_path).stem
            unique_id = str(uuid.uuid4())[:8]
            output_filename = f"pca_map_{input_filename}_{unique_id}.png"
            output_path = os.path.join(output_dir, output_filename)
            cv2.imwrite(output_path, text_img)

        return {
            'score': 0.0,
            'module_name': self.get_analyzer_name(),
            'evidence_path': output_path,
            'details': {
                'total_blocks': 0,
                'interpretation': 'Image too small or uniform for PCA analysis'
            }
        }

    def _interpret_score(self, score: float, anomaly_percentage: float,
                        explained_variance: float) -> str:
        """
        Provide human-readable interpretation.

        Args:
            score: Calculated score
            anomaly_percentage: % of anomalous blocks
            explained_variance: % variance explained

        Returns:
            Interpretation string
        """
        if score < 0.3:
            return f"Low anomaly score - image blocks have consistent statistical properties (PCA explains {explained_variance:.1f}% variance)"

        elif score < 0.6:
            interpretation = f"Moderate anomaly likelihood - {anomaly_percentage:.1f}% of blocks show statistical inconsistencies. "
            if explained_variance < 70:
                interpretation += "Low explained variance suggests mixed content sources."
            else:
                interpretation += "Some regions don't fit the global image style."
            return interpretation

        elif score < 0.8:
            return f"High anomaly likelihood - {anomaly_percentage:.1f}% anomalous blocks with significant reconstruction errors. Strong evidence of spliced or pasted content with different statistical properties."

        else:
            return f"Very high anomaly likelihood - {anomaly_percentage:.1f}% of image exhibits extreme statistical inconsistencies. Very likely contains spliced content from different sources or AI-generated insertions."
