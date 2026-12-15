"""Flask REST API for the Change Advisory Board & Release Governance System (MongoDB + RBAC)."""

from __future__ import annotations

import os
from datetime import date, datetime, timedelta, timezone
from typing import Any

import jwt
from flask import Blueprint, Flask, jsonify, request
from flask_cors import CORS
from pymongo.errors import DuplicateKeyError
from werkzeug.security import check_password_hash, generate_password_hash

from database import get_db, get_db_backend, get_next_sequence

VALID_ENVIRONMENTS = {"Production", "Staging", "DR", "Development"}
RISK_BASE_SCORES = {"Low": 20, "Medium": 50, "High": 80, "Emergency": 95}
VALID_DECISIONS = {"Approved", "Changes Requested", "Rejected", "Released"}
VALID_ROLES = {"employee", "cab"}
CR_NOT_FOUND = "Change request {} not found."
JWT_ALGORITHM = "HS256"
TOKEN_TTL_HOURS = 24

api_bp = Blueprint("api", __name__, url_prefix="/api")


def _jwt_secret() -> str:
    return os.environ.get("JWT_SECRET_KEY", "cab-governance-dev-jwt-secret")


def _issue_token(user: dict[str, Any]) -> str:
    now = datetime.now(timezone.utc)
    payload = {
        "sub": user["username"],
        "username": user["username"],
        "name": user["name"],
        "role": user["role"],
        "iat": now,
        "exp": now + timedelta(hours=TOKEN_TTL_HOURS),
    }
    return jwt.encode(payload, _jwt_secret(), algorithm=JWT_ALGORITHM)


def _current_user() -> dict[str, Any] | None:
    """Extract and validate JWT Bearer token from Authorization header."""
    header = request.headers.get("Authorization", "")
    if not header.startswith("Bearer "):
        return None
    token = header.split(" ", 1)[1].strip()
    if not token:
        return None
    try:
        return jwt.decode(token, _jwt_secret(), algorithms=[JWT_ALGORITHM])
    except jwt.PyJWTError:
        return None


def _require_auth(required_role: str | None = None) -> tuple[dict[str, Any] | None, tuple[Any, int] | None]:
    """Enforce authentication and optional role requirement."""
    user = _current_user()
    if not user:
        return None, (jsonify({"error": "Authentication required. Please sign in."}), 401)
    if required_role and user.get("role") != required_role:
        return None, (
            jsonify({"error": f"Forbidden: '{required_role}' role is required for this action."}),
            403,
        )
    return user, None


def _serialize_doc(doc: dict[str, Any]) -> dict[str, Any]:
    """Strip internal MongoDB _id and convert date/datetime objects to ISO strings."""
    result: dict[str, Any] = {}
    for key, value in doc.items():
        if key in {"_id", "password_hash"}:
            continue
        result[key] = value.isoformat() if isinstance(value, (date, datetime)) else value
    return result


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


def _enrich_change(db: Any, doc: dict[str, Any]) -> dict[str, Any]:
    """Attach review statistics and computed risk score to a change request document."""
    item = _serialize_doc(doc)
    change_id = item["id"]
    item["review_count"] = db.cab_reviews.count_documents({"change_id": change_id})
    item["approval_count"] = db.cab_reviews.count_documents(
        {"change_id": change_id, "decision": "Approved"}
    )
    item["risk_score"] = _compute_risk_score(item["risk_level"], item["environment"])
    return item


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


@api_bp.post("/auth/login")
def login() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    password = str(data.get("password", ""))
    if not username or not password:
        return jsonify({"error": "Username and password are required."}), 400

    db = get_db()
    user = db.users.find_one({"username": username})
    if not user or not check_password_hash(user["password_hash"], password):
        return jsonify({"error": "Invalid username or password."}), 401

    token = _issue_token(user)
    return (
        jsonify(
            {
                "token": token,
                "user": {
                    "username": user["username"],
                    "name": user["name"],
                    "role": user["role"],
                },
            }
        ),
        200,
    )


