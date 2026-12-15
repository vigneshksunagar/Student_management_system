"""Automated pytest suite for the CAB & Release Governance API with RBAC."""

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


def _auth_header(client, username: str, password: str) -> dict[str, str]:
    res = client.post("/api/auth/login", json={"username": username, "password": password})
    assert res.status_code == 200
    return {"Authorization": f"Bearer {res.get_json()['token']}"}


def test_health_endpoint(client):
    res = client.get("/api/health")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["status"] == "healthy"
    assert payload["service"] == "cab-governance-api"


def test_authentication_and_session(client):
    assert client.get("/api/auth/me").status_code == 401
    assert (
        client.post("/api/auth/login", json={"username": "rahul", "password": "wrong"}).status_code
        == 401
    )
    assert client.post("/api/auth/login", json={"username": ""}).status_code == 400

    emp_headers = _auth_header(client, "rahul", "emp123")
    assert emp_headers["Authorization"].split(" ")[1].count(".") == 2
    me_res = client.get("/api/auth/me", headers=emp_headers)
    assert me_res.status_code == 200
    assert me_res.get_json()["user"]["role"] == "employee"


def test_user_registration_and_validation(client):
    assert (
        client.post(
            "/api/auth/register",
            json={"username": "", "name": "Ajay", "role": "employee", "password": "pass"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/auth/register",
            json={"username": "ajay", "name": "Ajay", "role": "employee", "password": "12"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/auth/register",
            json={"username": "ajay", "name": "Ajay", "role": "admin", "password": "pass123"},
        ).status_code
        == 400
    )

    reg_res = client.post(
        "/api/auth/register",
        json={"username": "ajay", "name": "Ajay", "role": "employee", "password": "pass123"},
    )
    assert reg_res.status_code == 201
    assert reg_res.get_json()["user"]["username"] == "ajay"
    assert reg_res.get_json()["token"].count(".") == 2

    # Duplicate username rejected with 409
    assert (
        client.post(
            "/api/auth/register",
            json={"username": "ajay", "name": "Ajay 2", "role": "employee", "password": "pass123"},
        ).status_code
        == 409
    )


def test_list_seeded_changes_and_filters(client):
    res = client.get("/api/changes")
    assert res.status_code == 200
    payload = res.get_json()
    assert payload["count"] == 3
    cr_numbers = [c["cr_number"] for c in payload["changes"]]
    assert cr_numbers == ["CR-2026-101", "CR-2026-102", "CR-2026-103"]
    assert payload["changes"][0]["risk_score"] == 90

    pending_res = client.get("/api/changes?status=Pending+CAB&risk_level=Medium")
    assert pending_res.status_code == 200
    assert pending_res.get_json()["count"] == 1


def test_employee_cr_lifecycle_and_ownership_rbac(client):
    # Unauthenticated mutation rejected
    assert client.post("/api/changes", json={"cr_number": "CR-1"}).status_code == 401

    rahul_headers = _auth_header(client, "rahul", "emp123")
    priya_headers = _auth_header(client, "priya", "emp123")

    create_res = client.post(
        "/api/changes",
        headers=rahul_headers,
        json={
            "cr_number": "CR-2026-104",
            "title": "Blue-Green Billing Deployment",
            "service_name": "Billing Service",
            "owner": "Rahul",
            "environment": "Production",
            "risk_level": "Medium",
            "release_window": "2026-12-22 02:00 UTC",
            "rollback_plan": "Switch ALB target group back to blue fleet.",
        },
    )
    assert create_res.status_code == 201
    created = create_res.get_json()
    change_id = created["id"]
    assert created["submitted_by"] == "rahul"
    assert created["risk_score"] == 60

    # Priya cannot edit or delete Rahul's CR (403)
    assert (
        client.put(
            f"/api/changes/{change_id}",
            headers=priya_headers,
            json={"risk_level": "Low"},
        ).status_code
        == 403
    )
    assert client.delete(f"/api/changes/{change_id}", headers=priya_headers).status_code == 403

    # Duplicate CR number returns 409
    assert (
        client.post(
            "/api/changes",
            headers=rahul_headers,
            json={
                "cr_number": "CR-2026-104",
                "title": "Duplicate",
                "service_name": "Billing Service",
                "owner": "Rahul",
                "environment": "Staging",
                "risk_level": "Low",
                "release_window": "2026-12-22 03:00 UTC",
                "rollback_plan": "Revert.",
            },
        ).status_code
        == 409
    )

    # Rahul updates and deletes his own CR
    update_res = client.put(
        f"/api/changes/{change_id}",
        headers=rahul_headers,
        json={"risk_level": "High", "release_window": "2026-12-23 01:00 UTC"},
    )
    assert update_res.status_code == 200
    assert update_res.get_json()["risk_score"] == 90

    detail_res = client.get(f"/api/changes/{change_id}")
    assert detail_res.status_code == 200
    assert detail_res.get_json()["reviews"] == []

    assert client.delete(f"/api/changes/{change_id}", headers=rahul_headers).status_code == 200
    assert client.get(f"/api/changes/{change_id}").status_code == 404


def test_cab_governance_rbac_and_release_policy(client):
    emp_headers = _auth_header(client, "rahul", "emp123")
    cab_headers = _auth_header(client, "cabchair", "cab123")

    # Employee cannot approve or release CRs (403 Forbidden)
    forbidden_res = client.post(
        "/api/changes/102/review",
        headers=emp_headers,
        json={"decision": "Approved", "comments": "Self-approval attempt"},
    )
    assert forbidden_res.status_code == 403

    # CAB member cannot release before Approval (409 Conflict)
    blocked_res = client.post(
        "/api/changes/102/review",
        headers=cab_headers,
        json={"decision": "Released", "comments": "Skip approval"},
    )
    assert blocked_res.status_code == 409

    # CAB member approves CR 102
    approve_res = client.post(
        "/api/changes/102/review",
        headers=cab_headers,
        json={"decision": "Approved", "comments": "TLS ciphers verified."},
    )
    assert approve_res.status_code == 200
    assert approve_res.get_json()["change"]["status"] == "Approved"

    # Now Released succeeds
    release_res = client.post(
        "/api/changes/102/review",
        headers=cab_headers,
        json={"decision": "Released", "comments": "Deployed cleanly."},
    )
    assert release_res.status_code == 200
    assert release_res.get_json()["change"]["status"] == "Released"

    reviews_res = client.get("/api/reviews?change_id=102")
    assert reviews_res.status_code == 200
    assert len(reviews_res.get_json()["records"]) == 2


def test_validation_and_not_found_errors(client):
    cab_headers = _auth_header(client, "cabchair", "cab123")

    assert client.post("/api/changes", headers=cab_headers, json={"cr_number": "CR-1"}).status_code == 400
    assert (
        client.post(
            "/api/changes",
            headers=cab_headers,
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
    assert client.put("/api/changes/9999", headers=cab_headers, json={"owner": "Nobody"}).status_code == 404
    assert client.delete("/api/changes/9999", headers=cab_headers).status_code == 404
    assert (
        client.post(
            "/api/changes/101/review",
            headers=cab_headers,
            json={"decision": "InvalidDecision"},
        ).status_code
        == 400
    )
    assert (
        client.post(
            "/api/changes/9999/review",
            headers=cab_headers,
            json={"decision": "Approved"},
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
