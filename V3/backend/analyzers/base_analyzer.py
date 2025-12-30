"""
Base Analyzer Interface

All forensic analyzers must implement this interface.
"""

from abc import ABC, abstractmethod
from typing import Dict, Optional


class ForensicAnalyzer(ABC):
    """Abstract base class for forensic analyzers."""

    @abstractmethod
    def analyze(self, image_path: str, output_dir: Optional[str] = None) -> Dict:
        """
        Analyze an image for tampering.

        Args:
            image_path: Path to the image file
            output_dir: Optional directory to save evidence images

        Returns:
            Dict containing:
                - score: float 0.0-1.0 (0=authentic, 1=tampered)
                - confidence: str (Low/Medium/High)
                - evidence: Optional path to evidence image
                - details: Dict with additional info
        """
        pass

    @property
    def name(self) -> str:
        """Return analyzer name."""
        return self.__class__.__name__.replace('Analyzer', '')
