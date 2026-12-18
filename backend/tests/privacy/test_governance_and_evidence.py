from __future__ import annotations

from app.database.models import AssessmentResult, Finding, Scan


def test_applicability_dsar_schedule_and_manual_evidence_lifecycle(api_client, test_db_session) -> None:
    db, _ = test_db_session

    # 1. Applicability Questionnaire
    apl_res = api_client.post(
        "/api/v1/applicability",
        json={
            "organizationName": "Oakridge Clinic",
            "hipaaCoveredEntity": True,
            "hipaaHandlesEphi": True,
            "gdprTargetsEuIndividuals": True,
            "gdprSpecialCategoryData": True,
        },
    )
    assert apl_res.status_code == 201
    assert apl_res.json()["hipaaApplicable"] == "APPLICABLE"
    assert apl_res.json()["gdprApplicable"] == "APPLICABLE"

    # 2. Seed a scan + assessment result for manual evidence review testing
    scan = Scan(
        target_url="https://clinic.test",
        domain="clinic.test",
        frameworks="BOTH",
        status="COMPLETED",
    )
    db.add(scan)
    db.flush()
    db.add(
        AssessmentResult(
            scan_id=scan.id,
            control_id="HIPAA-CHK-010",
            framework="HIPAA",
            status="MANUAL_REVIEW",
            manual_verification_required=True,
        )
    )
    finding = Finding(
        scan_id=scan.id,
        control_id="HIPAA-CHK-010",
        framework="HIPAA",
        title="Business Associate Agreements (BAAs)",
        description="Verify BAA",
        affected_url="https://clinic.test",
        control_reference="45 CFR §164.308(b)(1)",
        severity="Critical",
        assessment_status="MANUAL_REVIEW",
        lifecycle_status="In Review",
        manual_review_required=True,
    )
    db.add(finding)
    db.commit()

    # 3. Create Manual Evidence + Upload attachment + Reject unsafe extension + Approve
    mev_res = api_client.post(
        "/api/v1/evidence/manual",
        json={
            "scanId": scan.id,
            "controlId": "HIPAA-CHK-010",
            "category": "BAA",
            "description": "Executed vendor BAA",
            "reviewerName": "Elena Rostova",
            "reviewStatus": "PASS",
            "notes": "Verified signed BAA for cloud email relay.",
        },
    )
    assert mev_res.status_code == 201
    mev_id = mev_res.json()["id"]

    bad_upload = api_client.post(
        f"/api/v1/evidence/manual/{mev_id}/upload",
        files={"file": ("malware.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_upload.status_code == 403

    good_upload = api_client.post(
        f"/api/v1/evidence/manual/{mev_id}/upload",
        files={"file": ("vendor_baa.pdf", b"%PDF-1.4 sample baa", "application/pdf")},
    )
    assert good_upload.status_code == 200
    assert good_upload.json()["attachmentName"] == "vendor_baa.pdf"

    dl_res = api_client.get(f"/api/v1/evidence/manual/{mev_id}/download")
    assert dl_res.status_code == 200
    assert dl_res.content.startswith(b"%PDF-1.4")

    rev_res = api_client.patch(
        f"/api/v1/evidence/manual/{mev_id}/review",
        json={
            "approvalStatus": "APPROVED",
            "reviewStatus": "PASS",
            "approvedBy": "Chief Privacy Officer",
            "reviewerNotes": "BAA verified complete.",
        },
    )
    assert rev_res.status_code == 200
    assert rev_res.json()["approvalStatus"] == "APPROVED"

    db.expire_all()
    updated_ar = (
        db.query(AssessmentResult)
        .filter(AssessmentResult.scan_id == scan.id, AssessmentResult.control_id == "HIPAA-CHK-010")
        .first()
    )
    assert updated_ar is not None
    assert updated_ar.status == "PASS"
    assert updated_ar.approval_status == "APPROVED"

    # 4. Finding comments + history
    cmt_res = api_client.post(
        f"/api/v1/findings/{finding.id}/comments",
        json={"authorName": "Auditor", "comment": "Reviewed BAA attachment."},
    )
    assert cmt_res.status_code == 201
    assert len(api_client.get(f"/api/v1/findings/{finding.id}/comments").json()) == 1
    assert len(api_client.get(f"/api/v1/findings/{finding.id}/history").json()) == 1

    # 5. DSAR tracker
    dsar_res = api_client.post(
        "/api/v1/dsar",
        json={
            "scanId": scan.id,
            "rightType": "Erasure",
            "targetEndpoint": "https://clinic.test/account/delete",
            "status": "LEGAL_EXCEPTION",
            "legalExceptionNotes": "HIPAA 6-year medical record retention exception documented.",
        },
    )
    assert dsar_res.status_code == 201
    assert len(api_client.get("/api/v1/dsar").json()) == 1

    # 6. Project + Scan Schedule CRUD
    prj = api_client.post(
        "/api/v1/projects",
        json={
            "name": "Scheduled Portal",
            "target_url": "https://clinic.test",
            "scope": {"authorization_confirmed": True},
        },
    ).json()
    sch = api_client.post(
        "/api/v1/schedules",
        json={
            "projectId": prj["id"],
            "cronExpression": "0 2 * * 1",
            "frameworkMode": "both",
            "authorizationConfirmed": True,
        },
    )
    assert sch.status_code == 201
    assert len(api_client.get("/api/v1/schedules").json()) == 1
    assert api_client.delete(f"/api/v1/schedules/{sch.json()['id']}").status_code == 204
