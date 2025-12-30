"""
Clone Detection Analyzer Module

Detects Copy-Move Forgery (cloning) using ORB (Oriented FAST and Rotated BRIEF).

Copy-Move Forgery:
- Attacker copies a region of the image and pastes it elsewhere
- Used to hide objects, duplicate elements, or alter scene composition
- Examples: Removing a person by cloning background, duplicating objects

Detection Strategy:
- Use feature detection (ORB) to find similar regions
- Match keypoints between different parts of the image
- Filter for long-distance matches (clones, not noise)
"""

import os
import uuid
from typing import Dict, List, Tuple
from pathlib import Path

import numpy as np
import cv2

from analyzers.base_analyzer import PixelAnalyzer


class CloneAnalyzer(PixelAnalyzer):
    """
    Detects copy-move forgery using ORB feature matching.

    Advantages over SIFT:
    - ORB is patent-free
    - Faster computation
    - Still robust to rotation and scale
    """

    def __init__(self,
                 nfeatures: int = 2000,
                 ratio_threshold: float = 0.75,
                 min_distance: int = 30,
                 min_matches: int = 5):
        """
        Initialize Clone Analyzer.

        Args:
            nfeatures: Number of ORB features to detect (default: 2000)
            ratio_threshold: Lowe's ratio test threshold (default: 0.75)
            min_distance: Minimum pixel distance for valid clone (default: 30)
            min_matches: Minimum matches to consider as cloning (default: 5)
        """
        self.nfeatures = nfeatures
        self.ratio_threshold = ratio_threshold
        self.min_distance = min_distance
        self.min_matches = min_matches

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform copy-move detection on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save clone detection visualization

        Returns:
            Analysis results with score, visualization path, and statistics
        """
        # Load image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")

        # Convert to grayscale
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        # Step 1: Initialize ORB detector
        orb = cv2.ORB_create(nfeatures=self.nfeatures)

        # Step 2: Detect keypoints and compute descriptors
        keypoints, descriptors = orb.detectAndCompute(gray, None)

        # Check if we have enough keypoints
        if descriptors is None or len(keypoints) < 10:
            return self._no_detection_result(image_path, output_dir)

        # Step 3: Match descriptors to themselves (find similar regions)
        bf_matcher = cv2.BFMatcher(cv2.NORM_HAMMING, crossCheck=False)

        # KNN match with k=2 (need 2 nearest neighbors for ratio test)
        matches = bf_matcher.knnMatch(descriptors, descriptors, k=2)

        # Step 4: Apply Lowe's ratio test
        good_matches = []
        for match_pair in matches:
            # Need exactly 2 matches for ratio test
            if len(match_pair) != 2:
                continue

            m, n = match_pair

            # Ratio test: first match should be significantly better than second
            if m.distance < self.ratio_threshold * n.distance:
                good_matches.append(m)

        # Step 5: Filter for spatial constraints
        valid_clone_matches = []
        clone_regions = []

        for match in good_matches:
            # Get coordinates of matched keypoints
            pt1 = keypoints[match.queryIdx].pt
            pt2 = keypoints[match.trainIdx].pt

            # Calculate distance between matched points
            distance = np.sqrt((pt1[0] - pt2[0])**2 + (pt1[1] - pt2[1])**2)

            # Filter criteria:
            # 1. Not the same point (queryIdx != trainIdx)
            # 2. Distance is significant (potential clone, not noise)
            if match.queryIdx != match.trainIdx and distance >= self.min_distance:
                valid_clone_matches.append(match)
                clone_regions.append({
                    'point1': pt1,
                    'point2': pt2,
                    'distance': distance
                })

        # Step 6: Calculate statistics
        num_clones = len(valid_clone_matches)

        if num_clones == 0:
            return self._no_detection_result(image_path, output_dir)

        # Calculate average clone distance
        avg_distance = np.mean([region['distance'] for region in clone_regions])
        max_distance = np.max([region['distance'] for region in clone_regions])

        # Step 7: Calculate score
        score = self._calculate_score(num_clones, avg_distance, image.shape)

        # Step 8: Create visualization (Only if output dir is provided)
        visualization_path = None
        if output_dir:
            visualization_path = self._create_visualization(
                image, keypoints, valid_clone_matches, image_path, output_dir
            )

        # Step 9: Cluster analysis (find cloned regions)
        clusters = self._find_clone_clusters(clone_regions, threshold=50)

        return {
            'score': float(score),
            'module_name': self.get_analyzer_name(),
            'evidence_path': visualization_path,
            'details': {
                'total_keypoints': len(keypoints),
                'total_matches': len(good_matches),
                'valid_clone_matches': num_clones,
                'clone_clusters': len(clusters),
                'avg_clone_distance': float(avg_distance),
                'max_clone_distance': float(max_distance),
                'min_distance_threshold': self.min_distance,
                'ratio_threshold': self.ratio_threshold,
                'interpretation': self._interpret_score(score, num_clones, clusters)
            }
        }

    def _no_detection_result(self, image_path: str, output_dir: str) -> Dict:
        """
        Return result when no cloning is detected.

        Args:
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Result dictionary with zero score
        """
        # Create empty visualization (Only if output dir is provided)
        output_path = None
        if output_dir:
            image = cv2.imread(image_path)
            input_filename = Path(image_path).stem
            unique_id = str(uuid.uuid4())[:8]
            output_filename = f"clone_map_{input_filename}_{unique_id}.jpg"
            output_path = os.path.join(output_dir, output_filename)

            # Add text to indicate no clones found
            text_img = image.copy()
            cv2.putText(text_img, "No Clone Detection", (50, 50),
                       cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 0), 2)
            cv2.imwrite(output_path, text_img)

        return {
            'score': 0.0,
            'module_name': self.get_analyzer_name(),
            'evidence_path': output_path,
            'details': {
                'total_keypoints': 0,
                'valid_clone_matches': 0,
                'interpretation': 'No copy-move forgery detected - no significant cloned regions found'
            }
        }

    def _calculate_score(self, num_clones: int, avg_distance: float,
                        image_shape: Tuple) -> float:
        """
        Calculate manipulation score based on clone detection.

        Args:
            num_clones: Number of detected clone matches
            avg_distance: Average distance of clones
            image_shape: Image dimensions

        Returns:
            Score from 0.0 to 1.0
        """
        score = 0.0

        # Factor 1: Number of clone matches
        # More matches = higher confidence
        if num_clones >= 5:
            score += 0.2
        if num_clones >= 10:
            score += 0.15
        if num_clones >= 20:
            score += 0.15
        if num_clones >= 30:
            score += 0.10
        if num_clones >= 50:
            score += 0.10

        # Factor 2: Clone distance relative to image size
        # Longer distance = more intentional cloning
        image_diagonal = np.sqrt(image_shape[0]**2 + image_shape[1]**2)
        relative_distance = avg_distance / image_diagonal

        if relative_distance > 0.1:
            score += 0.10
        if relative_distance > 0.2:
            score += 0.10
        if relative_distance > 0.3:
            score += 0.10

        return min(score, 1.0)

    def _find_clone_clusters(self, clone_regions: List[Dict],
                            threshold: float = 50) -> List[List[Dict]]:
        """
        Group nearby clone matches into clusters.

        Args:
            clone_regions: List of clone region dictionaries
            threshold: Distance threshold for clustering

        Returns:
            List of clusters
        """
        if not clone_regions:
            return []

        clusters = []
        used = set()

        for i, region in enumerate(clone_regions):
            if i in used:
                continue

            cluster = [region]
            used.add(i)

            for j, other_region in enumerate(clone_regions):
                if j in used or i == j:
                    continue

                # Check if regions are close to each other
                dist = np.sqrt(
                    (region['point1'][0] - other_region['point1'][0])**2 +
                    (region['point1'][1] - other_region['point1'][1])**2
                )

                if dist < threshold:
                    cluster.append(other_region)
                    used.add(j)

            clusters.append(cluster)

        return clusters

    def _create_visualization(self, image: np.ndarray, keypoints: List,
                             matches: List, image_path: str,
                             output_dir: str) -> str:
        """
        Create visualization of detected clones.

        Args:
            image: Original image
            keypoints: Detected keypoints
            matches: Valid clone matches
            image_path: Original image path
            output_dir: Output directory

        Returns:
            Path to saved visualization
        """
        # Create output image
        output_img = image.copy()

        # Draw lines connecting cloned regions
        for match in matches:
            pt1 = tuple(map(int, keypoints[match.queryIdx].pt))
            pt2 = tuple(map(int, keypoints[match.trainIdx].pt))

            # Draw line (cyan color for visibility)
            cv2.line(output_img, pt1, pt2, (255, 255, 0), 2)

            # Draw circles at endpoints
            cv2.circle(output_img, pt1, 5, (0, 255, 0), -1)
            cv2.circle(output_img, pt2, 5, (0, 0, 255), -1)

        # Add text with match count
        text = f"Clone Matches: {len(matches)}"
        cv2.putText(output_img, text, (10, 30),
                   cv2.FONT_HERSHEY_SIMPLEX, 1, (0, 255, 255), 2)

        # Generate unique filename
        input_filename = Path(image_path).stem
        unique_id = str(uuid.uuid4())[:8]
        output_filename = f"clone_map_{input_filename}_{unique_id}.jpg"
        output_path = os.path.join(output_dir, output_filename)

        # Save visualization
        cv2.imwrite(output_path, output_img)

        return output_path

    def _interpret_score(self, score: float, num_clones: int,
                        clusters: List) -> str:
        """
        Provide human-readable interpretation.

        Args:
            score: Calculated score
            num_clones: Number of clone matches
            clusters: Clone clusters

        Returns:
            Interpretation string
        """
        if score < 0.3:
            if num_clones > 0:
                return f"Low score with {num_clones} matches detected - may be natural repetitive patterns (e.g., textures, tiles)"
            return "No significant copy-move forgery detected"

        elif score < 0.6:
            return f"Moderate cloning likelihood - {num_clones} clone matches across {len(clusters)} region(s). Possible use of clone stamp or copy-paste."

        elif score < 0.8:
            return f"High cloning likelihood - {num_clones} clone matches in {len(clusters)} cluster(s). Strong evidence of copy-move forgery to hide or duplicate content."

        else:
            return f"Very high cloning likelihood - {num_clones} extensive clone matches across {len(clusters)} regions. Clear evidence of systematic cloning/duplication."
