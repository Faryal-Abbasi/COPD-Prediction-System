"""
PDF Report Generator - Creates detailed COPD assessment reports
"""
import os
import uuid
from datetime import datetime
from typing import Dict, Optional
from fpdf import FPDF

from app.config import settings


class COPDReportPDF(FPDF):
    """Custom PDF class for COPD assessment reports."""

    def header(self):
        # Top colored bar
        self.set_fill_color(26, 82, 118)
        self.rect(0, 0, 210, 30, 'F')
        self.set_font("Helvetica", "B", 20)
        self.set_text_color(255, 255, 255)
        self.set_y(6)
        self.cell(0, 10, "COPD Risk Assessment Report", ln=True, align="C")
        self.set_font("Helvetica", "", 9)
        self.set_text_color(200, 220, 240)
        self.cell(0, 6, "AI-Powered Respiratory Health Screening System", ln=True, align="C")
        self.set_y(34)

    def footer(self):
        self.set_y(-20)
        self.set_draw_color(26, 82, 118)
        self.line(10, self.get_y(), 200, self.get_y())
        self.ln(3)
        self.set_font("Helvetica", "I", 8)
        self.set_text_color(128, 128, 128)
        self.cell(95, 10, f"Generated on {datetime.utcnow().strftime('%B %d, %Y')}", align="L")
        self.cell(95, 10, f"Page {self.page_no()}/{{nb}}", align="R")

    def section_title(self, title: str):
        self.ln(2)
        self.set_fill_color(26, 82, 118)
        self.set_font("Helvetica", "B", 12)
        self.set_text_color(255, 255, 255)
        self.cell(0, 9, f"  {title}", ln=True, fill=True)
        self.ln(3)

    def add_key_value(self, key: str, value: str, bold_value: bool = False):
        self.set_font("Helvetica", "", 10)
        self.set_text_color(80, 80, 80)
        self.cell(55, 7, f"{key}:", align="L")
        self.set_font("Helvetica", "B" if bold_value else "", 10)
        self.set_text_color(30, 30, 30)
        self.cell(0, 7, str(value), ln=True)

    def add_table_row(self, key: str, value: str, fill: bool = False):
        if fill:
            self.set_fill_color(240, 245, 250)
        self.set_font("Helvetica", "", 10)
        self.set_text_color(80, 80, 80)
        self.cell(55, 8, f"  {key}", border=0, fill=fill)
        self.set_font("Helvetica", "B", 10)
        self.set_text_color(30, 30, 30)
        self.cell(0, 8, str(value), ln=True, border=0, fill=fill)

    def add_risk_badge(self, risk_level: str, risk_score: float):
        colors = {
            "LOW": (39, 174, 96),
            "MODERATE": (243, 156, 18),
            "HIGH": (231, 76, 60),
            "VERY HIGH": (192, 57, 43),
        }
        color = colors.get(risk_level, (128, 128, 128))

        # Risk score bar background
        self.ln(2)
        bar_x = 25
        bar_width = 160
        bar_height = 8
        y = self.get_y()

        # Background bar
        self.set_fill_color(230, 230, 230)
        self.rect(bar_x, y, bar_width, bar_height, 'F')

        # Filled portion
        filled_width = (risk_score / 100) * bar_width
        self.set_fill_color(*color)
        self.rect(bar_x, y, filled_width, bar_height, 'F')

        self.set_y(y + bar_height + 4)

        # Badge
        self.set_fill_color(*color)
        self.set_text_color(255, 255, 255)
        self.set_font("Helvetica", "B", 14)

        badge_text = f"  {risk_level} RISK  -  Score: {risk_score:.0f}/100  "
        badge_width = self.get_string_width(badge_text) + 12
        x = (210 - badge_width) / 2
        self.set_x(x)
        self.cell(badge_width, 12, badge_text, fill=True, ln=True, align="C")
        self.ln(4)

        self.set_text_color(0, 0, 0)

    def add_probability_bar(self, label: str, value: float, color_tuple: tuple):
        y = self.get_y()
        self.set_font("Helvetica", "", 9)
        self.set_text_color(60, 60, 60)
        self.cell(40, 7, label)

        bar_x = self.get_x()
        bar_width = 100
        bar_height = 5
        bar_y = y + 1

        # Background
        self.set_fill_color(230, 230, 230)
        self.rect(bar_x, bar_y, bar_width, bar_height, 'F')

        # Filled
        filled = (value / 100) * bar_width
        self.set_fill_color(*color_tuple)
        self.rect(bar_x, bar_y, filled, bar_height, 'F')

        self.set_x(bar_x + bar_width + 3)
        self.set_font("Helvetica", "B", 9)
        self.cell(20, 7, f"{value:.1f}%", ln=True)


