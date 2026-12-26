from io import BytesIO
from typing import Any, Dict, List
from xml.sax.saxutils import escape, quoteattr

from reportlab.lib import colors
from reportlab.lib.enums import TA_CENTER
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import inch
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table

GREEN = colors.HexColor("#0E5A47")
SECTIONS = [
    ("Executive Summary", "executive_summary"),
    ("Market Analysis", "market_analysis"),
    ("Competitor Landscape", "competitor_landscape"),
    ("Financial Analysis", "financial_analysis"),
    ("Risk Analysis", "risk_analysis"),
    ("Strategic Recommendation", "recommendation"),
]
ANSWER = [("For", "reason_for"), ("Against", "reason_against"), ("Next step", "next_step")]
LISTS = [
    ("Assumptions", "assumptions"),
    ("Open Questions", "unresolved_questions"),
    ("Missing Research", "missing_work"),
    ("Reviewer's Concerns", "reviewer_issues"),
]


def _text(value: Any) -> str:
    # The built-in PDF fonts have no rupee sign
    return escape(str(value).replace("₹", "INR ")).replace("\n", "<br/>")


def _comparison(comparison: Dict[str, Any], styles) -> Table:
    small = ParagraphStyle("Cell", parent=styles["BodyText"], fontSize=8.5, leading=11)

    def cell(value: str, bold: bool = False) -> Paragraph:
        return Paragraph(f"<b>{_text(value)}</b>" if bold else _text(value), small)

    options, winner = comparison["options"], comparison["winner"]
    rows = [[cell("")] + [cell(o + (" (best overall)" if o == winner else ""), True) for o in options]]
    for row in comparison["rows"]:
        rows.append([cell(row["criterion"], True)] + [
            cell(v, o == row["best"]) for o, v in zip(options, row["values"], strict=True)
        ])
    width = 7 * inch / (len(options) + 1)
    table = Table(rows, colWidths=[width] * (len(options) + 1), repeatRows=1)
    table.setStyle([("GRID", (0, 0), (-1, -1), 0.5, colors.HexColor("#CFDED6")),
                    ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#D9EBE2")),
                    ("VALIGN", (0, 0), (-1, -1), "TOP")])
    return table


class PDFService:
    @staticmethod
    def generate_report(job: Dict[str, Any], sources: List[Dict[str, Any]]) -> bytes:
        styles = getSampleStyleSheet()
        title = ParagraphStyle("ReportTitle", parent=styles["Heading1"], alignment=TA_CENTER,
                               textColor=GREEN, fontSize=22, spaceAfter=20)
        heading = ParagraphStyle("ReportHeading", parent=styles["Heading2"], textColor=GREEN,
                                 spaceBefore=12, spaceAfter=6)
        normal = styles["BodyText"]
        report = job["report"]

        def fact(label: str, value: Any) -> Paragraph:
            return Paragraph(f"<b>{label}:</b> {_text(value)}", normal)

        story: list = [
            Paragraph("OrchestrAI", title),
            Paragraph("Executive Business Intelligence Report", styles["Heading2"]),
            Spacer(1, 0.2 * inch),
            fact("Research question", job["query"]),
            fact("Status", "Complete" if job["status"] == "completed" else "Partly complete"),
            fact("Generated", f"{job.get('finished_at') or job['created_at']:%d %B %Y, %H:%M} UTC"),
        ]
        if not sources:
            story.append(fact(
                "Warning", "This report has no web sources. It comes from the AI model's general "
                "knowledge, so facts and figures may be wrong or outdated.",
            ))
        evidence = job.get("evidence")
        if evidence:
            story.append(fact(
                "Evidence score", f"{evidence['score']} of 100. This measures how well the report is "
                "backed by sources, not the chance that the recommendation is right.",
            ))

        if report.get("headline"):
            story += [Paragraph(_text(report["headline"]), heading),
                      Paragraph(_text(report.get("why", "")), normal)]
            story += [fact(label, report[key]) for label, key in ANSWER if report.get(key)]
        if report.get("comparison"):
            story += [Paragraph("Comparison", heading), _comparison(report["comparison"], styles)]
        if report.get("what_changed"):
            story.append(Paragraph("What Changed Since the Last Report", heading))
            story += [Paragraph(f"&bull; {_text(c)}", normal) for c in report["what_changed"]]
        for name, key in SECTIONS:
            if report.get(key):
                story += [Paragraph(name, heading), Paragraph(_text(report[key]), normal)]
        for name, key in LISTS:
            if report.get(key):
                story.append(Paragraph(name, heading))
                story += [Paragraph(f"&bull; {_text(item)}", normal) for item in report[key]]
        if sources:
            story.append(Paragraph("Sources", heading))
            for s in sources:
                if s.get("kind") == "file":
                    story.append(Paragraph(f"[{s['n']}] {_text(s['title'])} (your file)", normal))
                    continue
                story.append(Paragraph(
                    f"[{s['n']}] <a href={quoteattr(s['url'])} color='#0E5A47'>{_text(s['title'])}</a>, "
                    f"{_text(s['publisher'])}, published {_text(s['published'] or 'date unknown')}, "
                    f"retrieved {s['retrieved_at']:%Y-%m-%d}", normal,
                ))
        story += [Spacer(1, 0.3 * inch),
                  Paragraph("Generated by OrchestrAI. Check important facts before acting on them.",
                            styles["Italic"])]

        buffer = BytesIO()
        SimpleDocTemplate(
            buffer, title="OrchestrAI report", rightMargin=0.6 * inch, leftMargin=0.6 * inch,
            topMargin=0.7 * inch, bottomMargin=0.7 * inch,
        ).build(story)
        return buffer.getvalue()
