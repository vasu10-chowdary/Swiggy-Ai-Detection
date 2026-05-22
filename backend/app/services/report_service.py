"""
FakeProof AI — PDF Report Generation Service
Generates downloadable PDF fraud analysis reports using ReportLab.
"""

import logging
import os
from datetime import datetime
from typing import Any

from app.core.config import settings

logger = logging.getLogger(__name__)

try:
    from reportlab.lib.pagesizes import letter, A4
    from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
    from reportlab.lib.units import inch
    from reportlab.lib import colors
    from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, HRFlowable
    from reportlab.lib.enums import TA_CENTER, TA_LEFT, TA_RIGHT
    REPORTLAB_AVAILABLE = True
except ImportError:
    REPORTLAB_AVAILABLE = False
    logger.warning("ReportLab not available — PDF report generation disabled")


def generate_fraud_report(
    claim_data: dict[str, Any],
    analysis_data: dict[str, Any],
    user_name: str = "FakeProof AI User",
) -> str:
    """
    Generate a PDF fraud analysis report.

    Args:
        claim_data: Claim details dict
        analysis_data: Analysis result dict
        user_name: Name of the requesting user

    Returns:
        Absolute path to the generated PDF file
    """
    if not REPORTLAB_AVAILABLE:
        raise RuntimeError("ReportLab is not installed. Install it with: pip install reportlab")

    # Generate output path
    claim_id = str(claim_data.get("id", "unknown"))
    report_filename = f"fraud_report_{claim_id}.pdf"
    report_path = os.path.join(settings.REPORTS_DIR, report_filename)
    os.makedirs(settings.REPORTS_DIR, exist_ok=True)

    # ── Color scheme ───────────────────────────────────────────────────────────
    DARK_BG = colors.HexColor("#020818")
    NEON_BLUE = colors.HexColor("#00d4ff")
    NEON_RED = colors.HexColor("#ef4444")
    NEON_GREEN = colors.HexColor("#22c55e")
    NEON_ORANGE = colors.HexColor("#f97316")
    LIGHT_TEXT = colors.HexColor("#e2e8f0")
    MUTED_TEXT = colors.HexColor("#94a3b8")
    CARD_BG = colors.HexColor("#0a1848")

    # Risk level colors
    risk_colors = {
        "low": NEON_GREEN,
        "medium": NEON_ORANGE,
        "high": NEON_ORANGE,
        "critical": NEON_RED,
    }
    risk_level = analysis_data.get("risk_level", "unknown")
    risk_color = risk_colors.get(risk_level, NEON_ORANGE)

    # ── Document setup ─────────────────────────────────────────────────────────
    doc = SimpleDocTemplate(
        report_path,
        pagesize=A4,
        rightMargin=0.75 * inch,
        leftMargin=0.75 * inch,
        topMargin=1 * inch,
        bottomMargin=0.75 * inch,
    )

    styles = getSampleStyleSheet()
    story = []

    # ── Header ─────────────────────────────────────────────────────────────────
    story.append(Paragraph(
        '<font color="#00d4ff" size="20"><b>🛡️ FakeProof AI</b></font>',
        ParagraphStyle('Header', fontName='Helvetica-Bold', fontSize=20, textColor=NEON_BLUE, alignment=TA_CENTER)
    ))
    story.append(Paragraph(
        'Fraud Detection Analysis Report',
        ParagraphStyle('SubHeader', fontName='Helvetica', fontSize=12, textColor=MUTED_TEXT, alignment=TA_CENTER, spaceAfter=20)
    ))
    story.append(HRFlowable(width="100%", thickness=1, color=NEON_BLUE, spaceAfter=20))

    # ── Report metadata ────────────────────────────────────────────────────────
    meta_data = [
        ['Generated:', datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')],
        ['Requested by:', user_name],
        ['Claim ID:', str(claim_data.get('id', 'N/A'))[:16] + '...'],
        ['Claim Type:', claim_data.get('claim_type', 'N/A').replace('_', ' ').title()],
        ['Model Version:', analysis_data.get('model_version', '1.0.0')],
    ]
    meta_table = Table(meta_data, colWidths=[2 * inch, 4.5 * inch])
    meta_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (0, -1), MUTED_TEXT),
        ('TEXTCOLOR', (1, 0), (1, -1), LIGHT_TEXT),
        ('ROWBACKGROUNDS', (0, 0), (-1, -1), [CARD_BG, DARK_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 5),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 5),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
    ]))
    story.append(meta_table)
    story.append(Spacer(1, 20))

    # ── Verdict Banner ─────────────────────────────────────────────────────────
    trust_score = analysis_data.get('trust_score', 0)
    fraud_prob = analysis_data.get('fraud_probability', 0) * 100

    verdicts = {
        'critical': f'🔴 CRITICAL — ALMOST CERTAINLY FRAUDULENT',
        'high': f'🚨 HIGH RISK — LIKELY FRAUDULENT',
        'medium': f'⚠️  MEDIUM RISK — SUSPICIOUS CONTENT',
        'low': f'✅ LOW RISK — APPEARS AUTHENTIC',
    }
    verdict = verdicts.get(risk_level, '⚠️  UNKNOWN RISK LEVEL')

    verdict_data = [[verdict]]
    verdict_table = Table(verdict_data, colWidths=[6.5 * inch])
    verdict_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, -1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 13),
        ('TEXTCOLOR', (0, 0), (-1, -1), risk_color),
        ('BACKGROUND', (0, 0), (-1, -1), CARD_BG),
        ('TOPPADDING', (0, 0), (-1, -1), 12),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 12),
        ('LEFTPADDING', (0, 0), (-1, -1), 15),
        ('BOX', (0, 0), (-1, -1), 2, risk_color),
    ]))
    story.append(verdict_table)
    story.append(Spacer(1, 20))

    # ── Core Scores ────────────────────────────────────────────────────────────
    story.append(Paragraph(
        'Core Detection Scores',
        ParagraphStyle('SectionHeader', fontName='Helvetica-Bold', fontSize=12, textColor=NEON_BLUE, spaceAfter=8)
    ))

    scores_data = [
        ['Metric', 'Score', 'Assessment'],
        ['Trust Score', f'{trust_score:.1f} / 100', '✅ Authentic' if trust_score > 70 else ('⚠️ Suspicious' if trust_score > 40 else '🚫 Fraudulent')],
        ['Fraud Probability', f'{fraud_prob:.1f}%', f'Risk: {risk_level.upper()}'],
        ['AI Generation Likelihood', f'{analysis_data.get("ai_generated_probability", 0)*100:.1f}%', ''],
        ['Duplicate Probability', f'{analysis_data.get("duplicate_probability", 0)*100:.1f}%', ''],
        ['Manipulation Probability', f'{analysis_data.get("manipulation_probability", 0)*100:.1f}%', ''],
        ['Pipeline Confidence', f'{analysis_data.get("confidence", 0)*100:.1f}%', ''],
    ]

    scores_table = Table(scores_data, colWidths=[2.5 * inch, 2 * inch, 2 * inch])
    scores_table.setStyle(TableStyle([
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
        ('FONTSIZE', (0, 0), (-1, -1), 9),
        ('TEXTCOLOR', (0, 0), (-1, 0), NEON_BLUE),
        ('TEXTCOLOR', (0, 1), (-1, -1), LIGHT_TEXT),
        ('BACKGROUND', (0, 0), (-1, 0), CARD_BG),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [DARK_BG, CARD_BG]),
        ('TOPPADDING', (0, 0), (-1, -1), 7),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 7),
        ('LEFTPADDING', (0, 0), (-1, -1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#1a3080')),
    ]))
    story.append(scores_table)
    story.append(Spacer(1, 20))

    # ── Detector Breakdown ─────────────────────────────────────────────────────
    detector_scores = analysis_data.get('detector_scores', {})
    if detector_scores:
        story.append(Paragraph(
            'Detection Module Breakdown',
            ParagraphStyle('SectionHeader', fontName='Helvetica-Bold', fontSize=12, textColor=NEON_BLUE, spaceAfter=8)
        ))

        det_data = [['Module', 'Score', 'Confidence', 'Top Finding']]
        detector_labels = {
            'metadata': 'Metadata Analysis',
            'compression': 'Compression Analysis',
            'ai_detector': 'AI/GAN Detector',
            'duplicate': 'Duplicate Detection',
            'ocr': 'OCR Text Analysis',
            'spatial': 'Spatial Consistency',
        }
        for key, result in detector_scores.items():
            label = detector_labels.get(key, key)
            findings = result.get('findings', ['No findings'])
            top_finding = findings[0][:60] + '...' if findings and len(findings[0]) > 60 else (findings[0] if findings else 'N/A')
            det_data.append([
                label,
                f"{result.get('score', 0)*100:.0f}%",
                f"{result.get('confidence', 0)*100:.0f}%",
                top_finding,
            ])

        det_table = Table(det_data, colWidths=[1.8 * inch, 0.8 * inch, 0.9 * inch, 3 * inch])
        det_table.setStyle(TableStyle([
            ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
            ('FONTNAME', (0, 1), (-1, -1), 'Helvetica'),
            ('FONTSIZE', (0, 0), (-1, -1), 8),
            ('TEXTCOLOR', (0, 0), (-1, 0), NEON_BLUE),
            ('TEXTCOLOR', (0, 1), (-1, -1), LIGHT_TEXT),
            ('BACKGROUND', (0, 0), (-1, 0), CARD_BG),
            ('ROWBACKGROUNDS', (0, 1), (-1, -1), [DARK_BG, CARD_BG]),
            ('TOPPADDING', (0, 0), (-1, -1), 6),
            ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
            ('LEFTPADDING', (0, 0), (-1, -1), 8),
            ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor('#1a3080')),
        ]))
        story.append(det_table)
        story.append(Spacer(1, 20))

    # ── Explanation ────────────────────────────────────────────────────────────
    explanation = analysis_data.get('explanation_text', '')
    if explanation:
        story.append(Paragraph(
            'AI Explanation',
            ParagraphStyle('SectionHeader', fontName='Helvetica-Bold', fontSize=12, textColor=NEON_BLUE, spaceAfter=8)
        ))
        # Sanitize for ReportLab
        safe_explanation = explanation.replace('<', '&lt;').replace('>', '&gt;')
        story.append(Paragraph(
            safe_explanation[:1000],
            ParagraphStyle('Body', fontName='Helvetica', fontSize=9, textColor=LIGHT_TEXT, leading=14)
        ))

    # ── Footer ─────────────────────────────────────────────────────────────────
    story.append(Spacer(1, 30))
    story.append(HRFlowable(width="100%", thickness=0.5, color=MUTED_TEXT))
    story.append(Paragraph(
        'This report was generated automatically by FakeProof AI. '
        'Results should be reviewed by a qualified analyst before taking legal action.',
        ParagraphStyle('Disclaimer', fontName='Helvetica', fontSize=8, textColor=MUTED_TEXT,
                      alignment=TA_CENTER, spaceBefore=10)
    ))

    # Build PDF
    doc.build(story)
    logger.info(f"PDF report generated: {report_path}")
    return report_path
