"""
AI Generation Detection Analyzer Module

Detects AI-generated images using deep learning models from Hugging Face.

AI-Generated Images:
- Images created by models like Midjourney, DALL-E, Stable Diffusion
- Often have subtle artifacts invisible to human eye
- Statistical patterns differ from real photographs

Detection Strategy:
- Use pre-trained Vision Transformer (ViT) model
- Model trained to distinguish real vs AI-generated images
- Returns probability score for AI generation
"""

import os
from typing import Dict, Optional
from pathlib import Path
import warnings

import numpy as np
from PIL import Image

from analyzers.base_analyzer import PixelAnalyzer

# Suppress transformers warnings for cleaner output
warnings.filterwarnings('ignore', category=FutureWarning)
warnings.filterwarnings('ignore', category=UserWarning)


class AIGeneratedAnalyzer(PixelAnalyzer):
    """
    Detects AI-generated images using Hugging Face transformers.

    Uses a pre-trained model to classify images as real or AI-generated.
    The model analyzes statistical patterns and artifacts unique to AI generation.
    """

    def __init__(self, model_name: str = "dima806/deepfake_vs_real_image_detection"):
        """
        Initialize AI Generation Analyzer.

        Args:
            model_name: Hugging Face model identifier (default: deepfake detector)
        """
        self.model_name = model_name
        self.pipeline = None  # Lazy loading

    def _load_model(self):
        """
        Lazy load the transformers pipeline.

        This avoids loading the model until first scan is requested,
        reducing startup time and memory usage.
        """
        if self.pipeline is None:
            try:
                from transformers import pipeline
                print(f"[AIGeneratedAnalyzer] Loading model: {self.model_name}...")
                self.pipeline = pipeline("image-classification", model=self.model_name)
                print("[AIGeneratedAnalyzer] Model loaded successfully.")
            except Exception as e:
                raise RuntimeError(
                    f"Failed to load AI detection model '{self.model_name}'. "
                    f"Ensure transformers and torch are installed. Error: {e}"
                )

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform AI generation detection on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save analysis artifacts (not used here)

        Returns:
            Analysis results with score, predictions, and interpretation
        """
        # Load model on first use
        self._load_model()

        # Load image
        image = Image.open(image_path).convert('RGB')

        # Run inference
        try:
            predictions = self.pipeline(image)
        except Exception as e:
            return {
                'score': 0.0,
                'module_name': self.get_analyzer_name(),
                'evidence_path': None,
                'details': {
                    'error': f"Inference failed: {str(e)}",
                    'predictions': None,
                    'interpretation': 'Analysis failed'
                }
            }

        # Extract the "Fake" probability as the score
        score = self._extract_fake_score(predictions)

        # Generate interpretation
        interpretation = self._interpret_score(score, predictions)

        return {
            'score': score,
            'module_name': self.get_analyzer_name(),
            'evidence_path': None,  # No visualization for this analyzer
            'details': {
                'predictions': predictions,
                'fake_probability': score,
                'model_used': self.model_name,
                'interpretation': interpretation
            }
        }

    def _extract_fake_score(self, predictions: list) -> float:
        """
        Extract the probability of AI generation from predictions.

        Args:
            predictions: List of prediction dictionaries from the model

        Returns:
            Score from 0.0 to 1.0 representing fake probability
        """
        # Find the "Fake" label (case-insensitive)
        for pred in predictions:
            label = pred['label'].lower()
            if 'fake' in label or 'ai' in label or 'generated' in label:
                return float(pred['score'])

        # If no "Fake" label found, assume first prediction is "Real"
        # and return 1 - real_score
        if predictions:
            return 1.0 - float(predictions[0]['score'])

        return 0.0

    def _interpret_score(self, score: float, predictions: list) -> str:
        """
        Provide human-readable interpretation of the score.

        Args:
            score: The AI generation probability score
            predictions: Full prediction results

        Returns:
            Interpretation string
        """
        if score < 0.3:
            return "Low probability of AI generation - likely a real photograph"
        elif score < 0.6:
            return "Moderate probability of AI generation - inconclusive"
        elif score < 0.8:
            return "High probability of AI generation - possible synthetic image"
        else:
            return "Very high probability of AI generation (Midjourney/DALL-E/Stable Diffusion)"
