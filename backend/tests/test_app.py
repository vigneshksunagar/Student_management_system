"""Automated pytest suite for the CAB & Release Governance API."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import create_app
from database import reset_mock_db


@pytest.fixture()
def client():
    """Create a Flask test client backed by an isolated in-memory mongomock DB."""
    os.environ["DB_BACKEND"] = "mongomock"
    os.environ["MONGO_DB"] = "cab_governance_test"
    reset_mock_db()
    app = create_app()
    app.config["TESTING"] = True
    with app.test_client() as test_client:
        yield test_client


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "cab-governance-api"


def test_list_seeded_changes_and_filters(client):
    res = client.get("/api/changes")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["count"] == 3
    cr_numbers = [c["cr_number"] for c in payload["changes"]]
    assert cr_numbers == ["CR-2026-101", "CR-2026-102", "CR-2026-103"]
    # High + Production => risk_score 90
    assert payload["changes"][0]["risk_score"] == 90

    pending_res = client.get("/api/changes?status=Pending+CAB&risk_level=Medium")
    assert pending_res.status_code == 200
    assert pending_res.get_json()["count"] == 1


def test_change_request_crud_lifecycle(client):
    create_res = client.post(
        "/api/changes",
        json={
            "cr_number": "CR-2026-104",
            "title": "Blue-Green Billing Deployment",
            "service_name": "Billing Service",
            "owner": "Ajay",
            "environment": "Production",
            "risk_level": "Medium",
            "release_window": "2026-12-22 02:00 UTC",
            "rollback_plan": "Switch ALB target group back to blue fleet.",
        },
    )
    assert create_res.status_code == 201
    created = create_res.get_json()
    change_id = created["id"]
    assert created["status"] == "Pending CAB"
    assert created["risk_score"] == 60

    # Duplicate CR number returns 409
    dup_res = client.post(
        "/api/changes",
        json={
            "cr_number": "CR-2026-104",
            "title": "Duplicate",
            "service_name": "Billing Service",
            "owner": "Ajay",
            "environment": "Staging",
            "risk_level": "Low",
            "release_window": "2026-12-22 03:00 UTC",
            "rollback_plan": "Revert.",
        },
    )
    assert dup_res.status_code == 409

    # Update risk level and release window
    update_res = client.put(
        f"/api/changes/{change_id}",
        json={"risk_level": "High", "release_window": "2026-12-23 01:00 UTC"},
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["risk_score"] == 90

    # Fetch detail with reviews
    detail_res = client.get(f"/api/changes/{change_id}")
    assert detail_res.status_code == 200
    assert detail_res.get_json()["reviews"] == []

    # Delete CR
    del_res = client.delete(f"/api/changes/{change_id}")
    assert del_res.status_code == 200
    assert client.get(f"/api/changes/{change_id}").status_code == 404


def test_cab_governance_approval_and_release_policy(client):
    # CR 102 is Pending CAB (Medium) -> cannot be Released without CAB approval
    blocked_res = client.post(
        "/api/changes/102/review",
        json={"reviewer": "Release Lead", "decision": "Released", "comments": "Skip CAB"},
    )
    assert blocked_res.status_code == 409

    # Approve CR 102
    approve_res = client.post(
        "/api/changes/102/review",
        json={"reviewer": "SecOps Lead", "decision": "Approved", "comments": "TLS ciphers verified."},
    )
    assert approve_res.status_code == 200
    assert approve_res.get_json()["change"]["status"] == "Approved"

    # Now Released succeeds
    release_res = client.post(
        "/api/changes/102/review",
        json={"reviewer": "Release Manager", "decision": "Released", "comments": "Deployed cleanly."},
    )
    assert release_res.status_code == 200
    assert release_res.get_json()["change"]["status"] == "Released"

    # Check audit log
    reviews_res = client.get("/api/reviews?change_id=102")
    assert reviews_res.status_code == 200
    assert len(reviews_res.get_json()["records"]) == 2


def test_validation_and_not_found_errors(client):
    assert client.post("/api/changes", json={"cr_number": "CR-1"}).status_code == 400
    assert (
        client.post(
            "/api/changes",
            json={
                "cr_number": "CR-2026-999",
                "title": "Bad Env",
                "service_name": "Core",
                "owner": "Alex",
                "environment": "InvalidEnv",
                "risk_level": "Low",
                "release_window": "2026-12-25 00:00 UTC",
                "rollback_plan": "Undo",
            },
        ).status_code
        == 400
    )
    assert client.put("/api/changes/9999", json={"owner": "Nobody"}).status_code == 404
    assert client.delete("/api/changes/9999").status_code == 404
    assert (
        client.post(
            "/api/changes/101/review",
            json={"reviewer": "Chair", "decision": "InvalidDecision"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/changes/9999/review",
            json={"reviewer": "Chair", "decision": "Approved"},
        ).status_code
        == 404
    )


def test_dashboard_summary(client):
    dash_res = client.get("/api/dashboard")
    assert dash_res.status_code == 200
    dash = dash_res.get_json()
    assert dash["total_changes"] == 3
    assert dash["pending_cab"] == 2
    assert dash["approved_changes"] == 1
    assert dash["high_risk_changes"] == 1
    assert dash["approval_rate"] == 33.33
