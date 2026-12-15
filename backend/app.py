"""Flask REST API for the Change Advisory Board & Release Governance System."""

from __future__ import annotations

import os
import sqlite3
from datetime import date, datetime
from typing import Any

import pymysql
from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS

from database import (
    execute_fetchall,
    execute_fetchone,
    execute_write,
    get_db_backend,
    get_db_connection,
)

VALID_ENVIRONMENTS = {"Production", "Staging", "DR", "Development"}
RISK_BASE_SCORES = {"Low": 20, "Medium": 50, "High": 80, "Emergency": 95}
VALID_DECISIONS = {"Approved", "Changes Requested", "Rejected", "Released"}
CR_NOT_FOUND = "Change request {} not found."

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _serialize_row(row: dict[str, Any]) -> dict[str, Any]:
    """Convert date/datetime objects to ISO strings for JSON responses."""
    return {
        key: value.isoformat() if isinstance(value, (date, datetime)) else value
        for key, value in row.items()
    }


def _compute_risk_score(risk_level: str, environment: str) -> int:
    """Compute bounded 0-100 governance risk score from risk level and target environment."""
    base = RISK_BASE_SCORES.get(risk_level, 50)
    env_modifier = 10 if environment == "Production" else 0
    return min(base + env_modifier, 100)


def _validate_change_payload(data: dict[str, Any], partial: bool = False) -> str | None:
    """Validate incoming change request JSON payload; return an error message or None."""
    required = (
        "cr_number",
        "title",
        "service_name",
        "owner",
        "environment",
        "risk_level",
        "release_window",
        "rollback_plan",
    )
    if not partial:
        for field in required:
            if not str(data.get(field, "")).strip():
                return f"Field '{field}' is required."

    for field in required:
        if field in data and data[field] is not None and not str(data[field]).strip():
            return f"Field '{field}' cannot be empty."

    if "environment" in data and data["environment"] is not None:
        if str(data["environment"]).strip() not in VALID_ENVIRONMENTS:
            return "Field 'environment' must be Production, Staging, DR, or Development."

    if "risk_level" in data and data["risk_level"] is not None:
        if str(data["risk_level"]).strip() not in RISK_BASE_SCORES:
            return "Field 'risk_level' must be Low, Medium, High, or Emergency."

    return None


def _enrich_change(row: dict[str, Any]) -> dict[str, Any]:
    """Attach computed risk score and normalized counts to a change request row."""
    item = _serialize_row(row)
    item["review_count"] = int(item.get("review_count") or 0)
    item["approval_count"] = int(item.get("approval_count") or 0)
    item["risk_score"] = _compute_risk_score(item["risk_level"], item["environment"])
    return item


def _fetch_change_with_stats(conn: Any, change_id: int) -> dict[str, Any] | None:
    """Fetch a single change request with review statistics."""
    row = execute_fetchone(
        conn,
        """
        SELECT
            c.id,
            c.cr_number,
            c.title,
            c.service_name,
            c.owner,
            c.environment,
            c.risk_level,
            c.release_window,
            c.rollback_plan,
            c.status,
            c.created_at,
            COUNT(r.id) AS review_count,
            COALESCE(SUM(CASE WHEN r.decision = 'Approved' THEN 1 ELSE 0 END), 0) AS approval_count
        FROM change_requests c
        LEFT JOIN cab_reviews r ON r.change_id = c.id
        WHERE c.id = %s
        GROUP BY
            c.id, c.cr_number, c.title, c.service_name, c.owner,
            c.environment, c.risk_level, c.release_window, c.rollback_plan,
            c.status, c.created_at
        """,
        (change_id,),
    )
    return _enrich_change(row) if row else None


@api_bp.get("/health")
def health_check() -> tuple[Any, int]:
    return (
        jsonify(
            {
                "status": "healthy",
                "service": "cab-governance-api",
                "database": get_db_backend(),
            }
        ),
        200,
    )


@api_bp.get("/changes")
def list_changes() -> tuple[Any, int]:
    status_filter = request.args.get("status")
    risk_filter = request.args.get("risk_level")

    clauses = []
    params: list[Any] = []
    if status_filter:
        clauses.append("c.status = %s")
        params.append(status_filter)
    if risk_filter:
        clauses.append("c.risk_level = %s")
        params.append(risk_filter)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with get_db_connection() as conn:
        rows = execute_fetchall(
            conn,
            f"""
            SELECT
                c.id,
                c.cr_number,
                c.title,
                c.service_name,
                c.owner,
                c.environment,
                c.risk_level,
                c.release_window,
                c.rollback_plan,
                c.status,
                c.created_at,
                COUNT(r.id) AS review_count,
                COALESCE(SUM(CASE WHEN r.decision = 'Approved' THEN 1 ELSE 0 END), 0) AS approval_count
            FROM change_requests c
            LEFT JOIN cab_reviews r ON r.change_id = c.id
            {where_sql}
            GROUP BY
                c.id, c.cr_number, c.title, c.service_name, c.owner,
                c.environment, c.risk_level, c.release_window, c.rollback_plan,
                c.status, c.created_at
            ORDER BY c.id ASC
            """,
            tuple(params),
        )
    changes = [_enrich_change(row) for row in rows]
    return jsonify({"changes": changes, "count": len(changes)}), 200


