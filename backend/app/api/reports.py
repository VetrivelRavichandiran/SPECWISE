"""SPECWISE Reports API Routes"""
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
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak
from reportlab.lib.enums import TA_CENTER, TA_LEFT

router = APIRouter(prefix="/api/projects/{project_id}/reports", tags=["reports"])


def get_project(db: Session, project_id: int, user: User) -> Project:
    project = db.query(Project).filter(
        Project.id == project_id,
        Project.user_id == user.id
    ).first()
    if not project:
        raise HTTPException(status_code=404, detail="Project not found")
    return project


def generate_pdf_report(report_data: dict, output_path: str):
    """Generate a professional PDF report using ReportLab"""
    doc = SimpleDocTemplate(output_path, pagesize=A4,
                            leftMargin=0.75*inch, rightMargin=0.75*inch,
                            topMargin=0.75*inch, bottomMargin=0.75*inch)
    styles = getSampleStyleSheet()
    styles.add(ParagraphStyle(name='Accent', parent=styles['Heading1'],
                              textColor=colors.HexColor('#4F46E5'), spaceAfter=12))
    styles.add(ParagraphStyle(name='SubHead', parent=styles['Heading2'],
                              textColor=colors.HexColor('#1E293B'), spaceAfter=8))
    styles.add(ParagraphStyle(name='Body', parent=styles['Normal'], fontSize=9, leading=12))
    styles.add(ParagraphStyle(name='Meta', parent=styles['Normal'], fontSize=8, textColor=colors.grey))

    story = []
    project = report_data.get("project", {})
    summary = report_data.get("summary", {})

    # Title
    story.append(Paragraph("SPECWISE", styles['Accent']))
    story.append(Paragraph("Requirement Intelligence Report", styles['Heading1']))
    story.append(Spacer(1, 12))
    story.append(Paragraph(f"Project: {project.get('name', 'N/A')}", styles['Body']))
    if project.get("description"):
        story.append(Paragraph(f"Description: {project['description']}", styles['Body']))
    story.append(Paragraph(f"Generated: {project.get('created_at', 'N/A')}", styles['Meta']))
    story.append(Spacer(1, 20))

    # Summary table
    story.append(Paragraph("Analysis Summary", styles['SubHead']))
    summary_data = [
        ["Documents", "Requirements", "Ambiguities", "Contradictions", "Missing", "Risks"],
        [str(summary.get("total_documents", 0)),
         str(summary.get("total_requirements", 0)),
         str(summary.get("total_ambiguities", 0)),
         str(summary.get("total_contradictions", 0)),
         str(summary.get("total_missing", 0)),
         str(summary.get("total_risks", 0))]
    ]
    t = Table(summary_data, colWidths=[1.2*inch]*6)
    t.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor('#4F46E5')),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, -1), 8),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.grey),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor('#F8FAFC')),
    ]))
    story.append(t)
    story.append(Spacer(1, 20))

    # Requirements
    story.append(Paragraph("Extracted Requirements", styles['SubHead']))
    reqs = report_data.get("requirements", [])
    if reqs:
        for r in reqs:
            story.append(Paragraph(
                f"<b>{r['id']}</b> [{r['category']}] {r['statement']}",
                styles['Body']
            ))
            if r.get("evidence"):
                story.append(Paragraph(f"<i>Evidence: {r['evidence'][:100]}</i>", styles['Meta']))
            story.append(Spacer(1, 4))
    else:
        story.append(Paragraph("No requirements extracted.", styles['Body']))
    story.append(Spacer(1, 12))

    # Ambiguities
    story.append(Paragraph("Ambiguity Findings", styles['SubHead']))
    for a in report_data.get("ambiguities", []):
        story.append(Paragraph(
            f"<b>{a['id']}</b> ({a['severity']}): {a['description']}",
            styles['Body']
        ))
        if a.get("suggestion"):
            story.append(Paragraph(f"Suggestion: {a['suggestion']}", styles['Meta']))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 12))

    # Contradictions
    story.append(Paragraph("Contradiction Findings", styles['SubHead']))
    for c in report_data.get("contradictions", []):
        story.append(Paragraph(
            f"<b>{c['id']}</b> ({c['severity']}): {c['description']}",
            styles['Body']
        ))
        if c.get("resolution"):
            story.append(Paragraph(f"Resolution: {c['resolution']}", styles['Meta']))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 12))

    # Missing
    story.append(Paragraph("Missing Requirement Areas", styles['SubHead']))
    for m in report_data.get("missing", []):
        story.append(Paragraph(
            f"<b>{m['id']}</b> ({m['severity']}): {m['description']}",
            styles['Body']
        ))
        if m.get("suggestion"):
            story.append(Paragraph(f"Suggested: {m['suggestion']}", styles['Meta']))
        story.append(Spacer(1, 4))
    story.append(Spacer(1, 12))

    # Risks
    story.append(Paragraph("Risk Assessment", styles['SubHead']))
    for r in report_data.get("risks", []):
        story.append(Paragraph(
            f"<b>{r['id']}</b> ({r['severity'].upper()} | L:{r['likelihood']}/I:{r['impact']}): {r['description']}",
            styles['Body']
        ))
        if r.get("mitigation"):
            story.append(Paragraph(f"Mitigation: {r['mitigation']}", styles['Meta']))
        story.append(Spacer(1, 4))

    doc.build(story)


@router.get("", response_model=list[ReportResponse])
def list_reports(
    project_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    project = get_project(db, project_id, current_user)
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
    if not report_data:
        raise HTTPException(status_code=404, detail="No data available for report")

    # Generate PDF
    unique_id = uuid.uuid4().hex
    pdf_filename = f"report_{project_id}_{unique_id}.pdf"
    pdf_path = os.path.join(settings.UPLOAD_DIR, "reports", pdf_filename)
    os.makedirs(os.path.dirname(pdf_path), exist_ok=True)
    generate_pdf_report(report_data, pdf_path)

    # Save report record
    report = Report(
        project_id=project_id,
        title=f"Analysis Report - {project.name}",
        report_type=report_type,
        content_json=report_data,
        pdf_path=pdf_path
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
    report = db.query(Report).join(Project).filter(
        Report.id == report_id,
        Report.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    if not report.pdf_path or not os.path.exists(report.pdf_path):
        raise HTTPException(status_code=404, detail="PDF not found")
    with open(report.pdf_path, "rb") as f:
        content = f.read()
    return Response(
        content=content,
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename={os.path.basename(report.pdf_path)}"}
    )


@router.get("/{report_id}", response_model=ReportResponse)
def get_report(
    project_id: int,
    report_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    report = db.query(Report).join(Project).filter(
        Report.id == report_id,
        Report.project_id == project_id,
        Project.user_id == current_user.id
    ).first()
    if not report:
        raise HTTPException(status_code=404, detail="Report not found")
    return ReportResponse.model_validate(report)
