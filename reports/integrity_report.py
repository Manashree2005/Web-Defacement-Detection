
from io import BytesIO
from datetime import datetime
from xml.sax.saxutils import escape

from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import (
    getSampleStyleSheet,
    ParagraphStyle
)
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.units import mm

from reportlab.platypus import (
    SimpleDocTemplate,
    Paragraph,
    Spacer,
    Table,
    TableStyle,
    HRFlowable
)

from reportlab.graphics.shapes import (
    Drawing,
    Rect,
    String
)


NAVY = colors.HexColor("#0B1729")
CYAN = colors.HexColor("#0891B2")
RED = colors.HexColor("#DC2626")
GREEN = colors.HexColor("#16A34A")
AMBER = colors.HexColor("#D97706")
GRAY = colors.HexColor("#64748B")
LIGHT = colors.HexColor("#E2E8F0")


def safe_text(value):

    if value is None:
        return "Unavailable"

    return escape(str(value)).replace(
        "\n", "<br/>"
    )


def flag(value):

    if value is True:
        return "Yes"

    if value is False:
        return "No"

    return "Unavailable"


def normalize_list(value):

    if value is None:
        return []

    if isinstance(value, (list, tuple)):
        return [str(item) for item in value]

    return [str(value)]


# ==========================================
# PDF HEADER AND FOOTER
# ==========================================

def draw_page(canvas, doc):

    width, height = A4

    canvas.saveState()

    canvas.setFillColor(NAVY)

    canvas.rect(
        0,
        height - 28 * mm,
        width,
        28 * mm,
        fill=1,
        stroke=0
    )

    canvas.setFillColor(colors.white)

    canvas.setFont("Helvetica-Bold", 20)

    canvas.drawString(
        18 * mm,
        height - 13 * mm,
        "WEB GUARD AI"
    )

    canvas.setFont("Helvetica", 9)

    canvas.drawString(
        18 * mm,
        height - 20 * mm,
        "WEBSITE INTEGRITY AND SECURITY REPORT"
    )

    canvas.setStrokeColor(LIGHT)

    canvas.line(
        18 * mm,
        18 * mm,
        width - 18 * mm,
        18 * mm
    )

    canvas.setFillColor(GRAY)

    canvas.setFont("Helvetica", 8)

    canvas.drawString(
        18 * mm,
        12 * mm,
        "WEB GUARD AI | Automated Security Analysis"
    )

    canvas.drawRightString(
        width - 18 * mm,
        12 * mm,
        f"Page {doc.page}"
    )

    canvas.restoreState()


# ==========================================
# SIMILARITY GRAPH
# ==========================================

def similarity_graph(similarity, risk_color):

    drawing = Drawing(450, 90)

    drawing.add(
        String(
            0, 70,
            "Website Content Similarity",
            fontName="Helvetica-Bold",
            fontSize=12,
            fillColor=NAVY
        )
    )

    if (
        not isinstance(similarity, (int, float))
        or isinstance(similarity, bool)
        or not 0 <= similarity <= 100
    ):

        drawing.add(
            String(
                0, 40,
                "Similarity unavailable",
                fontSize=12,
                fillColor=GRAY
            )
        )

        return drawing

    bar_width = 420

    drawing.add(
        Rect(
            0, 30,
            bar_width, 22,
            fillColor=LIGHT,
            strokeColor=None
        )
    )

    drawing.add(
        Rect(
            0, 30,
            bar_width * similarity / 100,
            22,
            fillColor=risk_color,
            strokeColor=None
        )
    )

    drawing.add(
        String(
            0, 12,
            f"Similarity: {similarity:.2f}%",
            fontSize=10,
            fillColor=NAVY
        )
    )

    drawing.add(
        String(
            220, 12,
            f"Similarity distance: {100-similarity:.2f}%",
            fontSize=10,
            fillColor=NAVY
        )
    )

    return drawing


# ==========================================
# GENERATE INTEGRITY PDF
# ==========================================

