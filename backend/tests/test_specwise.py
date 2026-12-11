"""End-to-end API tests for SPECWISE.

Run from the backend folder:  python -m pytest tests -q
"""
import io
import os
import tempfile
import time
import uuid

import pytest

TMP = tempfile.mkdtemp(prefix="specwise-test-")
os.environ["DATABASE_URL"] = f"sqlite:///{os.path.join(TMP, 'test.db')}"
os.environ["UPLOAD_DIR"] = os.path.join(TMP, "uploads")
os.environ["SECRET_KEY"] = "test-secret-key"
os.environ["OPENAI_API_KEY"] = ""
os.environ["AI_ENABLED"] = "false"

from fastapi.testclient import TestClient  # noqa: E402
from reportlab.pdfgen import canvas  # noqa: E402
from app.main import app  # noqa: E402

SPEC_DOCUMENT = """Project Specification: Customer Portal

Functional Requirements:
1. The system shall respond to login requests within 100 milliseconds.
2. The system shall respond to login requests in at least 200 milliseconds.
3. The system shall allow administrators to export all customer records.
4. The system shall not allow administrators to export all customer records.
5. The system shall log every login attempt to the audit log.
6. The system must log every login attempt in the audit log.
7. The reporting module shall depend on the authentication service.
8. The system shall provide an authentication service.
9. The system must be fast and user-friendly.
"""


@pytest.fixture(scope="module")
def client():
    with TestClient(app) as test_client:
        yield test_client


def auth_headers(client, email=None):
    email = email or f"user-{uuid.uuid4().hex[:8]}@example.com"
    response = client.post("/api/auth/register", json={
        "email": email, "password": "StrongPass123", "full_name": "Test User"})
    assert response.status_code == 201, response.text
    return {"Authorization": f"Bearer {response.json()['access_token']}"}, email


def create_project(client, headers):
    response = client.post("/api/projects", headers=headers, json={
        "name": "Customer Portal", "description": "Portal specification"})
    assert response.status_code == 201, response.text
    return response.json()


def upload_document(client, headers, project_id):
    response = client.post(
        f"/api/projects/{project_id}/documents",
        headers=headers,
        files={"file": ("spec.txt", io.BytesIO(SPEC_DOCUMENT.encode()), "text/plain")},
    )
    assert response.status_code == 201, response.text
    return response.json()


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json()["status"] == "ok"


def _make_pdf() -> bytes:
    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer)
    pdf.drawString(72, 760, "1. The system shall respond to health checks within 50 milliseconds.")
    pdf.showPage()
    pdf.drawString(72, 760, "2. The system must retain audit records for 365 days.")
    pdf.showPage()
    pdf.save()
    return buffer.getvalue()


def test_pdf_page_evidence(client):
    headers, _ = auth_headers(client)
    project = create_project(client, headers)
    project_id = project["id"]

    response = client.post(
        f"/api/projects/{project_id}/documents", headers=headers,
        files={"file": ("spec.pdf", io.BytesIO(_make_pdf()), "application/pdf")})
    assert response.status_code == 201, response.text
    assert response.json()["page_count"] == 2

    response = client.post(f"/api/projects/{project_id}/analyze", headers=headers)
    assert response.status_code == 200, response.text
    reqs = client.get(f"/api/projects/{project_id}/requirements", headers=headers).json()
    assert reqs
    pages = {r["page_number"] for r in reqs}
    assert pages <= {1, 2}
    assert pages & {1, 2}, "PDF requirements must keep a real page number"
    for req in reqs:
        assert req["evidence"]


