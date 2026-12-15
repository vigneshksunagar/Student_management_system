# Change Advisory Board & Release Governance System — Automated CI/CD Pipeline

**Title:** Design and Implementation of an Automated CI/CD Pipeline for a Change Advisory Board & Release Governance System Using Jenkins, MongoDB, and Docker.

## Two-Page Role-Based Architecture

1. **Login & Registration (`/login`):** Role-based JWT (`PyJWT`, `HS256`) sign-in and account registration (`POST /api/auth/register`).
   - **Employee Demo Accounts:** `rahul` / `emp123`, `priya` / `emp123` (or register any new Employee via **Create Account**)
   - **CAB Board Demo Accounts:** `cabchair` / `cab123`, `secops` / `cab123` (or register any new CAB Member via **Create Account**)
2. **Page 1 — Employee Request Portal (`/employee`):**
   - Submit new Change Requests (`CR-2026-XXX`, service, release window picker, risk level, rollback plan).
   - Edit or withdraw Change Requests submitted by the signed-in employee.
   - No approval or release permissions (`POST /api/changes/<id>/review` returns `403 Forbidden` for employees).
3. **Page 2 — CAB & Release Governance Board (`/cab`, restricted to `cab` role):**
   - Full Governance KPIs, CAB Queue with Risk Scores, **Approve / Reject / Release** release gate, and immutable MongoDB Audit Log.

## Live URLs
- **Frontend Portals:** `http://localhost:3000` (`/login`, `/employee`, `/cab`)
- **Backend REST API:** `http://localhost:5000/api/changes`
- **MongoDB Web UI (Mongo Express):** `http://localhost:8081` (`cab_governance_db`)
- **Jenkins:** `http://localhost:8010`
- **SonarQube:** `http://localhost:9000/dashboard?id=cab-governance-system`

## Quick Verification
```powershell
# Backend tests (mongomock)
$env:DB_BACKEND='mongomock'
backend\.venv\Scripts\python.exe -m pytest backend\tests -p no:cacheprovider -v --cov=backend

# Postman/Newman end-to-end RBAC API suite
npx newman run postman/cab-api-tests.json --env-var baseUrl=http://localhost:3000
```
