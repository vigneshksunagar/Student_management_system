# Student & Attendance Management System — Two-Stage CI/CD DevOps Pipeline

**Title:** Design and Implementation of an Automated Two-Stage CI/CD Pipeline for a Student and Attendance Management System Using Jenkins and Docker.

## Architecture Overview

### Application Stack
- **Frontend:** React + Tailwind CSS (served via Nginx in Docker, proxies `/api` to backend)
- **Backend:** Python Flask REST API (Student CRUD, Daily Attendance Marking, Attendance Percentage Calculation, Dashboard Summary)
- **Database:** MySQL 8.0 with persistent Docker volume (`mysql_data`) and initial seed records (`database/init.sql`)

### DevOps Stack (Two-Stage Pipeline)
- **Stage 1 — Continuous Integration (CI):**
  1. **GitHub:** Source control & webhook/polling trigger
  2. **Jenkins:** Automated pipeline orchestration
  3. **Python / Pytest:** Backend unit/API tests + XML coverage report
  4. **Vite / React Build:** Frontend production bundle verification
  5. **SonarQube:** Static code analysis & Quality Gate enforcement
  6. **Postman / Newman:** Automated REST API integration tests
- **Stage 2 — Continuous Deployment (CD):**
  1. **Docker:** Multi-container image builds (`backend`, `frontend`)
  2. **Docker Hub:** Versioned image registry push
  3. **Docker Compose:** Orchestrated deployment (`mysql`, `backend`, `frontend`)
  4. **Health Verification:** Live endpoint checks on `:5000/api/health` and `:3000`

---

## Project Structure

```text
stu_mgt_devop/
├── frontend/
│   ├── src/
│   │   ├── components/
│   │   │   ├── AttendanceHistory.jsx
│   │   │   ├── DashboardStats.jsx
│   │   │   ├── StudentForm.jsx
│   │   │   └── StudentTable.jsx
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
│   └── student-api-tests.json
├── docker-compose.yml
├── docker-compose.devops.yml
├── Jenkinsfile
├── sonar-project.properties
└── README.md
```

---

## Quick Start

### 1. Run Full Application with Docker Compose
```bash
docker compose up -d --build
```
- **Frontend UI:** http://localhost:3000
- **Backend API:** http://localhost:5000/api/health
- **MySQL:** `localhost:3306` (`student_db`)

### 2. Run Backend Tests Locally (Pytest)
```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate  |  Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
set DB_BACKEND=sqlite
pytest -v --cov=.
```

### 3. Run Postman / Newman API Tests Locally
With the backend running on `http://localhost:5000`:
```bash
npx newman run postman/student-api-tests.json --env-var baseUrl=http://localhost:5000
```

### 4. Start Local Jenkins + SonarQube (Optional Lab Setup)
```bash
docker compose -f docker-compose.devops.yml up -d
```
- **Jenkins:** http://localhost:8080
- **SonarQube:** http://localhost:9000 (default login: `admin` / `admin`)

Configure in Jenkins:
1. **Credentials (`Manage Jenkins -> Credentials`):**
   - `dockerhub-credentials` (Username with password for Docker Hub)
   - `mysql-root-password` (Secret text, e.g., `rootpassword`)
2. **Tools & System:**
   - Install `SonarScanner` under Global Tool Configuration (named `SonarScanner`)
   - Configure SonarQube Server under `Configure System` (named `SonarQube`)
3. **Pipeline Job:**
   - Point to your GitHub repository & `Jenkinsfile`
   - Enable GitHub webhook or Poll SCM (`* * * * *`) for automatic triggers on push.

---

## Live Demonstration Flow (12–15 Minutes)
1. **Working App:** Open `http://localhost:3000`, add **Ajay**, mark attendance, update department, delete a sample record.
2. **GitHub:** Show repo structure (`frontend/`, `backend/`, `database/`, `Jenkinsfile`, `docker-compose.yml`).
3. **Code Change & Auto-Trigger:** Update `Student Management System` to `Student Management System - Version 2` in `frontend/src/App.jsx`, commit & push to `main`. Show Jenkins automatically running Stage 1 (CI) and Stage 2 (CD).
4. **SonarQube:** Show bugs, vulnerabilities, code smells, coverage, and Quality Gate status.
5. **Postman & Newman:** Show `POST /api/students`, `GET /api/students`, `PUT /api/students/101`, `DELETE /api/students/101` in Postman and the Newman CLI test output inside Jenkins.
6. **Docker & Docker Hub:** Run `docker ps` showing `sms-frontend`, `sms-backend`, and `sms-mysql`, plus pushed tags on Docker Hub.
7. **Final Verification:** Refresh `http://localhost:3000` to confirm `Student Management System - Version 2` is live.
