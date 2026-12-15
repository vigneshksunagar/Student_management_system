# Change Advisory Board & Release Governance System — Automated CI/CD Pipeline

**Title:** Design and Implementation of an Automated CI/CD Pipeline for a Change Advisory Board & Release Governance System Using Jenkins and Docker.

## Architecture Overview

### Application Stack
- **Frontend:** React + Tailwind CSS (served via Nginx in Docker, proxies `/api` to backend)
- **Backend:** Python Flask REST API (Change Request CRUD, Risk Scoring, CAB Approval & Release Policy Gate, Audit Log, Governance Dashboard)
- **Database:** MySQL 8.0 (`cab_governance_db`) with persistent Docker volume (`mysql_data`) and seed Change Requests (`database/init.sql`)

### DevOps Stack (5-Stage CI/CD Pipeline)
- **Continuous Integration (CI):**
  1. **`CI: Checkout, Test & Build`** — GitHub checkout, Python `pytest` + coverage XML, React Vite build
  2. **`CI: Code Quality (SonarQube)`** — Static code analysis & Quality Gate (`cab-governance-system`)
  3. **`CI: API Testing (Newman)`** — Automated Postman/Newman REST API tests (`postman/cab-api-tests.json`)
- **Continuous Deployment (CD):**
  4. **`CD: Docker Build & Push`** — Builds & pushes `vksss/cab-governance-backend` and `vksss/cab-governance-frontend` to Docker Hub
  5. **`CD: Deploy & Verify`** — Deploys `mysql`, `backend`, and `frontend` via Docker Compose and verifies live health checks

---

## Project Structure

```text
stu_mgt_devop/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AuditLog.jsx
│   │   │   ├── ChangeRequestForm.jsx
│   │   │   ├── ChangeRequestTable.jsx
│   │   │   └── DashboardStats.jsx
│   │   ├── api.js
│   │   ├── App.jsx
│   │   └── index.css
│   ├── nginx.conf
│   ├── package.json
│   └── Dockerfile
├── backend/
│   ├── tests/
│   │   └── test_app.py
│   ├── app.py
│   ├── database.py
│   ├── requirements.txt
│   └── Dockerfile
├── database/
│   └── init.sql
├── postman/
│   └── cab-api-tests.json
├── docker-compose.yml
├── docker-compose.devops.yml
├── Jenkinsfile
├── sonar-project.properties
└── README.md
```

---

## Quick Start

### 1. Run Full Application with Docker Compose
```powershell
docker compose up -d --build
```
- **Frontend UI:** `http://localhost:3000`
- **Backend API:** `http://localhost:5000/api/health`
- **MySQL:** `localhost:3307` (`cab_governance_db`)

### 2. Run Backend Tests Locally (Pytest)
```powershell
$env:DB_BACKEND='sqlite'
backend\.venv\Scripts\python.exe -m pytest backend\tests -p no:cacheprovider -v --cov=backend
```

### 3. Run Postman / Newman API Tests Locally
```powershell
npx newman run postman/cab-api-tests.json --env-var baseUrl=http://localhost:3000
```

### 4. SonarQube & Jenkins
- **SonarQube:** `docker compose -f docker-compose.devops.yml up -d sonarqube` → `http://localhost:9000`
- **Jenkins:** `http://localhost:8010` (uses `sonarqube-token` and `dockerhub-credentials`)

---

## Live Demonstration Flow
1. **Working App (`http://localhost:3000`):** Submit a new Change Request (`CR-2026-104`), observe computed risk score, test the CAB gate (Approve/Reject/Release), and view the MySQL Audit Log.
2. **GitHub:** Show `frontend/`, `backend/`, `database/init.sql`, `postman/cab-api-tests.json`, `docker-compose.yml`, and `Jenkinsfile`.
3. **Code Change & Auto-Trigger:** Update the heading in `frontend/src/App.jsx` to `Change Advisory Board & Release Governance System - Version 2`, push to `main`, and watch Jenkins execute all 5 CI/CD stages.
4. **SonarQube (`http://localhost:9000`):** Show 0 bugs, 0 vulnerabilities, 0 code smells, coverage, and Quality Gate `OK`.
5. **Postman / Newman:** Demonstrate `/api/changes`, `/api/changes/<id>/review`, `/api/dashboard`, and Newman report in Jenkins.
6. **Docker & Docker Hub:** Show `cab-frontend`, `cab-backend`, `cab-mysql` running (`docker ps`) and pushed images on Docker Hub (`vksss/cab-governance-backend`, `vksss/cab-governance-frontend`).
7. **Final Verification:** Refresh `http://localhost:3000` to show Version 2 live.