@api_bp.post("/auth/register")
def register() -> tuple[Any, int]:
    data = request.get_json(silent=True) or {}
    username = str(data.get("username", "")).strip().lower()
    name = str(data.get("name", "")).strip()
    role = str(data.get("role", "employee")).strip().lower()
    password = str(data.get("password", ""))

    if not username or not name or not password:
        return jsonify({"error": "Username, full name, and password are required."}), 400
    if len(password) < 4:
        return jsonify({"error": "Password must be at least 4 characters."}), 400
    if role not in VALID_ROLES:
        return jsonify({"error": "Role must be 'employee' or 'cab'."}), 400

    db = get_db()
    user_doc = {
        "username": username,
        "name": name,
        "role": role,
        "password_hash": generate_password_hash(password),
    }
    try:
        db.users.insert_one(user_doc)
    except DuplicateKeyError:
        return jsonify({"error": f"Username '{username}' is already taken."}), 409

    token = _issue_token(user_doc)
    return (
        jsonify(
            {
                "token": token,
                "user": {
                    "username": username,
                    "name": name,
                    "role": role,
                },
            }
        ),
        201,
    )


@api_bp.get("/auth/me")
def current_session() -> tuple[Any, int]:
    user, err = _require_auth()
    if err:
        return err
    return jsonify({"user": user}), 200


@api_bp.get("/changes")
def list_changes() -> tuple[Any, int]:
    query: dict[str, Any] = {}
    status_filter = request.args.get("status")
    risk_filter = request.args.get("risk_level")
    submitted_by = request.args.get("submitted_by")
    if status_filter:
        query["status"] = status_filter
    if risk_filter:
        query["risk_level"] = risk_filter
    if submitted_by:
        query["submitted_by"] = submitted_by

    db = get_db()
    docs = list(db.change_requests.find(query).sort("id", 1))
    changes = [_enrich_change(db, doc) for doc in docs]
    return jsonify({"changes": changes, "count": len(changes)}), 200


@api_bp.get("/changes/<int:change_id>")
def get_change(change_id: int) -> tuple[Any, int]:
    db = get_db()
    doc = db.change_requests.find_one({"id": change_id})
    if not doc:
        return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404

    change = _enrich_change(db, doc)
    reviews = list(db.cab_reviews.find({"change_id": change_id}).sort("id", -1))
    change["reviews"] = [_serialize_doc(r) for r in reviews]
    return jsonify(change), 200


@api_bp.post("/changes")
def create_change() -> tuple[Any, int]:
    user, err = _require_auth()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    error = _validate_change_payload(data, partial=False)
    if error:
        return jsonify({"error": error}), 400

    db = get_db()
    explicit_id = data.get("id")
    change_id = int(explicit_id) if explicit_id is not None else get_next_sequence(db, "change_requests", 104)

    doc = {
        "id": change_id,
        "cr_number": str(data["cr_number"]).strip().upper(),
        "title": str(data["title"]).strip(),
        "service_name": str(data["service_name"]).strip(),
        "owner": str(data["owner"]).strip(),
        "submitted_by": user["username"],
        "environment": str(data["environment"]).strip(),
        "risk_level": str(data["risk_level"]).strip(),
        "release_window": str(data["release_window"]).strip(),
        "rollback_plan": str(data["rollback_plan"]).strip(),
        "status": "Pending CAB",
        "created_at": datetime.now(timezone.utc),
    }

    try:
        db.change_requests.insert_one(doc)
    except DuplicateKeyError:
        return jsonify({"error": "A change request with that ID or CR number already exists."}), 409

    return jsonify(_enrich_change(db, doc)), 201


