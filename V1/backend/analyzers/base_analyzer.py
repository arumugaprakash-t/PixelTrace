"""
Base Analyzer Module

This module defines the abstract interface that all forensic analyzers must implement.
Using the Strategy Pattern, this allows easy plugin of new detection algorithms.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional


class PixelAnalyzer(ABC):
    """
    Abstract Base Class for all image forensic analyzers.

    All concrete analyzer implementations must inherit from this class
    and implement the scan() method.
    """

    @abstractmethod
    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform forensic analysis on the provided image.

        Args:
            image_path: Full path to the image file to analyze
            output_dir: Directory where analysis artifacts should be saved (can be None if saving is disabled)

        Returns:
            Dictionary containing:
                - score (float): Confidence score from 0.0 to 1.0
                  (0.0 = likely authentic, 1.0 = likely manipulated)
                - module_name (str): Name of the analyzer module
                - evidence_path (Optional[str]): Path to generated evidence image
                - details (dict): Additional analysis metadata
        """
        pass

    def get_analyzer_name(self) -> str:
        """
        Return the name of this analyzer.

        Returns:
            Human-readable name of the analyzer
        """
        return self.__class__.__name__
