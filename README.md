# Change Advisory Board & Release Governance System — Automated CI/CD Pipeline

**Title:** Design and Implementation of an Automated CI/CD Pipeline for a Change Advisory Board & Release Governance System Using Jenkins, MongoDB, and Docker.

## Architecture Overview

### Application Stack
- **Frontend:** React + Tailwind CSS (served via Nginx in Docker, proxies `/api` to backend)
- **Backend:** Python Flask REST API (Change Request CRUD, Risk Scoring, CAB Approval & Release Policy Gate, Audit Log, Governance Dashboard)
- **Database:** MongoDB 7 (`cab_governance_db`) with persistent Docker volume (`mongo_data`), seed Change Requests (`database/init-mongo.js`), and **Mongo Express** Web UI (`http://localhost:8081`)

### DevOps Stack (5-Stage CI/CD Pipeline)
- **Continuous Integration (CI):**
  1. **`CI: Checkout, Test & Build`** — GitHub checkout, Python `pytest` (`mongomock`) + coverage XML, React Vite build
  2. **`CI: Code Quality (SonarQube)`** — Static code analysis & Quality Gate (`cab-governance-system`)
  3. **`CI: API Testing (Newman)`** — Automated Postman/Newman REST API tests (`postman/cab-api-tests.json`)
- **Continuous Deployment (CD):**
  4. **`CD: Docker Build & Push`** — Builds & pushes `vksss/cab-governance-backend` and `vksss/cab-governance-frontend` to Docker Hub
  5. **`CD: Deploy & Verify`** — Deploys `mongodb`, `mongo-express`, `backend`, and `frontend` via Docker Compose and verifies live health checks

---

## Live URLs & Database Access
- **Frontend UI:** `http://localhost:3000`
- **Backend REST API:** `http://localhost:5000/api/changes`
- **MongoDB Web UI (Mongo Express):** `http://localhost:8081` (`cab_governance_db` → `change_requests`, `cab_reviews`)
- **MongoDB Compass / URI:** `mongodb://localhost:27017/cab_governance_db`
- **Jenkins:** `http://localhost:8010`
- **SonarQube:** `http://localhost:9000/dashboard?id=cab-governance-system`

---

## Quick Start

### 1. Run Full Application with Docker Compose
```powershell
docker compose up -d --build
```

### 2. Run Backend Tests Locally (Pytest)
```powershell
$env:DB_BACKEND='mongomock'
backend\.venv\Scripts\python.exe -m pytest backend\tests -p no:cacheprovider -v --cov=backend
```

### 3. Run Postman / Newman API Tests Locally
```powershell
npx newman run postman/cab-api-tests.json --env-var baseUrl=http://localhost:3000
```