@api_bp.get("/changes/<int:change_id>")
def get_change(change_id: int) -> tuple[Any, int]:
    with get_db_connection() as conn:
        change = _fetch_change_with_stats(conn, change_id)
        if not change:
            return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404
        reviews = execute_fetchall(
            conn,
            """
            SELECT id, change_id, reviewer, decision, comments, reviewed_at
            FROM cab_reviews
            WHERE change_id = %s
            ORDER BY id DESC
            """,
            (change_id,),
        )
    change["reviews"] = [_serialize_row(r) for r in reviews]
    return jsonify(change), 200


@api_bp.post("/changes")
def create_change() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    error = _validate_change_payload(data, partial=False)
    if error:
        return jsonify({"error": error}), 400

    cr_number = str(data["cr_number"]).strip().upper()
    title = str(data["title"]).strip()
    service_name = str(data["service_name"]).strip()
    owner = str(data["owner"]).strip()
    environment = str(data["environment"]).strip()
    risk_level = str(data["risk_level"]).strip()
    release_window = str(data["release_window"]).strip()
    rollback_plan = str(data["rollback_plan"]).strip()
    status = "Pending CAB"
    explicit_id = data.get("id")

    try:
        with get_db_connection() as conn:
            if explicit_id is not None:
                change_id = int(explicit_id)
                execute_write(
                    conn,
                    """
                    INSERT INTO change_requests
                        (id, cr_number, title, service_name, owner, environment, risk_level, release_window, rollback_plan, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        change_id,
                        cr_number,
                        title,
                        service_name,
                        owner,
                        environment,
                        risk_level,
                        release_window,
                        rollback_plan,
                        status,
                    ),
                )
            else:
                change_id = execute_write(
                    conn,
                    """
                    INSERT INTO change_requests
                        (cr_number, title, service_name, owner, environment, risk_level, release_window, rollback_plan, status)
                    VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """,
                    (
                        cr_number,
                        title,
                        service_name,
                        owner,
                        environment,
                        risk_level,
                        release_window,
                        rollback_plan,
                        status,
                    ),
                )
            created = _fetch_change_with_stats(conn, change_id)
    except (pymysql.IntegrityError, sqlite3.IntegrityError):
        return jsonify({"error": "A change request with that ID or CR number already exists."}), 409

    return jsonify(created), 201


@api_bp.put("/changes/<int:change_id>")
def update_change(change_id: int) -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    error = _validate_change_payload(data, partial=True)
    if error:
        return jsonify({"error": error}), 400

    with get_db_connection() as conn:
        existing = execute_fetchone(
            conn,
            """
            SELECT id, cr_number, title, service_name, owner, environment,
                   risk_level, release_window, rollback_plan, status
            FROM change_requests
            WHERE id = %s
            """,
            (change_id,),
        )
        if not existing:
            return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404

        cr_number = str(data.get("cr_number", existing["cr_number"])).strip().upper()
        title = str(data.get("title", existing["title"])).strip()
        service_name = str(data.get("service_name", existing["service_name"])).strip()
        owner = str(data.get("owner", existing["owner"])).strip()
        environment = str(data.get("environment", existing["environment"])).strip()
        risk_level = str(data.get("risk_level", existing["risk_level"])).strip()
        release_window = str(data.get("release_window", existing["release_window"])).strip()
        rollback_plan = str(data.get("rollback_plan", existing["rollback_plan"])).strip()

        try:
            execute_write(
                conn,
                """
                UPDATE change_requests
                SET cr_number = %s,
                    title = %s,
                    service_name = %s,
                    owner = %s,
                    environment = %s,
                    risk_level = %s,
                    release_window = %s,
                    rollback_plan = %s
                WHERE id = %s
                """,
                (
                    cr_number,
                    title,
                    service_name,
                    owner,
                    environment,
                    risk_level,
                    release_window,
                    rollback_plan,
                    change_id,
                ),
            )
        except (pymysql.IntegrityError, sqlite3.IntegrityError):
            return jsonify({"error": "CR number conflicts with another change request."}), 409

        updated = _fetch_change_with_stats(conn, change_id)

    return jsonify(updated), 200


@api_bp.delete("/changes/<int:change_id>")
def delete_change(change_id: int) -> tuple[Any, int]:
    with get_db_connection() as conn:
        existing = execute_fetchone(
            conn, "SELECT id FROM change_requests WHERE id = %s", (change_id,)
        )
        if not existing:
            return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404
        execute_write(conn, "DELETE FROM change_requests WHERE id = %s", (change_id,))
    return jsonify({"message": f"Change request {change_id} deleted successfully."}), 200


@api_bp.post("/changes/<int:change_id>/review")
def review_change(change_id: int) -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    reviewer = str(data.get("reviewer") or "CAB Reviewer").strip()
    decision = str(data.get("decision", "")).strip()
    comments = str(data.get("comments") or "").strip()

    if decision not in VALID_DECISIONS:
        return (
            jsonify(
                {
                    "error": "Field 'decision' must be Approved, Changes Requested, Rejected, or Released."
                }
            ),
            400,
        )

    with get_db_connection() as conn:
        existing = execute_fetchone(
            conn,
            "SELECT id, status, risk_level FROM change_requests WHERE id = %s",
            (change_id,),
        )
        if not existing:
            return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404

        if (
            decision == "Released"
            and existing["status"] != "Approved"
            and existing["risk_level"] != "Emergency"
        ):
            return (
                jsonify(
                    {
                        "error": "Governance policy blocks release: Change request must be Approved by CAB first (unless Emergency)."
                    }
                ),
                409,
            )

        execute_write(
            conn,
            """
            INSERT INTO cab_reviews (change_id, reviewer, decision, comments)
            VALUES (%s, %s, %s, %s)
            """,
            (change_id, reviewer, decision, comments),
        )
        execute_write(
            conn,
            "UPDATE change_requests SET status = %s WHERE id = %s",
            (decision, change_id),
        )
        updated_change = _fetch_change_with_stats(conn, change_id)

    return (
        jsonify(
            {
                "message": f"Change request marked as {decision}.",
                "change": updated_change,
            }
        ),
        200,
    )


@api_bp.get("/reviews")
def list_reviews() -> tuple[Any, int]:
    filter_change_id = request.args.get("change_id")
    filter_decision = request.args.get("decision")

    clauses = []
    params: list[Any] = []
    if filter_change_id:
        clauses.append("r.change_id = %s")
        params.append(int(filter_change_id))
    if filter_decision:
        clauses.append("r.decision = %s")
        params.append(filter_decision)

    where_sql = f"WHERE {' AND '.join(clauses)}" if clauses else ""

    with get_db_connection() as conn:
        rows = execute_fetchall(
            conn,
            f"""
            SELECT
                r.id,
                r.change_id,
                c.cr_number,
                c.title,
                c.service_name,
                r.reviewer,
                r.decision,
                r.comments,
                r.reviewed_at
            FROM cab_reviews r
            JOIN change_requests c ON c.id = r.change_id
            {where_sql}
            ORDER BY r.id DESC
            """,
            tuple(params),
        )

    return jsonify({"records": [_serialize_row(r) for r in rows]}), 200


@api_bp.get("/dashboard")
def dashboard_summary() -> tuple[Any, int]:
    with get_db_connection() as conn:
        row = execute_fetchone(
            conn,
            """
            SELECT
                COUNT(*) AS total_changes,
                COALESCE(SUM(CASE WHEN status = 'Pending CAB' THEN 1 ELSE 0 END), 0) AS pending_cab,
                COALESCE(SUM(CASE WHEN status IN ('Approved', 'Released') THEN 1 ELSE 0 END), 0) AS approved_changes,
                COALESCE(SUM(CASE WHEN status = 'Released' THEN 1 ELSE 0 END), 0) AS released_changes,
                COALESCE(SUM(CASE WHEN risk_level IN ('High', 'Emergency') THEN 1 ELSE 0 END), 0) AS high_risk_changes
            FROM change_requests
            """,
        )

    total = int(row["total_changes"] or 0) if row else 0
    pending = int(row["pending_cab"] or 0) if row else 0
    approved = int(row["approved_changes"] or 0) if row else 0
    released = int(row["released_changes"] or 0) if row else 0
    high_risk = int(row["high_risk_changes"] or 0) if row else 0
    approval_rate = round((approved / total) * 100.0, 2) if total > 0 else 0.0

    return (
        jsonify(
            {
                "total_changes": total,
                "pending_cab": pending,
                "approved_changes": approved,
                "released_changes": released,
                "high_risk_changes": high_risk,
                "approval_rate": approval_rate,
            }
        ),
        200,
    )


def create_app() -> Flask:
    """Application factory for the CAB & Release Governance API."""
    flask_app = Flask(__name__)
    allowed_origins = [
        origin.strip()
        for origin in os.environ.get(
            "CORS_ORIGINS", "http://localhost:3000,http://127.0.0.1:3000"
        ).split(",")
        if origin.strip()
    ]
    CORS(flask_app, resources={r"/api/*": {"origins": allowed_origins}})
    flask_app.register_blueprint(api_bp)
    return flask_app


app = create_app()

if __name__ == "__main__":
    port = int(os.environ.get("PORT", "5000"))
    app.run(host="0.0.0.0", port=port, debug=False)