@api_bp.put("/changes/<int:change_id>")
def update_change(change_id: int) -> tuple[Any, int]:
    user, err = _require_auth()
    if err:
        return err

    data = request.get_json(silent=True) or {}
    if not data:
        return jsonify({"error": "Request body is required."}), 400

    error = _validate_change_payload(data, partial=True)
    if error:
        return jsonify({"error": error}), 400

    db = get_db()
    existing = db.change_requests.find_one({"id": change_id})
    if not existing:
        return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404

    if user["role"] != "cab" and existing.get("submitted_by") != user["username"]:
        return jsonify({"error": "Forbidden: Employees can only edit their own change requests."}), 403

    updates = {
        "cr_number": str(data.get("cr_number", existing["cr_number"])).strip().upper(),
        "title": str(data.get("title", existing["title"])).strip(),
        "service_name": str(data.get("service_name", existing["service_name"])).strip(),
        "owner": str(data.get("owner", existing["owner"])).strip(),
        "environment": str(data.get("environment", existing["environment"])).strip(),
        "risk_level": str(data.get("risk_level", existing["risk_level"])).strip(),
        "release_window": str(data.get("release_window", existing["release_window"])).strip(),
        "rollback_plan": str(data.get("rollback_plan", existing["rollback_plan"])).strip(),
    }

    try:
        db.change_requests.update_one({"id": change_id}, {"$set": updates})
    except DuplicateKeyError:
        return jsonify({"error": "CR number conflicts with another change request."}), 409

    updated = db.change_requests.find_one({"id": change_id})
    return jsonify(_enrich_change(db, updated)), 200


@api_bp.delete("/changes/<int:change_id>")
def delete_change(change_id: int) -> tuple[Any, int]:
    user, err = _require_auth()
    if err:
        return err

    db = get_db()
    existing = db.change_requests.find_one({"id": change_id})
    if not existing:
        return jsonify({"error": CR_NOT_FOUND.format(change_id)}), 404

    if user["role"] != "cab" and existing.get("submitted_by") != user["username"]:
        return jsonify({"error": "Forbidden: Employees can only delete their own change requests."}), 403

    db.change_requests.delete_one({"id": change_id})
    db.cab_reviews.delete_many({"change_id": change_id})
    return jsonify({"message": f"Change request {change_id} deleted successfully."}), 200


@api_bp.post("/changes/<int:change_id>/review")
def review_change(change_id: int) -> tuple[Any, int]:
    user, err = _require_auth(required_role="cab")
    if err:
        return err

    data = request.get_json(silent=True) or {}
    reviewer = user["name"]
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

    db = get_db()
    existing = db.change_requests.find_one({"id": change_id})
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

    review_doc = {
        "id": get_next_sequence(db, "cab_reviews", 2),
        "change_id": change_id,
        "reviewer": reviewer,
        "decision": decision,
        "comments": comments,
        "reviewed_at": datetime.now(timezone.utc),
    }
    db.cab_reviews.insert_one(review_doc)
    db.change_requests.update_one({"id": change_id}, {"$set": {"status": decision}})

    updated = db.change_requests.find_one({"id": change_id})
    return (
        jsonify(
            {
                "message": f"Change request marked as {decision}.",
                "change": _enrich_change(db, updated),
            }
        ),
        200,
    )


@api_bp.get("/reviews")
def list_reviews() -> tuple[Any, int]:
    query: dict[str, Any] = {}
    filter_change_id = request.args.get("change_id")
    filter_decision = request.args.get("decision")
    if filter_change_id:
        query["change_id"] = int(filter_change_id)
    if filter_decision:
        query["decision"] = filter_decision

    db = get_db()
    review_docs = list(db.cab_reviews.find(query).sort("id", -1))
    changes_by_id = {
        c["id"]: c for c in db.change_requests.find({}, {"id": 1, "cr_number": 1, "title": 1, "service_name": 1})
    }

    records = []
    for doc in review_docs:
        item = _serialize_doc(doc)
        cr = changes_by_id.get(item["change_id"], {})
        item["cr_number"] = cr.get("cr_number", "")
        item["title"] = cr.get("title", "")
        item["service_name"] = cr.get("service_name", "")
        records.append(item)

    return jsonify({"records": records}), 200


@api_bp.get("/dashboard")
def dashboard_summary() -> tuple[Any, int]:
    db = get_db()
    docs = list(db.change_requests.find({}, {"status": 1, "risk_level": 1}))

    total = len(docs)
    pending = sum(1 for d in docs if d.get("status") == "Pending CAB")
    approved = sum(1 for d in docs if d.get("status") in {"Approved", "Released"})
    released = sum(1 for d in docs if d.get("status") == "Released")
    high_risk = sum(1 for d in docs if d.get("risk_level") in {"High", "Emergency"})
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
