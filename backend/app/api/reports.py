"""SPECWISE Reports API Routes"""
import html
import os
import uuid
from fastapi import APIRouter, Depends, HTTPException, Response
from sqlalchemy.orm import Session
from app.core.database import get_db
from app.core.config import settings
from app.api.auth import get_current_user
from app.models import User, Project, Report
from app.schemas import ReportResponse
from app.services.analysis_service import generate_report_data
from reportlab.lib.pagesizes import A4
from reportlab.lib import colors
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.units import inch
from reportlab.platypus import (
    SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak,
)

router = APIRouter(prefix="/api/projects/{project_id}/reports", tags=["reports"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def esc(value) -> str:
    if value is None:
        return "Not available"
    return html.escape(str(value)).replace("\n", "<br/>")


def generate_pdf_report(data: dict, output_path: str) -> None:
    doc = SimpleDocTemplate(
        output_path, pagesize=A4,
        leftMargin=0.65 * inch, rightMargin=0.65 * inch,
        topMargin=0.65 * inch, bottomMargin=0.65 * inch,
        title="SPECWISE Requirement Intelligence Report")
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name="Accent", parent=styles["Heading1"],
                              textColor=colors.HexColor("#4F46E5"), spaceAfter=8))
    styles.add(ParagraphStyle(name="SubHead", parent=styles["Heading2"],
                              textColor=colors.HexColor("#1E293B"), spaceAfter=6,
                              fontSize=13))
    styles.add(ParagraphStyle(name="Body", parent=styles["Normal"],
                              fontSize=9, leading=12, spaceAfter=3))
    styles.add(ParagraphStyle(name="Meta", parent=styles["Normal"],
                              fontSize=8, textColor=colors.HexColor("#475569")))
    styles.add(ParagraphStyle(name="Cell", parent=styles["Normal"], fontSize=7.5, leading=9))

    story = []
    project = data.get("project", {})
    summary = data.get("summary", {})
    quality = data.get("quality", {})

    # 1. Project overview
    story.append(Paragraph("SPECWISE", styles["Accent"]))
    story.append(Paragraph("Requirement Intelligence Report", styles["Heading1"]))
    story.append(Spacer(1, 8))
    story.append(Paragraph(f"<b>Project:</b> {esc(project.get('name'))}", styles["Body"]))
    story.append(Paragraph(f"<b>Description:</b> {esc(project.get('description'))}", styles["Body"]))
    story.append(Paragraph(f"<b>Generated:</b> {esc(data.get('analysis', {}).get('completed_at'))}", styles["Meta"]))
    story.append(Paragraph(
        f"<b>Analysis method:</b> {esc(data.get('analysis', {}).get('method'))} "
        f"(deterministic rules, with optional verified model assistance)", styles["Meta"]))
    story.append(Spacer(1, 12))

    # 2. Executive summary
    story.append(Paragraph("1. Executive Summary", styles["SubHead"]))
    story.append(Paragraph(
        f"This report contains {summary.get('total_requirements', 0)} requirement(s) extracted "
        f"from {summary.get('total_documents', 0)} document(s). The analysis identified "
        f"{summary.get('total_ambiguities', 0)} ambiguity finding(s), "
        f"{summary.get('total_contradictions', 0)} contradiction or duplicate finding(s), "
        f"{summary.get('total_missing', 0)} completeness finding(s), "
        f"{summary.get('total_relationships', 0)} requirement relationship(s), and "
        f"{summary.get('total_risks', 0)} risk(s). The average heuristic requirement quality "
        f"score is {summary.get('avg_quality_score', 0)}/100.", styles["Body"]))
    story.append(Spacer(1, 10))

    # 3. Documents
    story.append(Paragraph("2. Uploaded Documents", styles["SubHead"]))
    docs = data.get("documents", [])
    if docs:
        rows = [["File", "Type", "Pages", "Size (bytes)", "Status"]]
        for d in docs:
            rows.append([esc(d.get("filename")), esc(d.get("type")),
                         esc(d.get("pages")), esc(d.get("size")), esc(d.get("status"))])
        table = Table(rows, colWidths=[2.3 * inch, 0.7 * inch, 0.6 * inch, 1.0 * inch, 1.1 * inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7.5),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No processed documents are linked to this report.", styles["Body"]))
    story.append(Spacer(1, 10))

    # 4. Requirement inventory
    story.append(Paragraph("3. Requirement Inventory", styles["SubHead"]))
    reqs = data.get("requirements", [])
    if reqs:
        rows = [["ID", "Category", "Priority", "Quality", "Statement"]]
        for r in reqs:
            rows.append([esc(r.get("id")), esc(r.get("category")), esc(r.get("priority")),
                         esc(r.get("quality_score")), Paragraph(esc(r.get("statement")), styles["Cell"])])
        table = Table(rows, colWidths=[0.9 * inch, 0.85 * inch, 0.55 * inch, 0.55 * inch, 3.4 * inch],
                      repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTNAME", (0, 0), (-1, 0), "Helvetica-Bold"),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No requirements extracted.", styles["Body"]))
    story.append(PageBreak())

    # 5. Quality scores
    story.append(Paragraph("4. Requirement Quality Scores", styles["SubHead"]))
    story.append(Paragraph(esc(quality.get("methodology")), styles["Meta"]))
    story.append(Spacer(1, 4))
    dims = quality.get("dimensions", {})
    if dims:
        rows = [["Dimension", "Score / 100"]] + [
            [k.replace("_", " ").title(), str(v)] for k, v in dims.items()]
        table = Table(rows, colWidths=[2.0 * inch, 1.5 * inch])
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("FONTSIZE", (0, 0), (-1, -1), 8),
        ]))
        story.append(table)
    for item in quality.get("weaknesses", [])[:8]:
        story.append(Paragraph(
            f"- <b>{esc(item.get('dimension'))}</b>: {esc(item.get('issue'))} "
            f"({item.get('count')} requirement(s))", styles["Body"]))
    story.append(Spacer(1, 8))

    # 6-8. Findings
    def add_findings(title, items):
        story.append(Paragraph(title, styles["SubHead"]))
        if not items:
            story.append(Paragraph("No findings in this category.", styles["Body"]))
        for item in items:
            story.append(Paragraph(
                f"<b>{esc(item.get('id'))}</b> [{esc(item.get('severity'))}] "
                f"{esc(item.get('title'))}", styles["Body"]))
            story.append(Paragraph(esc(item.get("description")), styles["Meta"]))
            evidence = item.get("evidence") or {}
            if evidence.get("quote"):
                story.append(Paragraph(
                    f"Evidence: \"{esc(evidence.get('quote'))}\" "
                    f"(document: {esc(evidence.get('source_document'))}, "
                    f"page: {esc(evidence.get('page'))})", styles["Meta"]))
            if item.get("suggestion"):
                story.append(Paragraph(f"Suggested correction: {esc(item.get('suggestion'))}",
                                       styles["Meta"]))
            if item.get("requirement_ids"):
                story.append(Paragraph(
                    "Affected: " + ", ".join(item.get("requirement_ids")), styles["Meta"]))
            story.append(Spacer(1, 3))
        story.append(Spacer(1, 6))

    add_findings("5. Ambiguity Findings", data.get("ambiguities", []))
    add_findings("6. Incompleteness Findings", data.get("missing", []))
    add_findings("7. Contradiction and Duplicate Findings", data.get("contradictions", []))
    story.append(PageBreak())

    # 9. Dependency analysis
    story.append(Paragraph("8. Dependency and Relationship Analysis", styles["SubHead"]))
    dependencies = data.get("dependencies", [])
    if dependencies:
        rows = [["Type", "Source", "Target", "Confidence", "Status", "Explanation"]]
        for d in dependencies[:80]:
            rows.append([esc(d.get("type")), esc(d.get("source")), esc(d.get("target")),
                         esc(d.get("confidence")), esc(d.get("status")),
                         Paragraph(esc(d.get("explanation")), styles["Cell"])])
        table = Table(rows, colWidths=[0.8 * inch, 0.75 * inch, 0.75 * inch, 0.6 * inch,
                                       0.65 * inch, 2.7 * inch], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No requirement relationships were detected.", styles["Body"]))
    story.append(Spacer(1, 10))

    # 10. Risks
    story.append(Paragraph("9. Risk Assessment", styles["SubHead"]))
    risks = data.get("risks", [])
    if risks:
        for r in risks:
            story.append(Paragraph(
                f"<b>{esc(r.get('id'))}</b> [{esc(r.get('severity')).upper()} | "
                f"L{esc(r.get('likelihood'))}/I{esc(r.get('impact'))} | "
                f"{esc(r.get('status'))}] {esc(r.get('description'))}", styles["Body"]))
            story.append(Paragraph(f"Mitigation: {esc(r.get('mitigation'))}", styles["Meta"]))
            story.append(Spacer(1, 3))
    else:
        story.append(Paragraph("No risks recorded.", styles["Body"]))
    story.append(PageBreak())

    # 11. Evidence traceability
    story.append(Paragraph("10. Evidence Traceability", styles["SubHead"]))
    traceability = data.get("traceability", [])
    if traceability:
        rows = [["Requirement", "Document", "Page", "Status", "Quote"]]
        for t in traceability[:80]:
            rows.append([esc(t.get("requirement")), esc(t.get("document")),
                         esc(t.get("page")), esc(t.get("status")),
                         Paragraph(esc(t.get("quote")), styles["Cell"])])
        table = Table(rows, colWidths=[1.0 * inch, 1.25 * inch, 0.45 * inch,
                                       0.55 * inch, 3.0 * inch], repeatRows=1)
        table.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#4F46E5")),
            ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
            ("FONTSIZE", (0, 0), (-1, -1), 7),
            ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
        ]))
        story.append(table)
    else:
        story.append(Paragraph("No traceability records.", styles["Body"]))
    story.append(Spacer(1, 10))

    # 12. Recommendations
    story.append(Paragraph("11. Recommended Corrections", styles["SubHead"]))
    recommendations = data.get("recommendations", [])
    if recommendations:
        for rec in recommendations[:40]:
            story.append(Paragraph(
                f"<b>{esc(rec.get('finding'))}</b> ({esc(rec.get('priority'))}): "
                f"{esc(rec.get('recommendation'))}", styles["Body"]))
            story.append(Paragraph(
                f"Problem: {esc(rec.get('problem'))} | Why it matters: {esc(rec.get('why'))}",
                styles["Meta"]))
            story.append(Spacer(1, 2))
    else:
        story.append(Paragraph("No open recommendations.", styles["Body"]))
    story.append(Spacer(1, 10))

    # 13. Outstanding
    story.append(Paragraph("12. Outstanding Issues", styles["SubHead"]))
    outstanding = data.get("outstanding", [])
    if outstanding:
        for f in outstanding:
            story.append(Paragraph(
                f"- {esc(f.get('id'))} [{esc(f.get('status'))}] {esc(f.get('title'))}",
                styles["Body"]))
    else:
        story.append(Paragraph("No outstanding issues. All findings are resolved or dismissed.",
                               styles["Body"]))
    story.append(Spacer(1, 10))

    # 14. Limitations
    story.append(Paragraph("13. Analysis Limitations", styles["SubHead"]))
    for limitation in data.get("limitations", []):
        story.append(Paragraph(f"- {esc(limitation)}", styles["Body"]))

    doc.build(story)


