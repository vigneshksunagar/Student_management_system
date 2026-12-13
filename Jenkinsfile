def runCmd(String unixCmd, String winCmd) {
    if (isUnix()) {
        sh unixCmd
    } else {
        withEnv(["PATH+EXTRA=${env.WIN_EXTRA_PATH}"]) {
            bat winCmd
        }
    }
}

def runPs(String psCmd) {
    withEnv(["PATH+EXTRA=${env.WIN_EXTRA_PATH}"]) {
        powershell psCmd
    }
}

pipeline {
    agent any

    parameters {
        string(name: 'DOCKERHUB_USER', defaultValue: 'vksss', description: 'Docker Hub username for publishing images')
        booleanParam(name: 'RUN_SONARQUBE', defaultValue: true, description: 'Run SonarQube static code analysis and Quality Gate check')
        booleanParam(name: 'PUSH_TO_DOCKERHUB', defaultValue: true, description: 'Push built images to Docker Hub (requires dockerhub-credentials)')
    }

    environment {
        BACKEND_IMAGE        = "${params.DOCKERHUB_USER}/student-mgmt-backend"
        FRONTEND_IMAGE       = "${params.DOCKERHUB_USER}/student-mgmt-frontend"
        IMAGE_TAG            = "${env.BUILD_NUMBER}"
        TEST_API_PORT        = "5055"
        COMPOSE_PROJECT_NAME = "stu_mgt_devop"
        WIN_EXTRA_PATH       = "C:\\Users\\HP\\AppData\\Local\\Programs\\Python\\Python313;C:\\Users\\HP\\AppData\\Local\\Programs\\Python\\Python313\\Scripts;C:\\Users\\HP\\AppData\\Local\\Programs\\DockerDesktop\\resources\\bin"
    }

    stages {
        stage('Stage 1: Continuous Integration (CI)') {
            stages {
                stage('1.1 Checkout Source Code') {
                    steps {
                        checkout scm
                    }
                }

                stage('1.2 Backend Dependencies & Pytest') {
                    steps {
                        dir('backend') {
                            runCmd(
                                '''
                                python3 -m venv .venv
                                . .venv/bin/activate
                                pip install --upgrade pip
                                pip install -r requirements.txt
                                DB_BACKEND=sqlite pytest -p no:cacheprovider -v --cov=. --cov-report=xml:coverage.xml --junitxml=pytest-results.xml
                                ''',
                                '''
                                if not exist .venv python -m venv .venv || exit /b 1
                                call .venv\\Scripts\\activate.bat || exit /b 1
                                pip install -r requirements.txt || exit /b 1
                                set DB_BACKEND=sqlite
                                pytest -p no:cacheprovider -v --cov=. --cov-report=xml:coverage.xml --junitxml=pytest-results.xml || exit /b 1
                                '''
                            )
                        }
                    }
                    post {
                        always {
                            junit allowEmptyResults: true, testResults: 'backend/pytest-results.xml'
                        }
                    }
                }

                stage('1.3 Frontend Build Verification') {
                    steps {
                        dir('frontend') {
                            runCmd(
                                '''
                                npm ci || npm install
                                npm run build
                                ''',
                                '''
                                call npm install || exit /b 1
                                call npm run build || exit /b 1
                                '''
                            )
                        }
                    }
                }

                stage('1.4 SonarQube Static Analysis & Quality Gate') {
                    when {
                        expression { return params.RUN_SONARQUBE }
                    }
                    steps {
                        withCredentials([string(credentialsId: 'sonarqube-token', variable: 'SONAR_TOKEN')]) {
                            script {
                                if (isUnix()) {
                                    sh '''
                                        if [ -f backend/coverage.xml ]; then
                                            sed -i 's#<source>.*</source>#<source>/usr/src/backend</source>#' backend/coverage.xml
                                        fi
                                        docker run --rm --add-host=host.docker.internal:host-gateway \
                                            -v "$(pwd):/usr/src" -w /usr/src \
                                            sonarsource/sonar-scanner-cli \
                                            -Dsonar.host.url=http://host.docker.internal:9000 \
                                            -Dsonar.login="${SONAR_TOKEN}"
                                    '''
                                } else {
                                    runPs '''
                                        $ErrorActionPreference = 'Stop'
                                        if (Test-Path 'backend\\.pytest_cache') {
                                            Remove-Item 'backend\\.pytest_cache' -Recurse -Force -ErrorAction SilentlyContinue
                                        }
                                        if (Test-Path 'backend\\coverage.xml') {
                                            $cov = Get-Content 'backend\\coverage.xml' -Raw
                                            $cov = $cov -replace '<source>.*?</source>', '<source>/usr/src/backend</source>'
                                            Set-Content 'backend\\coverage.xml' $cov -NoNewline
                                        }
                                        docker run --rm --user 0 --add-host=host.docker.internal:host-gateway `
                                            -v "${PWD}:/usr/src" -w /usr/src `
                                            sonarsource/sonar-scanner-cli `
                                            "-Dsonar.host.url=http://host.docker.internal:9000" `
                                            "-Dsonar.login=$($env:SONAR_TOKEN)"
                                        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

                                        Start-Sleep -Seconds 5
                                        $pair = "$($env:SONAR_TOKEN):"
                                        $b64 = [Convert]::ToBase64String([System.Text.Encoding]::ASCII.GetBytes($pair))
                                        $qg = Invoke-RestMethod -Uri "http://localhost:9000/api/qualitygates/project_status?projectKey=student-management-system" -Headers @{Authorization="Basic $b64"}
                                        Write-Host "SonarQube Quality Gate: $($qg.projectStatus.status)"
                                        if ($qg.projectStatus.status -ne 'OK') {
                                            throw "SonarQube Quality Gate failed: $($qg.projectStatus.status)"
                                        }
                                    '''
                                }
                            }
                        }
                    }
                }

                stage('1.5 Postman / Newman API Tests') {
                    steps {
                        script {
                            if (isUnix()) {
                                sh '''
                                    set -e
                                    . backend/.venv/bin/activate
                                    export DB_BACKEND=sqlite
                                    export SQLITE_PATH="/tmp/newman_test_${BUILD_NUMBER}.db"
                                    export PORT="${TEST_API_PORT}"

                                    python3 backend/app.py > /tmp/flask_ci_${BUILD_NUMBER}.log 2>&1 &
                                    SERVER_PID=$!
                                    trap "kill ${SERVER_PID} 2>/dev/null || true; rm -f /tmp/newman_test_${BUILD_NUMBER}.db" EXIT

                                    for i in $(seq 1 20); do
                                        if curl -sf "http://127.0.0.1:${TEST_API_PORT}/api/health" >/dev/null; then
                                            break
                                        fi
                                        sleep 1
                                    done

                                    npx --yes newman run postman/student-api-tests.json \
                                        --env-var "baseUrl=http://127.0.0.1:${TEST_API_PORT}" \
                                        --reporters cli,junit \
                                        --reporter-junit-export postman/newman-report.xml
                                '''
                            } else {
                                runPs '''
                                    $ErrorActionPreference = 'Stop'
                                    $env:DB_BACKEND = 'sqlite'
                                    $env:SQLITE_PATH = "backend/newman_ci_${env:BUILD_NUMBER}.db"
                                    $env:PORT = $env:TEST_API_PORT

                                    $proc = Start-Process -FilePath 'backend\\.venv\\Scripts\\python.exe' -ArgumentList 'backend\\app.py' -PassThru -NoNewWindow
                                    try {
                                        $healthy = $false
                                        for ($i = 0; $i -lt 20; $i++) {
                                            try {
                                                $r = Invoke-WebRequest -Uri "http://127.0.0.1:$($env:TEST_API_PORT)/api/health" -UseBasicParsing -TimeoutSec 2
                                                if ($r.StatusCode -eq 200) { $healthy = $true; break }
                                            } catch {}
                                            Start-Sleep -Seconds 1
                                        }
                                        if (-not $healthy) { throw 'Test API failed to start' }

                                        npx --yes newman run postman/student-api-tests.json `
                                            --env-var "baseUrl=http://127.0.0.1:$($env:TEST_API_PORT)" `
                                            --reporters cli,junit `
                                            --reporter-junit-export postman/newman-report.xml
                                        if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }
                                    } finally {
                                        Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
                                        Remove-Item $env:SQLITE_PATH -Force -ErrorAction SilentlyContinue
                                    }
                                '''
                            }
                        }
                    }
                    post {
                        always {
                            junit allowEmptyResults: true, testResults: 'postman/newman-report.xml'
                        }
                    }
                }
            }
        }

        stage('Stage 2: Continuous Deployment (CD)') {
            stages {
                stage('2.1 Build Docker Images') {
                    steps {
                        runCmd(
                            '''
                            docker build -t "${BACKEND_IMAGE}:${IMAGE_TAG}" -t "${BACKEND_IMAGE}:latest" ./backend
                            docker build -t "${FRONTEND_IMAGE}:${IMAGE_TAG}" -t "${FRONTEND_IMAGE}:latest" ./frontend
                            ''',
                            '''
                            docker build -t "%BACKEND_IMAGE%:%IMAGE_TAG%" -t "%BACKEND_IMAGE%:latest" ./backend || exit /b 1
                            docker build -t "%FRONTEND_IMAGE%:%IMAGE_TAG%" -t "%FRONTEND_IMAGE%:latest" ./frontend || exit /b 1
                            '''
                        )
                    }
                }

                stage('2.2 Push Images to Docker Hub') {
                    when {
                        expression { return params.PUSH_TO_DOCKERHUB }
                    }
                    steps {
                        withCredentials([usernamePassword(
                            credentialsId: 'dockerhub-credentials',
                            usernameVariable: 'DOCKER_USER',
                            passwordVariable: 'DOCKER_PASS'
                        )]) {
                            runCmd(
                                '''
                                echo "$DOCKER_PASS" | docker login -u "$DOCKER_USER" --password-stdin
                                docker push "${BACKEND_IMAGE}:${IMAGE_TAG}"
                                docker push "${BACKEND_IMAGE}:latest"
                                docker push "${FRONTEND_IMAGE}:${IMAGE_TAG}"
                                docker push "${FRONTEND_IMAGE}:latest"
                                docker logout
                                ''',
                                '''
                                echo %DOCKER_PASS%| docker login -u %DOCKER_USER% --password-stdin || exit /b 1
                                docker push "%BACKEND_IMAGE%:%IMAGE_TAG%" || exit /b 1
                                docker push "%BACKEND_IMAGE%:latest" || exit /b 1
                                docker push "%FRONTEND_IMAGE%:%IMAGE_TAG%" || exit /b 1
                                docker push "%FRONTEND_IMAGE%:latest" || exit /b 1
                                docker logout
                                '''
                            )
                        }
                    }
                }

                stage('2.3 Deploy with Docker Compose') {
                    steps {
                        runCmd(
                            'docker compose up -d --build --remove-orphans',
                            'docker compose up -d --build --remove-orphans || exit /b 1'
                        )
                    }
                }

                stage('2.4 Verify Deployed Application') {
                    steps {
                        script {
                            if (isUnix()) {
                                sh '''
                                    set -e
                                    for i in $(seq 1 30); do
                                        if curl -sf http://localhost:5000/api/health && curl -sf http://localhost:3000 >/dev/null; then
                                            echo "Deployment verified: Backend and Frontend are healthy."
                                            docker compose ps
                                            exit 0
                                        fi
                                        sleep 2
                                    done
                                    echo "Deployment verification timed out."
                                    exit 1
                                '''
                            } else {
                                runPs '''
                                    $ErrorActionPreference = 'Stop'
                                    for ($i = 0; $i -lt 30; $i++) {
                                        try {
                                            $api = Invoke-WebRequest -Uri 'http://localhost:5000/api/health' -UseBasicParsing -TimeoutSec 2
                                            $ui  = Invoke-WebRequest -Uri 'http://localhost:3000' -UseBasicParsing -TimeoutSec 2
                                            if ($api.StatusCode -eq 200 -and $ui.StatusCode -eq 200) {
                                                Write-Host 'Deployment verified: Backend and Frontend are healthy.'
                                                docker compose ps
                                                exit 0
                                            }
                                        } catch {}
                                        Start-Sleep -Seconds 2
                                    }
                                    throw 'Deployment verification timed out.'
                                '''
                            }
                        }
                    }
                }
            }
        }
    }

    post {
        success {
            echo "Pipeline succeeded! Application is live at http://localhost:3000"
        }
        failure {
            echo "Pipeline failed! Check test results, SonarQube Quality Gate, or container logs."
        }
    }
}
