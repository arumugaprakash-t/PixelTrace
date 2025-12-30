"""
Deep Splicing Detection Analyzer Module

Detects image splicing using deep learning forensic models.

Image Splicing:
- Combining parts from different images into one composite
- Most common type of image forgery
- Used to insert/remove objects, change backgrounds, create fake scenes

Detection Strategy:
- Use deep CNN trained on forensic features
- Predict pixel-level manipulation likelihood (heatmap)
- Based on MantraNet-style forensic models
"""

import os
import uuid
from typing import Dict, Optional
from pathlib import Path
import warnings

import numpy as np
import cv2
from PIL import Image

from analyzers.base_analyzer import PixelAnalyzer

# Suppress warnings
warnings.filterwarnings('ignore')


class SplicingAnalyzer(PixelAnalyzer):
    """
    Detects image splicing using a deep learning forensic model.

    This analyzer uses a ResNet-based architecture trained on forensic features.
    It generates a manipulation heatmap showing regions likely to be spliced.
    """

    def __init__(self, weights_path: str = "backend/weights/splicing_weights.pth"):
        """
        Initialize Splicing Analyzer.

        Args:
            weights_path: Path to the pre-trained model weights file
        """
        self.weights_path = weights_path
        self.model = None  # Lazy loading
        self.device = None

    def _load_model(self):
        """
        Lazy load the forensic deep learning model.

        Checks for weight file and loads the model only on first use.
        """
        if self.model is not None:
            return  # Already loaded

        # Check if weights file exists
        if not os.path.exists(self.weights_path):
            print(f"[SplicingAnalyzer] WARNING: Weights file not found at {self.weights_path}")
            print("[SplicingAnalyzer] Model will not be loaded. Please download forensic weights.")
            return

        try:
            import torch
            import torchvision.models as models

            # Determine device
            self.device = torch.device('cuda' if torch.cuda.is_available() else 'cpu')
            print(f"[SplicingAnalyzer] Using device: {self.device}")

            # Define the forensic model architecture
            # Using ResNet50 as backbone for forensic feature extraction
            self.model = self._build_forensic_model()

            # Load pre-trained weights
            print(f"[SplicingAnalyzer] Loading weights from: {self.weights_path}")
            state_dict = torch.load(self.weights_path, map_location=self.device)
            self.model.load_state_dict(state_dict)
            self.model.to(self.device)
            self.model.eval()

            print("[SplicingAnalyzer] Model loaded successfully.")

        except Exception as e:
            print(f"[SplicingAnalyzer] ERROR: Failed to load model: {e}")
            self.model = None

    def _build_forensic_model(self):
        """
        Build the forensic CNN architecture.

        Returns:
            PyTorch model for splicing detection
        """
        import torch
        import torch.nn as nn
        import torchvision.models as models

        class ForensicResNet(nn.Module):
            """
            ResNet-based forensic model for splicing detection.

            Architecture:
            - ResNet50 backbone for feature extraction
            - Modified final layer to output manipulation heatmap
            - Returns pixel-level manipulation scores
            """

            def __init__(self):
                super(ForensicResNet, self).__init__()

                # Load ResNet50 as feature extractor
                resnet = models.resnet50(pretrained=False)

                # Use all layers except final FC layer
                self.features = nn.Sequential(*list(resnet.children())[:-2])

                # Add custom forensic head
                # Outputs manipulation probability map
                self.forensic_head = nn.Sequential(
                    nn.Conv2d(2048, 512, kernel_size=3, padding=1),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(512, 128, kernel_size=3, padding=1),
                    nn.ReLU(inplace=True),
                    nn.Conv2d(128, 1, kernel_size=1),
                    nn.Sigmoid()  # Output [0, 1] manipulation probability
                )

                # Upsampling to restore spatial resolution
                self.upsample = nn.Upsample(scale_factor=32, mode='bilinear', align_corners=False)

            def forward(self, x):
                # Extract features
                features = self.features(x)

                # Generate manipulation heatmap
                heatmap = self.forensic_head(features)

                # Upsample to original resolution
                heatmap = self.upsample(heatmap)

                return heatmap

        return ForensicResNet()

    def scan(self, image_path: str, output_dir: str) -> Dict[str, any]:
        """
        Perform splicing detection on the image.

        Args:
            image_path: Path to the image to analyze
            output_dir: Directory to save splicing heatmap

        Returns:
            Analysis results with score, heatmap path, and interpretation
        """
        # Attempt to load model
        self._load_model()

        # If model not available, return placeholder result
        if self.model is None:
            return {
                'score': 0.0,
                'module_name': self.get_analyzer_name(),
                'evidence_path': None,
                'details': {
                    'error': 'Model weights not found',
                    'interpretation': f'Splicing detection unavailable. Please download weights to: {self.weights_path}',
                    'heatmap_generated': False
                }
            }

        # Load and preprocess image
        image = cv2.imread(image_path)
        if image is None:
            raise ValueError(f"Failed to load image: {image_path}")

        image_rgb = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
        h, w = image_rgb.shape[:2]

        # Run inference
        try:
            import torch
            from torchvision import transforms

            # Preprocessing
            transform = transforms.Compose([
                transforms.ToPILImage(),
                transforms.Resize((224, 224)),
                transforms.ToTensor(),
                transforms.Normalize(mean=[0.485, 0.456, 0.406], std=[0.229, 0.224, 0.225])
            ])

            input_tensor = transform(image_rgb).unsqueeze(0).to(self.device)

            # Inference
            with torch.no_grad():
                heatmap_tensor = self.model(input_tensor)

            # Convert to numpy
            heatmap = heatmap_tensor.squeeze().cpu().numpy()

            # Resize heatmap to original image size
            heatmap_resized = cv2.resize(heatmap, (w, h))

        except Exception as e:
            return {
                'score': 0.0,
                'module_name': self.get_analyzer_name(),
                'evidence_path': None,
                'details': {
                    'error': f"Inference failed: {str(e)}",
                    'interpretation': 'Splicing detection failed',
                    'heatmap_generated': False
                }
            }

        # Calculate score (average manipulation probability)
        score = float(np.mean(heatmap_resized))

        # Generate visualization (Only if output dir is provided)
        heatmap_path = None
        if output_dir:
            heatmap_path = self._generate_heatmap(image, heatmap_resized, output_dir)

        # Interpretation
        interpretation = self._interpret_score(score, heatmap_resized)

        return {
            'score': score,
            'module_name': self.get_analyzer_name(),
            'evidence_path': heatmap_path,
            'details': {
                'average_manipulation_score': score,
                'max_manipulation_score': float(np.max(heatmap_resized)),
                'interpretation': interpretation,
                'heatmap_generated': True,
                'suspicious_regions': self._find_suspicious_regions(heatmap_resized)
            }
        }

    def _generate_heatmap(self, image: np.ndarray, heatmap: np.ndarray, output_dir: str) -> str:
        """
        Generate and save the splicing heatmap visualization.

        Args:
            image: Original image (BGR)
            heatmap: Manipulation probability map
            output_dir: Output directory

        Returns:
            Path to saved heatmap image
        """
        # Normalize heatmap to 0-255
        heatmap_normalized = (heatmap * 255).astype(np.uint8)

        # Apply colormap (red = high manipulation probability)
        heatmap_colored = cv2.applyColorMap(heatmap_normalized, cv2.COLORMAP_JET)

        # Overlay on original image
        overlay = cv2.addWeighted(image, 0.6, heatmap_colored, 0.4, 0)

        # Save output
        output_filename = f"splicing_heatmap_{uuid.uuid4().hex[:8]}.png"
        output_path = os.path.join(output_dir, output_filename)
        cv2.imwrite(output_path, overlay)

        return output_path

    def _find_suspicious_regions(self, heatmap: np.ndarray, threshold: float = 0.5) -> int:
        """
        Count suspicious regions in the heatmap.

        Args:
            heatmap: Manipulation probability map
            threshold: Threshold for considering a region suspicious

        Returns:
            Number of suspicious regions detected
        """
        # Threshold the heatmap
        suspicious_mask = (heatmap > threshold).astype(np.uint8)

        # Find connected components
        num_regions, _ = cv2.connectedComponents(suspicious_mask)

        # Subtract 1 to exclude background
        return max(0, num_regions - 1)

    def _interpret_score(self, score: float, heatmap: np.ndarray) -> str:
        """
        Provide human-readable interpretation of the score.

        Args:
            score: Average manipulation score
            heatmap: Full heatmap array

        Returns:
            Interpretation string
        """
        max_score = float(np.max(heatmap))
        suspicious_regions = self._find_suspicious_regions(heatmap)

        if score < 0.2 and max_score < 0.4:
            return "No significant splicing detected - image appears authentic"
        elif score < 0.4:
            return f"Minor splicing indicators detected ({suspicious_regions} suspicious region(s))"
        elif score < 0.6:
            return f"Moderate splicing likelihood - {suspicious_regions} region(s) flagged"
        else:
            return f"High probability of splicing - {suspicious_regions} region(s) show strong manipulation"