class ReportGenerator:
    """Generates PDF reports for COPD assessments."""

    def __init__(self):
        os.makedirs(settings.REPORTS_DIR, exist_ok=True)

    def generate_report(
        self,
        user: Dict,
        assessment: Dict,
    ) -> str:
        pdf = COPDReportPDF()
        pdf.alias_nb_pages()
        pdf.add_page()

        # ---------- Patient Information ----------
        pdf.section_title("Patient Information")
        pdf.add_table_row("Name", user.get("name", "N/A"), fill=True)
        pdf.add_table_row("Email", user.get("email", "N/A"))
        if user.get("age"):
            pdf.add_table_row("Age", f"{user['age']} years", fill=True)
        if user.get("gender"):
            g = user["gender"]
            pdf.add_table_row("Gender", "Male" if g == "male" or g == 1 else "Female")
        if user.get("blood_type"):
            pdf.add_table_row("Blood Type", user["blood_type"], fill=True)
        pdf.add_table_row("Report Date",
                          datetime.utcnow().strftime("%B %d, %Y at %I:%M %p UTC"),
                          fill=not bool(user.get("blood_type")))
        pdf.ln(2)

        # ---------- Overall Risk ----------
        pdf.section_title("Overall Risk Assessment")
        risk_score = assessment.get("overall_risk_score", 0)
        risk_level = assessment.get("overall_risk_level", "UNKNOWN")
        pdf.add_risk_badge(risk_level, risk_score)

        # ---------- Symptoms Analysis ----------
        symptoms_result = assessment.get("symptoms_result")
        symptoms_input = assessment.get("symptoms_input")

        if symptoms_result:
            pdf.section_title("Symptoms Analysis (DBN Model)")
            pdf.add_table_row("COPD Severity", symptoms_result.get("severity", "N/A"), fill=True)
            pdf.add_table_row("Risk Score", f"{symptoms_result.get('risk_score', 0)}/100")
            pdf.add_table_row("Model Confidence", f"{symptoms_result.get('confidence', 0):.1f}%", fill=True)
            pdf.ln(3)

            # Class probabilities with visual bars
            class_probs = symptoms_result.get("class_probabilities", {})
            if class_probs:
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(26, 82, 118)
                pdf.cell(0, 8, "  Severity Probability Distribution", ln=True)
                pdf.ln(1)

                severity_colors = {
                    "MILD": (39, 174, 96),
                    "MODERATE": (243, 156, 18),
                    "SEVERE": (231, 76, 60),
                    "VERY SEVERE": (192, 57, 43),
                }
                for cls, prob in class_probs.items():
                    color = severity_colors.get(cls.upper(), (100, 100, 100))
                    pdf.add_probability_bar(f"  {cls}", float(prob), color)
                pdf.ln(2)

            # Input symptoms in a clean table
            if symptoms_input:
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(26, 82, 118)
                pdf.cell(0, 8, "  Reported Clinical Data", ln=True)
                pdf.ln(1)

                symptom_labels = {
                    "age": "Age",
                    "pack_history": "Pack-years History",
                    "cat_score": "CAT Score",
                    "had_score": "HAD Score",
                    "gender": "Gender",
                    "smoking": "Smoking Status",
                    "diabetes": "Diabetes",
                    "muscular": "Muscular Issues",
                    "hypertension": "Hypertension",
                    "atrial_fib": "Atrial Fibrillation",
                    "ihd": "Ischemic Heart Disease",
                }
                idx = 0
                for key, label in symptom_labels.items():
                    val = symptoms_input.get(key, "N/A")
                    if key == "gender":
                        val = "Male" if val == 1 else "Female"
                    elif key == "smoking":
                        val = {0: "Never", 1: "Former", 2: "Current"}.get(val, str(val))
                    elif key in ["diabetes", "muscular", "hypertension", "atrial_fib", "ihd"]:
                        val = "Yes" if val == 1 else "No"
                    pdf.add_table_row(label, str(val), fill=(idx % 2 == 0))
                    idx += 1
                pdf.ln(2)

        # ---------- Sound Analysis ----------
        sound_result = assessment.get("sound_result")
        if sound_result:
            pdf.section_title("Breathing Sound Analysis")
            
            # Audio source indicator with filename
            combined = assessment.get("combined_result") or {}
            audio_source = combined.get("audio_source", "recorded")
            audio_filename = assessment.get("audio_filename")
            
            # Display audio source information
            if audio_source == "recorded":
                pdf.add_table_row("Audio Source", "Recorded using device microphone", fill=True)
            else:
                # Uploaded from device
                source_info = "Uploaded from device"
                if audio_filename:
                    source_info += f" - {audio_filename}"
                pdf.add_table_row("Audio Source", source_info, fill=True)
            
            # Classification and confidence
            pdf.add_table_row(
                "Classification",
                sound_result.get("label", sound_result.get("classification", "N/A")),
            )
            pdf.add_table_row("Confidence", f"{sound_result.get('confidence', 0):.1f}%", fill=True)
            pdf.add_table_row(
                "Abnormal Sound",
                "Yes - Abnormal sounds detected" if sound_result.get("is_abnormal") else "No - Normal breathing pattern",
            )
            
            # Display raw probabilities for reference (if available)
            if sound_result.get("probabilities"):
                pdf.ln(2)
                pdf.set_font("Helvetica", "B", 10)
                pdf.set_text_color(26, 82, 118)
                pdf.cell(0, 8, "  Classification Probabilities", ln=True)
                pdf.ln(1)
                
                probs = sound_result.get("probabilities", {})
                colors = {
                    "Normal": (39, 174, 96),
                    "COPD": (231, 76, 60),
                }
                for classification, prob_val in probs.items():
                    color = colors.get(classification, (100, 100, 100))
                    pdf.add_probability_bar(f"  {classification}", float(prob_val), color)
            
            pdf.ln(2)

        # ---------- Recommendations ----------
        recommendations = []
        if symptoms_result:
            recommendations.extend(symptoms_result.get("recommendations", []))
        if assessment.get("combined_result"):
            recommendations.extend(
                assessment["combined_result"].get("recommendations", [])
            )
        if sound_result and sound_result.get("is_abnormal"):
            recommendations.extend([
                "Abnormal breathing sounds detected. Please consult a pulmonologist.",
                "Consider a spirometry test to assess lung function.",
            ])
        if not recommendations:
            recommendations = [
                "Maintain regular check-ups with your healthcare provider.",
                "Follow a healthy lifestyle with regular exercise.",
                "Avoid smoking and exposure to air pollutants.",
            ]

        # Deduplicate
        seen = set()
        unique_recs = []
        for r in recommendations:
            if r not in seen:
                seen.add(r)
                unique_recs.append(r)

        pdf.section_title("Recommendations")
        pdf.set_font("Helvetica", "", 10)
        pdf.set_text_color(30, 30, 30)
        for i, rec in enumerate(unique_recs, 1):
            pdf.set_fill_color(240, 245, 250) if i % 2 == 0 else pdf.set_fill_color(255, 255, 255)
            pdf.cell(8)
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(26, 82, 118)
            pdf.cell(8, 7, f"{i}.")
            pdf.set_font("Helvetica", "", 10)
            pdf.set_text_color(30, 30, 30)
            pdf.multi_cell(0, 7, rec)
            pdf.ln(1)

        # ---------- Disclaimer ----------
        pdf.ln(6)
        pdf.set_fill_color(255, 248, 230)
        pdf.set_draw_color(243, 156, 18)
        y = pdf.get_y()
        pdf.rect(10, y, 190, 22, 'DF')
        pdf.set_xy(14, y + 2)
        pdf.set_font("Helvetica", "B", 8)
        pdf.set_text_color(180, 120, 0)
        pdf.cell(0, 5, "DISCLAIMER", ln=True)
        pdf.set_x(14)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(120, 80, 0)
        pdf.multi_cell(
            182,
            4,
            "This report is generated by an AI-based assessment system and is NOT a substitute for professional "
            "medical diagnosis. Please consult a qualified healthcare provider for proper evaluation and treatment. "
            "The risk scores and recommendations are based on statistical models and should be interpreted by a medical professional.",
        )

        # Save PDF
        file_name = f"copd_report_{uuid.uuid4().hex[:8]}_{datetime.utcnow().strftime('%Y%m%d')}.pdf"
        file_path = os.path.join(settings.REPORTS_DIR, file_name)
        pdf.output(file_path)

        return file_path, file_name


# Singleton
report_generator = ReportGenerator()