@router.get("", response_model=list[ReportResponse])
def list_reports(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    reports = db.query(Report).filter(
        Report.project_id == project_id
    ).order_by(Report.generated_at.desc()).all()
    return [ReportResponse.model_validate(r) for r in reports]


@router.post("", response_model=ReportResponse, status_code=201)
def generate_report(
    project_id: int,
    report_type: str = "full",
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
    report_data = generate_report_data(db, project_id)
    if not report_data or (not report_data.get("requirements")
                           and not report_data.get("documents")):
        raise HTTPException(
            status_code=400,
            detail="Upload a document and run the analysis before generating a report")

    unique_id = uuid.uuid4().hex
    pdf_filename = f"report_{project_id}_{unique_id}.pdf"
    pdf_path = os.path.join(settings.UPLOAD_DIR, "reports", pdf_filename)
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    generate_pdf_report(report_data, pdf_path)

    report = Report(
        project_id=project_id,
        title=f"Analysis Report - {project.name}",
        report_type=report_type,
        content_json=report_data,
        pdf_path=pdf_path,
    )
    db.add(report)
    db.commit()
    db.refresh(report)
    return ReportResponse.model_validate(report)


@router.get("/{report_id}/download")
def download_report(
    project_id: int,
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.project_id == project_id,
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if not report.pdf_path or not os.path.exists(report.pdf_path):
        raise HTTPException(status_code=404, detail="PDF file not found")
    with open(report.pdf_path, "rb") as handle:
        content = handle.read()
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition":
                 f"attachment; filename=specwise-report-{report.id}.pdf"},
    )


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    project_id: int,
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    get_project(db, project_id, current_user)
    report = db.query(Report).filter(
        Report.id == report_id,
        Report.project_id == project_id,
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse.model_validate(report)
