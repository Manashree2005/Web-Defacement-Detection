from io import BytesIO
from xml.sax.saxutils import escape
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet

def make_pdf(result):
    buffer = BytesIO()
    styles = getSampleStyleSheet()
    story = [Paragraph("WEB GUARD AI | Security Report", styles["Title"])]
    for key in ("id","url","scan_time","prediction","confidence","risk_level","defacement_status","crawl_status","crawl_message","title","description","links_count","forms_count","scripts_count","content"):
        value = str(result.get(key) if result.get(key) is not None else "Unavailable")
        story.extend([Paragraph(escape(key.replace("_"," ").title()+": "+value),styles["BodyText"]),Spacer(1,8)])
    for label, score in result.get("all_scores",{}).items():
        story.append(Paragraph(escape(f"{label}: {score*100:.2f}%"),styles["BodyText"]))
    story.append(Paragraph("URL predictions are preliminary; scores are not calibrated probabilities. Defacement is not confirmed.",styles["BodyText"]))
    SimpleDocTemplate(buffer).build(story)
    buffer.seek(0)
    return buffer
