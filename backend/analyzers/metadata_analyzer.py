"""
Metadata Analyzer Module

Extracts and analyzes EXIF data and software signatures from images.
Can detect metadata inconsistencies that might indicate manipulation.
"""

import os
from typing import Dict, Optional
from pathlib import Path
from datetime import datetime

from PIL import Image
from PIL.ExifTags import TAGS, GPSTAGS

from analyzers.base_analyzer import PixelAnalyzer


class MetadataAnalyzer(PixelAnalyzer):
    """
    Analyzes image metadata for forensic indicators.

    Examines EXIF data, software signatures, timestamps, and GPS coordinates
    to detect anomalies that might indicate manipulation.
    """

    def __init__(self):
        """Initialize the Metadata Analyzer."""
        self.suspicious_keywords = [
            'photoshop', 'gimp', 'paint.net', 'pixelmator',
            'affinity', 'krita', 'adobe', 'edited'
        ]

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform metadata analysis on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save analysis artifacts (not used for metadata)

        Returns:
            Analysis results with score, metadata details, and anomalies
        """
        image = Image.open(image_path)

        # Extract all metadata
        exif_data = self._extract_exif(image)
        software_info = self._extract_software_info(exif_data)
        gps_data = self._extract_gps(exif_data)

        # Detect anomalies
        anomalies = self._detect_anomalies(exif_data, software_info)

        # Calculate suspicion score
        score = self._calculate_score(exif_data, software_info, anomalies)

        return {
            'score': score,
            'module_name': self.get_analyzer_name(),
            'evidence_path': None,  # Metadata analysis doesn't generate images
            'details': {
                'has_exif': bool(exif_data),
                'total_tags': len(exif_data) if exif_data else 0,
                'software_detected': software_info,
                'gps_coordinates': gps_data,
                'anomalies': anomalies,
                'camera_info': self._extract_camera_info(exif_data),
                'timestamp_info': self._extract_timestamps(exif_data),
                'interpretation': self._interpret_score(score, anomalies)
            }
        }

    def _extract_exif(self, image: Image.Image) -> Dict[str, any]:
        """
        Extract EXIF data from the image.

        Args:
            image: PIL Image object

        Returns:
            Dictionary of EXIF tags and values
        """
        exif_dict = {}

        try:
            exif_data = image._getexif()
            if exif_data:
                for tag_id, value in exif_data.items():
                    tag_name = TAGS.get(tag_id, tag_id)
                    exif_dict[tag_name] = value
        except (AttributeError, KeyError):
            pass

        return exif_dict

    def _extract_software_info(self, exif_data: Dict) -> Dict[str, str]:
        """
        Extract software and processing information.

        Args:
            exif_data: Dictionary of EXIF data

        Returns:
            Dictionary containing software signatures
        """
        software_info = {
            'software': exif_data.get('Software', 'Unknown'),
            'processing_software': exif_data.get('ProcessingSoftware', 'Unknown'),
            'artist': exif_data.get('Artist', 'Unknown'),
            'copyright': exif_data.get('Copyright', 'Unknown')
        }

        return software_info

    def _extract_camera_info(self, exif_data: Dict) -> Dict[str, str]:
        """
        Extract camera hardware information.

        Args:
            exif_data: Dictionary of EXIF data

        Returns:
            Dictionary containing camera details
        """
        return {
            'make': exif_data.get('Make', 'Unknown'),
            'model': exif_data.get('Model', 'Unknown'),
            'lens_model': exif_data.get('LensModel', 'Unknown'),
            'lens_make': exif_data.get('LensMake', 'Unknown')
        }

    def _extract_timestamps(self, exif_data: Dict) -> Dict[str, str]:
        """
        Extract timestamp information.

        Args:
            exif_data: Dictionary of EXIF data

        Returns:
            Dictionary containing timestamp data
        """
        return {
            'datetime_original': str(exif_data.get('DateTimeOriginal', 'Unknown')),
            'datetime_digitized': str(exif_data.get('DateTimeDigitized', 'Unknown')),
            'datetime': str(exif_data.get('DateTime', 'Unknown'))
        }

    def _extract_gps(self, exif_data: Dict) -> Optional[Dict[str, float]]:
        """
        Extract GPS coordinates if available.

        Args:
            exif_data: Dictionary of EXIF data

        Returns:
            Dictionary with latitude and longitude, or None
        """
        gps_info = exif_data.get('GPSInfo')
        if not gps_info:
            return None

        gps_data = {}
        for tag_id, value in gps_info.items():
            tag_name = GPSTAGS.get(tag_id, tag_id)
            gps_data[tag_name] = value

        # Convert to decimal degrees if coordinates exist
        if 'GPSLatitude' in gps_data and 'GPSLongitude' in gps_data:
            lat = self._convert_to_degrees(gps_data['GPSLatitude'])
            lon = self._convert_to_degrees(gps_data['GPSLongitude'])

            if gps_data.get('GPSLatitudeRef') == 'S':
                lat = -lat
            if gps_data.get('GPSLongitudeRef') == 'W':
                lon = -lon

            return {'latitude': lat, 'longitude': lon}

        return None

    def _convert_to_degrees(self, value) -> float:
        """
        Convert GPS coordinates to decimal degrees.

        Args:
            value: GPS coordinate in degrees, minutes, seconds

        Returns:
            Decimal degree value
        """
        d, m, s = value
        return float(d) + float(m) / 60.0 + float(s) / 3600.0

    def _detect_anomalies(self, exif_data: Dict, software_info: Dict) -> list:
        """
        Detect suspicious metadata anomalies.

        Args:
            exif_data: Dictionary of EXIF data
            software_info: Software signature information

        Returns:
            List of detected anomalies
        """
        anomalies = []

        # Check for missing EXIF data
        if not exif_data or len(exif_data) < 5:
            anomalies.append({
                'type': 'missing_exif',
                'severity': 'medium',
                'description': 'Image has minimal or no EXIF data - may have been stripped'
            })

        # Check for editing software signatures
        software = software_info.get('software', '').lower()
        for keyword in self.suspicious_keywords:
            if keyword in software:
                anomalies.append({
                    'type': 'editing_software',
                    'severity': 'high',
                    'description': f'Image processed with editing software: {software_info["software"]}'
                })
                break

        # Check for timestamp inconsistencies
        timestamps = self._extract_timestamps(exif_data)
        if timestamps['datetime_original'] != 'Unknown' and timestamps['datetime'] != 'Unknown':
            if timestamps['datetime_original'] != timestamps['datetime']:
                anomalies.append({
                    'type': 'timestamp_mismatch',
                    'severity': 'medium',
                    'description': 'Modification time differs from original capture time'
                })

        # Check for missing camera information
        camera = self._extract_camera_info(exif_data)
        if camera['make'] == 'Unknown' and camera['model'] == 'Unknown':
            if exif_data:  # Has EXIF but no camera info
                anomalies.append({
                    'type': 'missing_camera_info',
                    'severity': 'low',
                    'description': 'EXIF exists but camera information is missing'
                })

        return anomalies

    def _calculate_score(self, exif_data: Dict, software_info: Dict, anomalies: list) -> float:
        """
        Calculate suspicion score based on metadata analysis.

        Args:
            exif_data: Dictionary of EXIF data
            software_info: Software information
            anomalies: List of detected anomalies

        Returns:
            Score from 0.0 to 1.0
        """
        score = 0.0

        # Check for specific editing software keywords
        software = software_info.get('software', '').lower()
        editing_keywords = ['photoshop', 'gimp', 'edited', 'paint.net', 'affinity', 'krita']
        editing_detected = any(keyword in software for keyword in editing_keywords)

        # Scoring logic based on anomaly types
        for anomaly in anomalies:
            if anomaly['type'] == 'editing_software':
                # High score only if specific editing keywords found
                score += 0.6
            elif anomaly['type'] == 'timestamp_mismatch':
                score += 0.2
            elif anomaly['type'] == 'missing_camera_info':
                # Reduced penalty - common in social media images
                score += 0.1
            elif anomaly['type'] == 'missing_exif':
                # Reduced penalty - common in WhatsApp/Twitter images
                score += 0.1

        return min(score, 1.0)

    def _interpret_score(self, score: float, anomalies: list) -> str:
        """
        Provide human-readable interpretation.

        Args:
            score: The calculated score
            anomalies: List of detected anomalies

        Returns:
            Interpretation string
        """
        if score < 0.2:
            return "Metadata appears consistent with unedited image"
        elif score < 0.5:
            return f"Minor metadata anomalies detected ({len(anomalies)} issue(s))"
        elif score < 0.8:
            return f"Significant metadata concerns ({len(anomalies)} issue(s)) - likely edited"
        else:
            return f"Strong editing indicators in metadata ({len(anomalies)} issue(s))"
