"""
Late-Fusion Integration Service

This service combines outputs from three independent expert models:
1. Clinical/Symptom DBN Model (PyTorch)
2. Respiratory Sound Analysis Model (Keras/TensorFlow)  
3. Clinical Risk Factors (Comorbidities, Smoking, Pack-History)

NOTE: Clinical and audio datasets are NOT patient-paired, so this uses
LATE FUSION at inference time rather than end-to-end multimodal training.

The three independent branch predictions are combined using a
confidence-weighted averaging approach where each model's output is
weighted by its respective confidence/reliability.
"""

from typing import Dict, Optional, Tuple


class LateFusionModel:
    """
    Combines independent clinical, audio, and comorbidity risk assessments
    using a confidence-weighted late-fusion strategy.
    
    This avoids arbitrary fixed-weight combination (e.g., 50/30/20) and instead
    uses the models' own confidence outputs to determine their influence on
    the final integrated risk score.
    """

    def __init__(self):
        """Initialize fusion parameters."""
        # Risk level thresholds (adjustable, currently same as before)
        self.risk_thresholds = {
            "LOW": 30,
            "MODERATE": 55,
            "HIGH": 80,
        }

    def calculate_integrated_risk(
        self,
        clinical_result: Optional[Dict] = None,
        audio_result: Optional[Dict] = None,
        comorbidity_risk: float = 0.0,
        symptoms_input: Optional[Dict] = None,
    ) -> Tuple[float, str, Dict]:
        """
        Integrate predictions from all three branches using confidence-weighted fusion.

        Args:
            clinical_result: DBN prediction output dict with risk_score, confidence, etc.
            audio_result: Audio model output dict with abnormality_score, confidence, etc.
            comorbidity_risk: Calculated comorbidity risk score (0-100)
            symptoms_input: Original symptom input (for reference)

        Returns:
            (integrated_risk_score, risk_level, fusion_metadata)
        """
        # Extract confidence-weighted scores from each branch
        clinical_risk, clinical_conf = self._extract_clinical(clinical_result)
        audio_risk, audio_conf = self._extract_audio(audio_result)
        comorbidity_risk_normalized = self._normalize_comorbidity(comorbidity_risk)

        # Determine which branches are available
        available_branches = 0
        total_confidence = 0.0

        branch_data = {}

        # Clinical branch
        if clinical_result is not None:
            available_branches += 1
            total_confidence += clinical_conf
            branch_data["clinical"] = {
                "risk": clinical_risk,
                "confidence": clinical_conf,
            }

        # Audio branch
        if audio_result is not None:
            available_branches += 1
            total_confidence += audio_conf
            branch_data["audio"] = {
                "risk": audio_risk,
                "confidence": audio_conf,
            }

        # Comorbidity branch (always available if symptoms provided)
        if symptoms_input is not None:
            available_branches += 1
            # Comorbidity confidence is based on how many conditions are present
            comorbidity_conf = self._comorbidity_confidence(symptoms_input)
            total_confidence += comorbidity_conf
            branch_data["comorbidity"] = {
                "risk": comorbidity_risk_normalized,
                "confidence": comorbidity_conf,
            }

        # Confidence-weighted average
        if available_branches > 0 and total_confidence > 0:
            integrated_risk = 0.0
            normalized_weights = {}

            for branch_name, branch_info in branch_data.items():
                weight = branch_info["confidence"] / total_confidence
                normalized_weights[branch_name] = weight
                integrated_risk += branch_info["risk"] * weight

            integrated_risk = round(min(max(integrated_risk, 0.0), 100.0), 2)
        else:
            integrated_risk = 0.0
            normalized_weights = {}

        # Determine risk level
        risk_level = self._risk_level_from_score(integrated_risk)

        # Build metadata for explainability
        fusion_metadata = {
            "method": "confidence_weighted_late_fusion",
            "available_branches": available_branches,
            "branch_scores": {
                branch_name: {
                    "risk_score": round(branch_info["risk"], 2),
                    "confidence": round(branch_info["confidence"], 2),
                }
                for branch_name, branch_info in branch_data.items()
            },
            "normalized_weights": {
                k: round(v, 3) for k, v in normalized_weights.items()
            },
            "total_confidence": round(total_confidence, 2),
            "integrated_risk_score": integrated_risk,
            "risk_level": risk_level,
        }

        return integrated_risk, risk_level, fusion_metadata

    def _extract_clinical(self, clinical_result: Optional[Dict]) -> Tuple[float, float]:
        """
        Extract clinical risk score and confidence from DBN output.

        Returns:
            (risk_score_0_100, confidence_0_1)
        """
        if clinical_result is None:
            return 0.0, 0.0

        risk = float(clinical_result.get("risk_score", 0.0))
        # DBN confidence is in 0-100, normalize to 0-1
        confidence = float(clinical_result.get("confidence", 50.0)) / 100.0

        return risk, confidence

    def _extract_audio(self, audio_result: Optional[Dict]) -> Tuple[float, float]:
        """
        Extract audio risk score and confidence from SoundAnalyzer output.

        Returns:
            (risk_score_0_100, confidence_0_1)
        """
        if audio_result is None:
            return 0.0, 0.0

        # Audio abnormality score (0-100, higher = more COPD-like)
        abnormality_score = float(audio_result.get("abnormality_score", 0.0))

        if audio_result.get("is_abnormal"):
            # If abnormal, scale up to emphasize concern
            # Map 0-100 abnormality to 40-100 risk
            risk = 40.0 + abnormality_score * 0.6
        else:
            # If normal, still allow some risk based on abnormality_score
            # but with lower floor
            risk = max(10.0, abnormality_score * 0.5)

        # Audio confidence is in 0-100, normalize to 0-1
        confidence = float(audio_result.get("confidence", 50.0)) / 100.0

        # Clamp to 0-100
        risk = min(max(risk, 0.0), 100.0)

        return risk, confidence

    def _normalize_comorbidity(self, comorbidity_risk: float) -> float:
        """
        Normalize comorbidity risk to 0-100 scale (should already be there).

        Returns:
            risk_score_0_100
        """
        return min(max(float(comorbidity_risk), 0.0), 100.0)

    def _comorbidity_confidence(self, symptoms_input: Optional[Dict]) -> float:
        """
        Calculate confidence in comorbidity assessment based on data completeness.

        A complete symptom input with all fields provides higher confidence
        than a sparse one.

        Returns:
            confidence_0_1
        """
        if symptoms_input is None:
            return 0.0

        required_keys = [
            "age",
            "pack_history",
            "cat_score",
            "had_score",
            "gender",
            "smoking",
            "diabetes",
            "muscular",
            "hypertension",
            "atrial_fib",
            "ihd",
        ]

        available = sum(1 for k in required_keys if k in symptoms_input)
        confidence = available / len(required_keys)  # 0-1

        return confidence

    def _risk_level_from_score(self, risk_score: float) -> str:
        """
        Map continuous risk score to categorical risk level.

        Returns:
            "LOW" | "MODERATE" | "HIGH" | "VERY HIGH"
        """
        if risk_score < self.risk_thresholds["LOW"]:
            return "LOW"
        elif risk_score < self.risk_thresholds["MODERATE"]:
            return "MODERATE"
        elif risk_score < self.risk_thresholds["HIGH"]:
            return "HIGH"
        else:
            return "VERY HIGH"


# Singleton instance
fusion_model = LateFusionModel()
