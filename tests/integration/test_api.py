"""M4 API contract and reviewer journey tests."""

from fastapi.testclient import TestClient

from apps.api.main import create_app


def test_investigation_to_human_review_journey() -> None:
    client = TestClient(create_app())
    history = client.get("/v1/companies/BRW-0001/history")
    assert history.status_code == 200
    period = history.json()[-1]["period"]

    created = client.post(
        "/v1/investigations",
        headers={"X-Role": "analyst", "X-Request-ID": "req-test-001"},
        json={
            "borrower_id": "BRW-0001",
            "period": period,
            "trigger": "manual_test",
            "idempotency_key": "investigation-test-001",
        },
    )
    assert created.status_code == 202
    assert created.headers["X-Request-ID"] == "req-test-001"
    run_id = created.json()["run_id"]

    status = client.get(f"/v1/investigations/{run_id}")
    assert status.status_code == 200
    assert status.json()["status"] == "COMPLETED"
    report_id = status.json()["report_id"]

    report = client.get(f"/v1/reports/{report_id}")
    assert report.status_code == 200
    assert report.json()["review_status"] == "WAITING_REVIEW"
    version = report.json()["version"]

    review = client.post(
        f"/v1/reports/{report_id}/reviews",
        headers={"X-Role": "reviewer"},
        json={
            "action": "approved",
            "reason": "Evidence reviewed for the synthetic case.",
            "expected_version": version,
            "idempotency_key": "review-test-001",
        },
    )
    assert review.status_code == 200
    assert review.json()["review_status"] == "APPROVED"

    duplicate = client.post(
        f"/v1/reports/{report_id}/reviews",
        headers={"X-Role": "reviewer"},
        json={
            "action": "approved",
            "reason": "Duplicate submission.",
            "expected_version": version,
            "idempotency_key": "review-test-001",
        },
    )
    assert duplicate.status_code == 200
    assert duplicate.json()["version"] == review.json()["version"]


def test_review_requires_reviewer_role_and_report_existence() -> None:
    client = TestClient(create_app())
    response = client.post(
        "/v1/reports/missing/reviews",
        headers={"X-Role": "analyst"},
        json={
            "action": "approved",
            "reason": "not authorized",
            "expected_version": 1,
            "idempotency_key": "review-test-002",
        },
    )
    assert response.status_code == 403
    assert response.json()["code"] == "HTTP_403"
