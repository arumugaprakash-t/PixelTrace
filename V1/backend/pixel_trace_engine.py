"""
PixelTrace - Image Forensics Engine

Main orchestrator that coordinates multiple forensic analysis modules
using the Strategy Pattern for extensibility.
"""

import json
import os
from datetime import datetime
from pathlib import Path
from typing import List, Dict

from analyzers.base_analyzer import PixelAnalyzer
from analyzers.ela_analyzer import ELAAnalyzer
from analyzers.ela_analyzer_v2 import ELAAnalyzerV2
from analyzers.metadata_analyzer import MetadataAnalyzer
from analyzers.noise_analyzer import NoiseAnalyzer
from analyzers.clone_analyzer import CloneAnalyzer
from analyzers.pca_analyzer import PCAAnalyzer
from analyzers.ai_gen_analyzer import AIGeneratedAnalyzer
from analyzers.splicing_analyzer import SplicingAnalyzer
from utils.image_loader import ImageLoader, ImageLoadError
from verdict_engine import VerdictEngine


class PixelTraceEngine:
    """
    Main orchestrator for the PixelTrace forensics engine.

    Manages a collection of analyzer plugins and coordinates
    the execution of forensic scans on images.
    """

    def __init__(self):
        """Initialize the engine with available analyzers."""
        self.analyzers: List[PixelAnalyzer] = []
        self._register_default_analyzers()

    def _register_default_analyzers(self) -> None:
        """
        Register all default analyzer modules.

        To add new analyzers, simply instantiate and append them here.
        """
        # Register Enhanced ELA analyzer V2 (with localized detection)
        self.analyzers.append(ELAAnalyzerV2(qualities=[90, 95, 85], scale=15))

        # Register Metadata analyzer (fixed scoring logic)
        self.analyzers.append(MetadataAnalyzer())

        # Register Noise Variance analyzer (detects cloning/healing/smoothing)
        self.analyzers.append(NoiseAnalyzer(window_size=25, threshold_factor=2.0))

        # Register Clone Detection analyzer (copy-move forgery detection)
        self.analyzers.append(CloneAnalyzer(nfeatures=2000, ratio_threshold=0.75, min_distance=30))

        # Register PCA Anomaly analyzer (detects statistical inconsistencies)
        self.analyzers.append(PCAAnalyzer(block_size=16, n_components=3))

        # Register AI Generation Detection analyzer (detects Midjourney/DALL-E/Stable Diffusion)
        self.analyzers.append(AIGeneratedAnalyzer(model_name="dima806/deepfake_vs_real_image_detection"))

        # Register Deep Splicing Detection analyzer (ResNet-based forensic model)
        self.analyzers.append(SplicingAnalyzer(weights_path="backend/weights/splicing_weights.pth"))

    def register_analyzer(self, analyzer: PixelAnalyzer) -> None:
        """
        Dynamically register a custom analyzer.

        Args:
            analyzer: Instance of a class that implements PixelAnalyzer
        """
        if not isinstance(analyzer, PixelAnalyzer):
            raise TypeError("Analyzer must inherit from PixelAnalyzer")
        self.analyzers.append(analyzer)

    def run_full_scan(self, image_path: str, output_folder: str = "./output", save_artifacts: bool = True) -> Dict:
        """
        Execute a comprehensive forensic scan using all registered analyzers.

        Args:
            image_path: Path to the image file to analyze
            output_folder: Directory to store analysis results and artifacts (if save_artifacts=True)
            save_artifacts: Whether to write images/reports to disk (default: True)

        Returns:
            Dictionary containing aggregated results from all analyzers

        Raises:
            ImageLoadError: If image validation fails
        """
        # Validate image first
        ImageLoader.validate_image_path(image_path)

        # Create output folder ONLY if saving artifacts
        if save_artifacts:
            ImageLoader.ensure_output_dir(output_folder)
        
        # If not saving artifacts, pass None as output_folder to analyzers
        effective_output_folder = output_folder if save_artifacts else None

        # Get image metadata
        image_info = ImageLoader.get_image_info(image_path)

        # Initialize results structure
        results = {
            'scan_metadata': {
                'timestamp': datetime.now().isoformat(),
                'image_path': os.path.abspath(image_path),
                'output_folder': os.path.abspath(output_folder) if save_artifacts else None,
                'total_analyzers': len(self.analyzers)
            },
            'image_info': image_info,
            'analyzer_results': [],
            'summary': {}
        }

        print(f"\n{'='*60}")
        print(f"PixelTrace Forensic Scan")
        print(f"{'='*60}")
        print(f"Image: {image_info['filename']}")
        print(f"Size: {image_info['width']}x{image_info['height']}")
        print(f"Format: {image_info['format']}")
        print(f"Running {len(self.analyzers)} analyzer(s)...\n")

        # Run each analyzer
        scores = []
        for analyzer in self.analyzers:
            analyzer_name = analyzer.get_analyzer_name()
            print(f"[*] Running {analyzer_name}...")

            try:
                result = analyzer.scan(image_path, effective_output_folder)
                results['analyzer_results'].append(result)
                scores.append(result['score'])

                print(f"    Score: {result['score']:.3f}")
                if 'evidence_path' in result and result['evidence_path']:
                    evidence_file = Path(result['evidence_path']).name
                    print(f"    Evidence: {evidence_file}")

            except Exception as e:
                error_result = {
                    'module_name': analyzer_name,
                    'error': str(e),
                    'score': None
                }
                results['analyzer_results'].append(error_result)
                print(f"    ERROR: {str(e)}")

        # Calculate unified verdict using VerdictEngine
        if scores:
            # Get verdict from VerdictEngine
            verdict = VerdictEngine.calculate_verdict(results['analyzer_results'])

            # Build comprehensive summary
            results['summary'] = {
                # Legacy fields (for backward compatibility)
                'overall_score': sum(scores) / len(scores),
                'max_score': max(scores),
                'min_score': min(scores),
                'total_modules_run': len(scores),
                'verdict': self._get_verdict(sum(scores) / len(scores)),

                # New unified verdict system
                'risk_score': verdict['score'],
                'risk_verdict': verdict['text'],
                'risk_color': verdict['color'],
                'triggers': verdict['triggers'],
                'breakdown': verdict['breakdown'],
                'confidence': VerdictEngine.get_confidence_level(verdict['score']),
                'recommendation': VerdictEngine.get_recommendation(verdict['score']),
                'methodology': verdict['methodology']
            }
        else:
            results['summary'] = {
                'overall_score': 0.0,
                'verdict': 'Analysis failed - no modules completed successfully',
                'risk_score': 0,
                'risk_verdict': 'Analysis Failed',
                'risk_color': 'gray',
                'triggers': ['No analyzers completed successfully'],
                'breakdown': {},
                'confidence': 'N/A',
                'recommendation': 'Unable to analyze image'
            }

        # Save report to JSON (Only if artifacts enabled)
        if save_artifacts:
            report_path = os.path.join(output_folder, 'trace_report.json')
            with open(report_path, 'w', encoding='utf-8') as f:
                json.dump(results, f, indent=2, ensure_ascii=False)
            print(f"\nReport saved to: {report_path}\n")
        else:
            print("\n[Artifacts Disabled] Skipping report generation.\n")

        print(f"\n{'='*60}")
        print(f"UNIFIED VERDICT")
        print(f"{'='*60}")
        print(f"Risk Score: {results['summary']['risk_score']}/100")
        print(f"Verdict: {results['summary']['risk_verdict']}")
        print(f"Confidence: {results['summary']['confidence']}")
        print(f"\nKey Triggers:")
        for trigger in results['summary']['triggers'][:3]:  # Show top 3 triggers
            print(f"  - {trigger}")
        print(f"\n{'='*60}")
        print(f"Legacy Average Score: {results['summary']['overall_score']:.3f}")
        print(f"{'='*60}")


        return results

    def _get_verdict(self, overall_score: float) -> str:
        """
        Provide overall verdict based on aggregated score.

        Args:
            overall_score: Average score from all analyzers (0.0-1.0)

        Returns:
            Human-readable verdict
        """
        if overall_score < 0.3:
            return "LIKELY AUTHENTIC - Low manipulation indicators"
        elif overall_score < 0.6:
            return "SUSPICIOUS - Moderate manipulation indicators detected"
        else:
            return "LIKELY MANIPULATED - High confidence forgery indicators"

    def list_analyzers(self) -> List[str]:
        """
        Get list of registered analyzer names.

        Returns:
            List of analyzer class names
        """
        return [analyzer.get_analyzer_name() for analyzer in self.analyzers]


def main():
    """
    Entry point for command-line usage.
    """
    # Initialize the engine
    engine = PixelTraceEngine()

    print("PixelTrace Image Forensics Engine v1.0")
    print(f"Loaded analyzers: {', '.join(engine.list_analyzers())}\n")

    # Example usage - replace with your test image
    test_image_path = "./test_image.jpg"

    if os.path.exists(test_image_path):
        try:
            results = engine.run_full_scan(
                image_path=test_image_path,
                output_folder="./forensic_output"
            )
        except ImageLoadError as e:
            print(f"Error: {e}")
    else:
        print(f"Test image not found: {test_image_path}")
        print("\nUsage Example:")
        print("  from pixel_trace import PixelTraceEngine")
        print("  engine = PixelTraceEngine()")
        print("  results = engine.run_full_scan('path/to/image.jpg', './output')")


if __name__ == "__main__":
    main()
