"""
Verdict & Risk Engine Module

Aggregates results from all forensic analyzers and provides a unified
risk score and verdict for end users.

Scoring Philosophy:
- Hard evidence (cloning, editing software) = High weight
- AI detection = Moderate-high weight
- Statistical anomalies = Corroborative weight
- Multiple indicators = Exponential confidence
"""

from typing import Dict, List, Tuple


class VerdictEngine:
    """
    Unified verdict calculation engine for image forensics.

    Implements a tiered weighted scoring system that prioritizes
    hard evidence over statistical anomalies.
    """

    # Verdict thresholds
    THRESHOLD_AUTHENTIC = 39
    THRESHOLD_SUSPICIOUS = 79

    # Tier weights
    WEIGHT_CLONE_CRITICAL = 100  # Smoking gun
    WEIGHT_EDITING_SOFTWARE = 30  # Strong indicator
    WEIGHT_AI_GENERATION = 60    # High confidence
    WEIGHT_SPLICING_HIGH = 40    # Moderate-high confidence
    WEIGHT_STATISTICAL_CORROBORATION = 40  # Multiple indicators
    WEIGHT_STATISTICAL_SINGLE = 10  # Single outlier

    @staticmethod
    def calculate_verdict(analyzer_results: List[Dict]) -> Dict:
        """
        Calculate unified verdict from all analyzer results.

        Args:
            analyzer_results: List of results from all analyzers

        Returns:
            Dictionary containing:
                - score (int): Risk score 0-100
                - text (str): Verdict text
                - color (str): Color indicator (green/orange/red)
                - triggers (list): List of reasons for the verdict
                - breakdown (dict): Detailed scoring breakdown
        """
        risk_score = 0
        triggers = []
        breakdown = {
            'tier1_hard_evidence': 0,
            'tier2_ai_detection': 0,
            'tier3_statistical': 0
        }

        # Extract analyzer results into a lookup dictionary
        results_map = {}
        for result in analyzer_results:
            module_name = result.get('module_name', '')
            results_map[module_name] = result

        # ================================================================
        # TIER 1: Hard Evidence (Clone Detection & Metadata)
        # ================================================================

        # Clone Detection - Smoking gun evidence
        clone_result = results_map.get('CloneAnalyzer', {})
        if clone_result.get('score') is not None:
            details = clone_result.get('details', {})
            total_matches = details.get('total_matches', 0)

            if total_matches > 5:
                # Critical: Definitive copy-move forgery detected
                points = VerdictEngine.WEIGHT_CLONE_CRITICAL
                risk_score += points
                breakdown['tier1_hard_evidence'] += points
                triggers.append(
                    f"CRITICAL: Copy-move forgery detected ({total_matches} duplicate regions found)"
                )
            elif total_matches > 0:
                # Minor cloning detected (could be compression artifacts)
                points = 20
                risk_score += points
                breakdown['tier1_hard_evidence'] += points
                triggers.append(
                    f"Clone indicators detected ({total_matches} potential duplicate regions)"
                )

        # Metadata Analysis - Editing software signatures
        metadata_result = results_map.get('MetadataAnalyzer', {})
        if metadata_result.get('score') is not None:
            details = metadata_result.get('details', {})
            software_info = details.get('software_detected', {})
            software = software_info.get('software', '').lower()

            # Check for editing software keywords
            editing_keywords = ['photoshop', 'gimp', 'edited', 'paint.net',
                              'affinity', 'krita', 'pixelmator']
            if any(keyword in software for keyword in editing_keywords):
                points = VerdictEngine.WEIGHT_EDITING_SOFTWARE
                risk_score += points
                breakdown['tier1_hard_evidence'] += points
                triggers.append(
                    f"Editing software detected: {software_info.get('software', 'Unknown')}"
                )

            # Check for stripped metadata (lower priority)
            anomalies = details.get('anomalies', [])
            for anomaly in anomalies:
                if anomaly.get('type') == 'missing_exif':
                    triggers.append(
                        "EXIF metadata stripped (common in social media images)"
                    )
                    break

        # ================================================================
        # TIER 2: AI Detection (Deep Learning Models)
        # ================================================================

        # AI Generation Detection
        ai_gen_result = results_map.get('AIGeneratedAnalyzer', {})
        if ai_gen_result.get('score') is not None:
            ai_score = ai_gen_result.get('score', 0.0)

            if ai_score > 0.8:
                # High confidence AI generation
                points = VerdictEngine.WEIGHT_AI_GENERATION
                risk_score += points
                breakdown['tier2_ai_detection'] += points
                triggers.append(
                    f"AI generation detected (confidence: {ai_score*100:.1f}%) - "
                    "Possible Midjourney/DALL-E/Stable Diffusion"
                )
            elif ai_score > 0.5:
                # Moderate confidence
                points = 25
                risk_score += points
                breakdown['tier2_ai_detection'] += points
                triggers.append(
                    f"Moderate AI generation indicators (confidence: {ai_score*100:.1f}%)"
                )

        # Splicing Detection
        splicing_result = results_map.get('SplicingAnalyzer', {})
        if splicing_result.get('score') is not None:
            splicing_score = splicing_result.get('score', 0.0)
            details = splicing_result.get('details', {})

            # Only count if model was actually loaded
            if details.get('heatmap_generated', False):
                if splicing_score > 0.8:
                    points = VerdictEngine.WEIGHT_SPLICING_HIGH
                    risk_score += points
                    breakdown['tier2_ai_detection'] += points
                    suspicious_regions = details.get('suspicious_regions', 0)
                    triggers.append(
                        f"Deep splicing detected (score: {splicing_score*100:.1f}%, "
                        f"{suspicious_regions} suspicious regions)"
                    )
                elif splicing_score > 0.5:
                    points = 20
                    risk_score += points
                    breakdown['tier2_ai_detection'] += points
                    triggers.append(
                        f"Moderate splicing indicators (score: {splicing_score*100:.1f}%)"
                    )

        # ================================================================
        # TIER 3: Statistical Corroboration (ELA, Noise, PCA)
        # ================================================================

        statistical_analyzers = ['ELAAnalyzerV2', 'NoiseAnalyzer', 'PCAAnalyzer']
        high_scores = []

        for analyzer_name in statistical_analyzers:
            result = results_map.get(analyzer_name, {})
            score = result.get('score')

            if score is not None and score > 0.6:
                high_scores.append((analyzer_name, score))

        # Corroboration logic: Multiple high scores increase confidence
        if len(high_scores) >= 2:
            # Multiple statistical indicators = Strong corroboration
            points = VerdictEngine.WEIGHT_STATISTICAL_CORROBORATION
            risk_score += points
            breakdown['tier3_statistical'] += points

            analyzer_names = [name.replace('Analyzer', '').replace('V2', '')
                            for name, _ in high_scores]
            triggers.append(
                f"Multiple statistical anomalies detected: "
                f"{', '.join(analyzer_names)} ({len(high_scores)} indicators)"
            )
        elif len(high_scores) == 1:
            # Single outlier = Possible false positive
            points = VerdictEngine.WEIGHT_STATISTICAL_SINGLE
            risk_score += points
            breakdown['tier3_statistical'] += points

            analyzer_name = high_scores[0][0].replace('Analyzer', '').replace('V2', '')
            score = high_scores[0][1]
            triggers.append(
                f"Statistical anomaly detected in {analyzer_name} "
                f"(score: {score*100:.1f}%) - possible outlier"
            )

        # ================================================================
        # Finalize Verdict
        # ================================================================

        # Cap score at 100
        risk_score = min(risk_score, 100)

        # Determine verdict and color
        verdict_text, verdict_color = VerdictEngine._get_verdict_classification(risk_score)

        # Add summary trigger if no specific triggers
        if not triggers:
            triggers.append("No significant manipulation indicators detected")

        return {
            'score': risk_score,
            'text': verdict_text,
            'color': verdict_color,
            'triggers': triggers,
            'breakdown': breakdown,
            'methodology': 'Weighted Tiered Risk Assessment (Tier 1: Hard Evidence, '
                          'Tier 2: AI Detection, Tier 3: Statistical Corroboration)'
        }

    @staticmethod
    def _get_verdict_classification(score: int) -> Tuple[str, str]:
        """
        Classify risk score into verdict category.

        Args:
            score: Risk score 0-100

        Returns:
            Tuple of (verdict_text, color)
        """
        if score <= VerdictEngine.THRESHOLD_AUTHENTIC:
            return "Likely Authentic", "green"
        elif score <= VerdictEngine.THRESHOLD_SUSPICIOUS:
            return "Suspicious / Inconclusive", "orange"
        else:
            return "Likely Manipulated", "red"

    @staticmethod
    def get_confidence_level(score: int) -> str:
        """
        Get confidence level description.

        Args:
            score: Risk score 0-100

        Returns:
            Confidence level string
        """
        if score >= 90:
            return "Very High Confidence"
        elif score >= 70:
            return "High Confidence"
        elif score >= 50:
            return "Moderate Confidence"
        elif score >= 30:
            return "Low Confidence"
        else:
            return "Very Low Confidence"

    @staticmethod
    def get_recommendation(score: int) -> str:
        """
        Get actionable recommendation based on score.

        Args:
            score: Risk score 0-100

        Returns:
            Recommendation string
        """
        if score >= 80:
            return ("This image shows strong indicators of manipulation. "
                   "Further investigation recommended before using this image.")
        elif score >= 40:
            return ("This image shows some suspicious indicators. "
                   "Exercise caution and verify source if authenticity is critical.")
        else:
            return ("This image appears authentic with no significant manipulation indicators. "
                   "Standard verification practices still recommended.")
