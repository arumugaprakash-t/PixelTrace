"""
Clone Detection Analyzer

Detects copy-move forgery (cloned/duplicated regions) in images.
Critical for bill forgery detection (duplicated serial numbers, watermarks).
"""

import os
import numpy as np
import cv2
from typing import Dict, Optional
from .base_analyzer import ForensicAnalyzer


class CloneAnalyzer(ForensicAnalyzer):
    """
    Detects copy-move forgery using ORB feature matching.

    Perfect for detecting:
    - Duplicated serial numbers on bills
    - Cloned watermarks
    - Region duplication to hide/cover elements
    """

    def __init__(self, nfeatures=2000, ratio_threshold=0.75, min_distance=30):
        """
        Initialize Clone Analyzer.

        Args:
            nfeatures: Number of ORB features to detect
            ratio_threshold: Lowe's ratio test threshold
            min_distance: Minimum pixel distance for valid clone match
        """
        self.nfeatures = nfeatures
        self.ratio_threshold = ratio_threshold
        self.min_distance = min_distance

    def analyze(self, image_path: str, output_dir: Optional[str] = None) -> Dict:
        """Detect cloned regions in image."""
        try:
            # Load image
            image = cv2.imread(image_path)
            if image is None:
                raise ValueError(f"Failed to load image: {image_path}")

            gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

            # Detect features with ORB
            orb = cv2.ORB_create(nfeatures=self.nfeatures)
            keypoints, descriptors = orb.detectAndCompute(gray, None)

            if descriptors is None or len(keypoints) < 10:
                return self._no_clones_found()

            # Match features to themselves (find similar regions)
            bf_matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)
            matches = bf_matcher.knnMatch(descriptors, descriptors, k=2)

            # Apply Lowe's ratio test
            good_matches = []
            for match_pair in matches:
                if len(match_pair) != 2:
                    continue
                m, n = match_pair
                if m.distance < self.ratio_threshold * n.distance:
                    good_matches.append(m)

            # Filter for spatial constraints (real clones, not noise)
            clone_matches = []
            clone_regions = []

            for match in good_matches:
                pt1 = keypoints[match.queryIdx].pt
                pt2 = keypoints[match.trainIdx].pt

                distance = np.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)

                # Must be different points and far enough apart
                if match.queryIdx != match.trainIdx and distance >= self.min_distance:
                    clone_matches.append(match)
                    clone_regions.append({
                        'point1': pt1,
                        'point2': pt2,
                        'distance': float(distance)
                    })

            if len(clone_matches) == 0:
                return self._no_clones_found()

            # Calculate score
            num_clones = len(clone_matches)
            avg_distance = float(np.mean([r['distance'] for r in clone_regions]))
            score, confidence = self._calculate_score(num_clones, avg_distance, image.shape)

            # Generate visualization
            evidence_path = None
            if output_dir:
                evidence_path = self._create_visualization(
                    image, keypoints, clone_matches, image_path, output_dir
                )

            return {
                'score': score,
                'confidence': confidence,
                'evidence': evidence_path,
                'details': {
                    'method': 'ORB Feature Matching',
                    'clone_matches': num_clones,
                    'avg_distance': avg_distance,
                    'interpretation': self._interpret_score(score, num_clones)
                }
            }

        except Exception as e:
            return {
                'score': 0.0,
                'confidence': 'Error',
                'evidence': None,
                'details': {'error': str(e)}
            }

    def _calculate_score(self, num_clones: int, avg_distance: float, image_shape: tuple) -> tuple:
        """
        Calculate tampering score based on clone detections.

        Returns:
            (score, confidence)
        """
        # Threshold: >5 clones = critical (definitive forgery)
        if num_clones > 10:
            score = 1.0
            confidence = 'High'  # High confidence of tampering
        elif num_clones > 5:
            score = 0.85
            confidence = 'High'  # High confidence of tampering
        elif num_clones > 2:
            score = 0.6
            confidence = 'Medium'  # Medium confidence
        else:
            score = 0.3
            confidence = 'Low'  # Low matches, might be noise

        return score, confidence

    def _create_visualization(self, image, keypoints, matches, image_path: str, output_dir: str) -> str:
        """Create visual evidence showing clone matches."""
        # Draw matches
        vis_image = cv2.drawMatches(
            image, keypoints,
            image, keypoints,
            matches[:50],  # Limit to 50 for clarity
            None,
            matchColor=(0, 255, 0),
            singlePointColor=(255, 0, 0),
            flags=cv2.DrawMatchesFlags_NOT_DRAW_SINGLE_POINTS
        )

        # Add text
        text = f"Clone Matches: {len(matches)}"
        cv2.putText(vis_image, text, (10, 30), cv2.FONT_HERSHEY_SIMPLEX,
                   1, (0, 255, 255), 2, cv2.LINE_AA)

        # Save
        base_name = os.path.splitext(os.path.basename(image_path))[0]
        output_path = os.path.join(output_dir, f'clone_{base_name}.jpg')
        cv2.imwrite(output_path, vis_image)

        return output_path

    def _no_clones_found(self) -> Dict:
        """Return result when no clones detected."""
        return {
            'score': 0.0,
            'confidence': 'Clean',  # Changed from "High" to "Clean" for clarity
            'evidence': None,
            'details': {
                'method': 'ORB Feature Matching',
                'clone_matches': 0,
                'interpretation': 'No copy-move forgery detected. Image appears authentic.'
            }
        }

    def _interpret_score(self, score: float, num_clones: int) -> str:
        """Generate human-readable interpretation."""
        if score > 0.8:
            return f"CRITICAL: {num_clones} clone matches detected. Strong evidence of copy-move forgery (duplicated regions)."
        elif score > 0.5:
            return f"SUSPICIOUS: {num_clones} clone matches found. Possible region duplication detected."
        else:
            return f"LOW: {num_clones} potential matches. May be compression artifacts or natural patterns."