def generate_integrity_report(record):

    result = record.get("result")

    if not isinstance(result, dict):
        result = record

    report_id = record.get(
        "id",
        result.get("monitoring_id", "Unknown")
    )

    url = record.get(
        "url",
        result.get("url", "Unavailable")
    )

    status = record.get(
        "detection_status",
        result.get("status", "Unavailable")
    )

    risk = record.get(
        "risk_level",
        result.get("risk_level", "Unknown")
    )

    similarity = record.get(
        "similarity",
        result.get("similarity")
    )

    checked_at = record.get(
        "checked_at",
        result.get("checked_at")
    )

    risk_color = {
        "High": RED,
        "Medium": AMBER,
        "Low": GREEN
    }.get(risk, GRAY)

    buffer = BytesIO()

    document = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        rightMargin=18 * mm,
        leftMargin=18 * mm,
        topMargin=36 * mm,
        bottomMargin=25 * mm,
        title="WEB GUARD AI Integrity Report",
        author="WEB GUARD AI"
    )

    styles = getSampleStyleSheet()

    styles.add(
        ParagraphStyle(
            name="WGTitle",
            fontName="Helvetica-Bold",
            fontSize=21,
            leading=26,
            textColor=NAVY,
            spaceAfter=12
        )
    )

    styles.add(
        ParagraphStyle(
            name="WGHeading",
            fontName="Helvetica-Bold",
            fontSize=14,
            leading=19,
            textColor=CYAN,
            spaceBefore=16,
            spaceAfter=10
        )
    )

    styles.add(
        ParagraphStyle(
            name="WGBody",
            fontName="Helvetica",
            fontSize=10,
            leading=15,
            textColor=NAVY,
            splitLongWords=True
        )
    )

    styles.add(
        ParagraphStyle(
            name="WGRisk",
            fontName="Helvetica-Bold",
            fontSize=16,
            leading=21,
            textColor=risk_color,
            alignment=TA_CENTER,
            spaceAfter=12
        )
    )

    styles.add(
        ParagraphStyle(
            name="WGAdded",
            parent=styles["WGBody"],
            textColor=GREEN,
            backColor=colors.HexColor("#F0FDF4"),
            borderPadding=7,
            spaceAfter=10
        )
    )

    styles.add(
        ParagraphStyle(
            name="WGRemoved",
            parent=styles["WGBody"],
            textColor=RED,
            backColor=colors.HexColor("#FEF2F2"),
            borderPadding=7,
            spaceAfter=10
        )
    )

    story = []

    def paragraph(text, style="WGBody"):

        return Paragraph(
            safe_text(text),
            styles[style]
        )

    def heading(text):

        story.append(
            paragraph(text, "WGHeading")
        )

    def detail_table(rows):

        data = [
            [
                paragraph(label),
                paragraph(value)
            ]
            for label, value in rows
        ]

        table = Table(
            data,
            colWidths=[55 * mm, 119 * mm]
        )

        table.setStyle(
            TableStyle([

                (
                    "BACKGROUND",
                    (0, 0), (0, -1),
                    colors.HexColor("#F1F5F9")
                ),

                (
                    "VALIGN",
                    (0, 0), (-1, -1),
                    "TOP"
                ),

                (
                    "GRID",
                    (0, 0), (-1, -1),
                    0.5, LIGHT
                ),

                (
                    "LEFTPADDING",
                    (0, 0), (-1, -1), 10
                ),

                (
                    "RIGHTPADDING",
                    (0, 0), (-1, -1), 10
                ),

                (
                    "TOPPADDING",
                    (0, 0), (-1, -1), 9
                ),

                (
                    "BOTTOMPADDING",
                    (0, 0), (-1, -1), 9
                )

            ])
        )

        story.append(table)

    # ======================================
    # SECTION 1: EXECUTIVE SUMMARY
    # ======================================

    story.append(
        paragraph(
            "Website Integrity Report",
            "WGTitle"
        )
    )

    detail_table([

        ("Report ID", f"WG-{report_id}"),

        ("Website URL", url),

        ("Integrity Check Time", checked_at),

        (
            "Report Generated",
            datetime.now().astimezone().isoformat(
                timespec="seconds"
            )
        )

    ])

    heading("01. Executive Summary")

    story.append(
        paragraph(
            f"{status} | {risk} Risk",
            "WGRisk"
        )
    )

    story.append(
        paragraph(
            result.get(
                "message",
                result.get(
                    "analysis",
                    "Website integrity assessment."
                )
            )
        )
    )

    story.append(Spacer(1, 12))

    story.append(
        similarity_graph(
            similarity,
            risk_color
        )
    )

    # ======================================
    # SECTION 2: DETECTION INDICATORS
    # ======================================

    heading("02. Detection Indicators")

    detail_table([

        (
            "Content Hash Changed",
            flag(result.get("hash_changed"))
        ),

        (
            "Website Title Changed",
            flag(result.get("title_changed"))
        ),

        (
            "Original Title",
            result.get("original_title")
        ),

        (
            "Current Title",
            result.get("current_title")
        ),

        (
            "Original Word Count",
            result.get("original_word_count")
        ),

        (
            "Current Word Count",
            result.get("current_word_count")
        ),

        ("Risk Level", risk)

    ])

    # ======================================
    # SECTION 3: SUSPICIOUS PHRASES
    # ======================================

    heading("03. Suspicious Phrase Analysis")

    phrases = result.get(
        "suspicious_keywords",
        result.get("suspicious_phrases")
    )

    if phrases is None:

        story.append(
            paragraph(
                "Suspicious phrase data unavailable."
            )
        )

    elif not phrases:

        story.append(
            paragraph(
                "No suspicious phrases reported."
            )
        )

    else:

        for phrase in normalize_list(phrases):

            story.append(
                paragraph(
                    "- " + phrase[:1000],
                    "WGRemoved"
                )
            )

    # ======================================
    # SECTION 4: CONTENT COMPARISON
    # ======================================

    heading("04. Content Comparison")

    for label, key, style in [

        (
            "Added Website Content",
            "added_content",
            "WGAdded"
        ),

        (
            "Removed Website Content",
            "removed_content",
            "WGRemoved"
        )

    ]:

        story.append(
            paragraph(label, "WGHeading")
        )

        raw_content = result.get(key)

        items = normalize_list(raw_content)

        if raw_content is None:

            story.append(
                paragraph("Content data unavailable.")
            )

        elif not items:

            story.append(
                paragraph("No changes reported.")
            )

        else:

            text = "\n\n".join(items)

            limit = 20000

            truncated = len(text) > limit

            text = text[:limit]

            # Small paragraphs allow page splitting.

            for start in range(0, len(text), 1500):

                story.append(
                    paragraph(
                        text[start:start + 1500],
                        style
                    )
                )

            if truncated:

                story.append(
                    paragraph(
                        "Content shortened for PDF reporting."
                    )
                )

    # ======================================
    # SECTION 5: RECOMMENDATIONS
    # ======================================

    heading("05. Recommended Security Actions")

    if risk == "High":

        actions = [

            "Verify whether the modifications were authorized.",

            "Review web server and application access logs.",

            "Preserve relevant evidence before remediation.",

            "Investigate unauthorized file or account changes.",

            "Restore verified content if compromise is confirmed."

        ]

    elif risk == "Medium":

        actions = [

            "Review the detected content modifications.",

            "Confirm recent website maintenance activities.",

            "Continue monitoring for suspicious changes."

        ]

    elif risk == "Low":

        actions = [

            "Continue routine website monitoring.",

            "Review any legitimate content modifications.",

            "Maintain verified backups and trusted baselines."

        ]

    else:

        actions = [

            "Repeat the integrity check if retrieval failed.",

            "Review available evidence manually.",

            "Do not assume the website is safe or compromised."

        ]

    for index, action in enumerate(actions, 1):

        story.append(
            paragraph(f"{index}. {action}")
        )

        story.append(Spacer(1, 6))

    # ======================================
    # SECTION 6: LIMITATIONS
    # ======================================

    heading("06. Assessment Limitations")

    story.append(
        paragraph(
            "This report compares retrieved website content "
            "against a trusted baseline. Similarity scores "
            "and suspicious phrases are detection indicators, "
            "not proof of an unauthorized modification. "
            "Dynamic content and legitimate updates may "
            "produce false alerts. Manual verification "
            "is required."
        )
    )

    story.append(Spacer(1, 15))

    story.append(
        HRFlowable(
            width="100%",
            color=LIGHT,
            thickness=1
        )
    )

    document.build(
        story,
        onFirstPage=draw_page,
        onLaterPages=draw_page
    )

    buffer.seek(0)

    return buffer
