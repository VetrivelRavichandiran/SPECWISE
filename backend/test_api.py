#!/usr/bin/env python3
"""SPECWISE API Integration Test"""
import requests
import json
import time

BASE = "http://127.0.0.1:8000/api"

def test_workflow():
    results = []
    
    # 1. Health check
    r = requests.get(f"{BASE}/health")
    results.append(("Health check", r.status_code == 200, r.json().get("status")))
    
    # 2. Register
    r = requests.post(f"{BASE}/auth/register", json={
        "email": f"test{int(time.time())}@specwise.com",
        "password": "testpass123",
        "full_name": "Test User"
    })
    ok = r.status_code == 201
    results.append(("Register user", ok, r.status_code))
    if not ok:
        print(f"Register failed: {r.text}")
        return results
    token = r.json()["access_token"]
    user = r.json()["user"]
    headers = {"Authorization": f"Bearer {token}"}
    
    # 3. Get me
    r = requests.get(f"{BASE}/auth/me", headers=headers)
    results.append(("Get current user", r.status_code == 200, r.json().get("email")))
    
    # 4. Create project
    r = requests.post(f"{BASE}/projects", headers=headers, json={
        "name": "E-Commerce Platform",
        "description": "Online store with payment integration"
    })
    ok = r.status_code == 201
    results.append(("Create project", ok, r.status_code))
    if not ok:
        print(f"Create project failed: {r.text}")
        return results
    project = r.json()
    pid = project["id"]
    
    # 5. List projects
    r = requests.get(f"{BASE}/projects", headers=headers)
    results.append(("List projects", r.status_code == 200, len(r.json())))
    
    # 6. Get project
    r = requests.get(f"{BASE}/projects/{pid}", headers=headers)
    results.append(("Get project", r.status_code == 200, r.json().get("name")))
    
    # 7. Upload document
    import io
    doc_content = """Project Specification: E-Commerce Platform

Functional Requirements:
1. The system shall allow users to create accounts with email and password.
2. The application must support online payment processing via credit cards.
3. Users should be able to browse products by category.
4. The system shall provide a shopping cart functionality.
5. The platform must support multiple users simultaneously.

Non-Functional Requirements:
6. The website should be fast and responsive.
7. The application must be user-friendly and intuitive.
8. The system should provide high availability.

Security Requirements:
9. All user data must be encrypted.
10. The system shall implement authentication for all user actions.
"""
    r = requests.post(f"{BASE}/projects/{pid}/documents", headers=headers,
        files={"file": ("test_spec.txt", io.BytesIO(doc_content.encode()), "text/plain")})
    ok = r.status_code == 201
    results.append(("Upload document", ok, r.status_code))
    if ok:
        doc = r.json()
        doc_id = doc["id"]
        results.append(("Document processed", doc["status"] == "processed", doc["status"]))
    else:
        print(f"Upload failed: {r.text}")
        return results
    
    # 8. List documents
    r = requests.get(f"{BASE}/projects/{pid}/documents", headers=headers)
    results.append(("List documents", r.status_code == 200, len(r.json())))
    
    # 9. Get document text
    r = requests.get(f"{BASE}/projects/{pid}/documents/{doc_id}/text", headers=headers)
    ok = r.status_code == 200 and len(r.json().get("text", "")) > 50
    results.append(("Get document text", ok, len(r.json().get("text", ""))))
    
    # 10. Run analysis
    r = requests.post(f"{BASE}/projects/{pid}/analyze", headers=headers)
    ok = r.status_code == 200
    results.append(("Run analysis", ok, r.status_code))
    if ok:
        session = r.json()
        results.append(("Requirements extracted", session["requirements_extracted"] > 0, session["requirements_extracted"]))
        results.append(("Ambiguities found", session["ambiguities_found"] >= 0, session["ambiguities_found"]))
        results.append(("Contradictions found", session["contradictions_found"] >= 0, session["contradictions_found"]))
        results.append(("Missing found", session["missing_found"] >= 0, session["missing_found"]))
        results.append(("Risks identified", session["risks_identified"] >= 0, session["risks_identified"]))
    
    # 11. List requirements
    r = requests.get(f"{BASE}/projects/{pid}/requirements", headers=headers)
    results.append(("List requirements", r.status_code == 200, len(r.json())))
    
    # 12. Update requirement
    reqs = r.json()
    if reqs:
        rid = reqs[0]["id"]
        r = requests.put(f"{BASE}/projects/{pid}/requirements/{rid}", headers=headers,
            json={"user_notes": "Test note"})
        results.append(("Update requirement", r.status_code == 200, r.json().get("user_notes")))
    
    # 13. List findings
    r = requests.get(f"{BASE}/projects/{pid}/findings", headers=headers)
    results.append(("List findings", r.status_code == 200, len(r.json())))
    
    # 14. Findings summary
    r = requests.get(f"{BASE}/projects/{pid}/findings/summary", headers=headers)
    results.append(("Findings summary", r.status_code == 200, r.json().get("total")))
    
    # 15. List risks
    r = requests.get(f"{BASE}/projects/{pid}/risks", headers=headers)
    results.append(("List risks", r.status_code == 200, len(r.json())))
    
    # 16. Risk matrix
    r = requests.get(f"{BASE}/projects/{pid}/risks/matrix", headers=headers)
    results.append(("Risk matrix", r.status_code == 200, r.json().get("total")))
    
    # 17. Evidence graph
    r = requests.get(f"{BASE}/projects/{pid}/graph", headers=headers)
    ok = r.status_code == 200 and len(r.json().get("nodes", [])) > 0
    results.append(("Evidence graph", ok, len(r.json().get("nodes", []))))
    
    # 18. AI status
    r = requests.get(f"{BASE}/projects/{pid}/ai-status", headers=headers)
    results.append(("AI status", r.status_code == 200, r.json().get("enabled")))
    
    # 19. Chat (should give graceful fallback)
    r = requests.post(f"{BASE}/projects/{pid}/chat", headers=headers, json={"message": "What are the security requirements?"})
    results.append(("AI chat", r.status_code == 200, "answer" in r.json()))
    
    # 20. Generate report
    r = requests.post(f"{BASE}/projects/{pid}/reports?report_type=full", headers=headers)
    ok = r.status_code == 201
    results.append(("Generate report", ok, r.status_code))
    if ok:
        report = r.json()
        report_id = report["id"]
        results.append(("Report PDF path", bool(report.get("pdf_path")), report.get("pdf_path")))
        
        # 21. Download report
        r = requests.get(f"{BASE}/projects/{pid}/reports/{report_id}/download", headers=headers)
        results.append(("Download report", r.status_code == 200, len(r.content)))
    
    # 22. Dashboard stats
    r = requests.get(f"{BASE}/dashboard", headers=headers)
    ok = r.status_code == 200 and r.json().get("total_projects", 0) >= 1
    results.append(("Dashboard stats", ok, r.json().get("total_projects")))
    
    # 23. User data isolation (different user can't see project)
    r2 = requests.post(f"{BASE}/auth/register", json={
        "email": f"test2{int(time.time())}@specwise.com",
        "password": "testpass123"
    })
    token2 = r2.json()["access_token"]
    headers2 = {"Authorization": f"Bearer {token2}"}
    r = requests.get(f"{BASE}/projects/{pid}", headers=headers2)
    results.append(("Data isolation", r.status_code == 404, r.status_code))
    
    # 24. Invalid login
    r = requests.post(f"{BASE}/auth/login", json={"email": "wrong@test.com", "password": "wrong"})
    results.append(("Invalid login rejected", r.status_code == 401, r.status_code))
    
    # 25. Delete project
    r = requests.delete(f"{BASE}/projects/{pid}", headers=headers)
    results.append(("Delete project", r.status_code == 204, r.status_code))
    
    return results

if __name__ == "__main__":
    print("=" * 60)
    print("SPECWISE API Integration Test")
    print("=" * 60)
    results = test_workflow()
    passed = sum(1 for _, ok, _ in results if ok)
    total = len(results)
    print(f"\n{'=' * 60}")
    print(f"Results: {passed}/{total} tests passed\n")
    for name, ok, detail in results:
        status = "✓ PASS" if ok else "✗ FAIL"
        print(f"  {status}  {name:30s} ({detail})")
    print("=" * 60)
    exit(0 if passed == total else 1)