def test_full_workflow(client):
    headers, email = auth_headers(client)
    other_headers, _ = auth_headers(client)

    # Protected route
    assert client.get("/api/projects").status_code == 401

    project = create_project(client, headers)
    project_id = project["id"]

    # Data isolation
    assert client.get(f"/api/projects/{project_id}", headers=other_headers).status_code == 404
    assert client.get(f"/api/projects/{project_id}/requirements",
                      headers=other_headers).status_code == 404

    doc = upload_document(client, headers, project_id)
    assert doc["status"] == "processed"
    assert doc["page_count"] == 1

    # Run analysis
    response = client.post(f"/api/projects/{project_id}/analyze", headers=headers)
    assert response.status_code == 200, response.text
    session = response.json()
    assert session["status"] == "completed"
    assert session["requirements_extracted"] >= 8
    assert session["conflicts_found"] >= 1
    assert session["duplicates_found"] >= 1
    assert session["dependencies_found"] >= 1
    assert 0 < session["avg_quality_score"] <= 100

    # Requirements carry evidence and quality scores
    reqs = client.get(f"/api/projects/{project_id}/requirements", headers=headers).json()
    assert len(reqs) == session["requirements_extracted"]
    for req in reqs:
        assert req["evidence"], f"missing evidence for {req['external_id']}"
        assert 0 <= req["quality_score"] <= 100
        assert req["source_location"] == "spec.txt"
        # TXT has no reliable pages; the page must not be invented.
        assert req["page_number"] is None
    vague = [r for r in reqs if "fast and user-friendly" in r["statement"]]
    assert vague and vague[0]["quality_score"] < 70

    # Findings are evidence-linked to requirements
    findings = client.get(f"/api/projects/{project_id}/findings", headers=headers).json()
    assert findings
    types = {f["finding_type"] for f in findings}
    assert "ambiguity" in types
    assert "contradiction" in types
    for finding in findings:
        if finding["finding_type"] in ("ambiguity", "contradiction"):
            assert finding["evidence"], f"finding {finding['external_id']} has no evidence"
            assert finding["related_requirement_ids"], "finding is not linked to a requirement"

    # Relationships: conflicts, duplicates, dependencies
    rels = client.get(f"/api/projects/{project_id}/relationships", headers=headers).json()
    rel_types = {r["rel_type"] for r in rels}
    assert "conflicts_with" in rel_types
    assert "duplicates" in rel_types
    assert "depends_on" in rel_types
    for rel in rels:
        assert rel["confidence"] > 0
        assert rel["explanation"]
        assert rel["source_external_id"] and rel["target_external_id"]

    numeric_conflict = next(
        r for r in rels if r["rel_type"] == "conflicts_with"
        and "100" in (r["explanation"] or "") and "200" in (r["explanation"] or ""))
    assert numeric_conflict["status"] == "detected"

    # Accept a relationship and confirm persistence
    response = client.put(
        f"/api/projects/{project_id}/relationships/{numeric_conflict['id']}",
        headers=headers, json={"status": "accepted"})
    assert response.status_code == 200
    assert response.json()["status"] == "accepted"

    # Impact analysis from the stricter numeric requirement
    source_req = next(r for r in reqs if "within 100 milliseconds" in r["statement"])
    impact = client.get(
        f"/api/projects/{project_id}/requirements/{source_req['id']}/impact",
        headers=headers).json()
    assert impact["affected_count"] >= 1
    assert impact["directly_affected"]
    assert "risk_note" in impact

    # Quality analytics
    quality = client.get(f"/api/projects/{project_id}/quality", headers=headers).json()
    assert quality["requirement_count"] == len(reqs)
    assert 0 <= quality["project_score"] <= 100
    assert set(quality["dimensions"]) == {
        "clarity", "completeness", "testability", "consistency",
        "traceability", "measurability"}
    assert quality["weaknesses"]

    # Issue lifecycle
    ambiguity = next(f for f in findings if f["finding_type"] == "ambiguity")
    response = client.put(
        f"/api/projects/{project_id}/findings/{ambiguity['id']}",
        headers=headers, json={"status": "resolved", "user_notes": "Fixed wording"})
    assert response.status_code == 200
    assert response.json()["status"] == "resolved"
    assert response.json()["resolved"] is True

    response = client.put(
        f"/api/projects/{project_id}/findings/{ambiguity['id']}",
        headers=headers, json={"status": "dismissed"})
    assert response.status_code == 400  # dismissal requires a reason
    response = client.put(
        f"/api/projects/{project_id}/findings/{ambiguity['id']}",
        headers=headers, json={"status": "dismissed", "resolution_reason": "Accepted risk"})
    assert response.status_code == 200
    history = client.get(
        f"/api/projects/{project_id}/findings/{ambiguity['id']}/history",
        headers=headers).json()
    assert len(history) >= 2

    # Risk lifecycle
    risks = client.get(f"/api/projects/{project_id}/risks", headers=headers).json()
    assert risks
    response = client.put(
        f"/api/projects/{project_id}/risks/{risks[0]['id']}",
        headers=headers, json={"resolution_status": "mitigated", "user_notes": "Plan added"})
    assert response.status_code == 200
    assert response.json()["resolution_status"] == "mitigated"

    # Dashboard reflects the data
    dashboard = client.get("/api/dashboard", headers=headers).json()
    assert dashboard["total_projects"] >= 1
    assert dashboard["total_requirements"] >= 8
    assert dashboard["resolved_findings"] >= 0
    assert dashboard["avg_quality_score"] > 0

    # Report generation and PDF download
    response = client.post(f"/api/projects/{project_id}/reports", headers=headers)
    assert response.status_code == 201, response.text
    report = response.json()
    assert report["pdf_path"]
    download = client.get(
        f"/api/projects/{project_id}/reports/{report['id']}/download", headers=headers)
    assert download.status_code == 200
    assert download.content.startswith(b"%PDF")
    assert len(download.content) > 3000

    # Grounded assistant
    chat = client.post(
        f"/api/projects/{project_id}/chat", headers=headers,
        json={"message": "Show the login requirements"})
    assert chat.status_code == 200, chat.text
    assert chat.json()["answer"]
    assert "method" in chat.json()
    history = client.get(
        f"/api/projects/{project_id}/chat/history", headers=headers).json()
    assert len(history) == 2

    # Second analysis + comparison
    response = client.post(f"/api/projects/{project_id}/analyze", headers=headers)
    assert response.status_code == 200
    comparison = client.get(
        f"/api/projects/{project_id}/analysis/compare", headers=headers).json()
    assert comparison["from_session"] and comparison["to_session"]
    assert "quality_change" in comparison
    assert comparison["message"] is None

    # Evidence graph uses stored data and requirement-to-requirement edges
    graph = client.get(f"/api/projects/{project_id}/graph", headers=headers).json()
    assert graph["nodes"] and graph["edges"]
    edge_types = {e["type"] for e in graph["edges"]}
    assert "derived_from" in edge_types
    assert "conflicts_with" in edge_types

    # Profile and password update
    response = client.put("/api/auth/me", headers=headers, json={"full_name": "Updated Name"})
    assert response.status_code == 200
    assert response.json()["full_name"] == "Updated Name"
    response = client.put("/api/auth/password", headers=headers, json={
        "current_password": "wrong-password", "new_password": "AnotherPass123"})
    assert response.status_code == 400
    response = client.put("/api/auth/password", headers=headers, json={
        "current_password": "StrongPass123", "new_password": "AnotherPass123"})
    assert response.status_code == 200
    login = client.post("/api/auth/login", json={
        "email": email, "password": "AnotherPass123"})
    assert login.status_code == 200

    # Delete project and confirm it is gone
    response = client.delete(f"/api/projects/{project_id}", headers=headers)
    assert response.status_code == 204
    assert client.get(f"/api/projects/{project_id}", headers=headers).status_code == 404
