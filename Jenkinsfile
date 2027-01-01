
pipeline {

    agent {
        label 'worker'
    }

    options {
        timestamps()
        disableConcurrentBuilds()
        timeout(time: 120, unit: 'MINUTES')
        skipDefaultCheckout(true)
    }

    environment {
        DOCKERHUB_USER = 'bobber2754'
        DOCKERHUB_CREDENTIALS = 'dockerhub-credentials'
    }

    stages {

        // ==========================================
        // 1. CHECKOUT
        // ==========================================

        stage('Checkout') {
            steps {
                echo 'Downloading BRSR application source code'

                checkout scm

                script {
                    env.IMAGE_TAG = sh(
                        script: 'git rev-parse --short=12 HEAD',
                        returnStdout: true
                    ).trim()

                    env.BACKEND_IMAGE =
                        "${env.DOCKERHUB_USER}/brsr-backend:${env.IMAGE_TAG}"

                    env.FRONTEND_IMAGE =
                        "${env.DOCKERHUB_USER}/brsr-frontend:${env.IMAGE_TAG}"
                }

                sh '''
                    echo "Worker: $(hostname)"
                    echo "User: $(whoami)"
                    git log -1 --oneline

                    echo "Image tag: ${IMAGE_TAG}"
                '''
            }
        }


        // ==========================================
        // 2. DETECT RELEVANT CHANGES
        // ==========================================

        stage('Detect Relevant Changes') {
            steps {
                script {

                    def previousCommit = env.GIT_PREVIOUS_COMMIT

                    if (!previousCommit?.trim() ||
                        !(previousCommit ==~ /[0-9a-fA-F]{40}/)) {

                        env.RUN_CI = 'true'

                        echo 'First build or previous commit unavailable.'
                        echo 'Running CI safely.'

                    } else {

                        def changedFiles = sh(
                            script: "git diff --name-only ${previousCommit} HEAD",
                            returnStdout: true
                        ).trim()

                        def files = changedFiles
                            ? changedFiles.split('\n').findAll { it.trim() }
                            : []

                        def excludedPaths = [
                            'brsr-manifest/',
                            'argocd/',
                            'Jenkinsfile-cd'
                        ]

                        def relevantFiles = files.findAll { path ->

                            !excludedPaths.any { excluded ->

                                excluded.endsWith('/')
                                    ? path.startsWith(excluded)
                                    : path == excluded
                            }
                        }

                        env.RUN_CI =
                            relevantFiles.isEmpty() ? 'false' : 'true'

                        echo "Previous commit: ${previousCommit}"
                        echo "Changed files: ${files}"
                        echo "Relevant files: ${relevantFiles}"
                        echo "RUN_CI: ${env.RUN_CI}"
                    }
                }
            }
        }


        // ==========================================
        // 3. GITLEAKS SECRET SCAN
        // ==========================================

        stage('Gitleaks Secret Scan') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Scanning BRSR repository for exposed secrets'

                sh '''
                    gitleaks detect \
                        --source . \
                        --config .gitleaks.toml \
                        --verbose \
                        --redact
                '''
            }
        }


        // ==========================================
        // 4. BACKEND VALIDATION
        // ==========================================

        stage('Backend Validation') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Checking Python backend syntax'

                sh '''
                    python3 --version

                    find Backend \
                        -type d \\( -name venv -o -name __pycache__ \\) -prune \
                        -o -type f -name "*.py" -print0 \
                        | xargs -0 -r python3 -m py_compile
                '''
            }
        }


        // ==========================================
        // 5. FRONTEND BUILD
        // ==========================================

        stage('Frontend Build') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                dir('frontend') {

                    echo 'Building React frontend'

                    sh '''
                        node --version
                        npm --version

                        npm ci

                        CI=false npm run build
                    '''
                }
            }
        }


        // ==========================================
        // 6. OWASP DEPENDENCY CHECK
        // ==========================================

        stage('OWASP Dependency Check') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Scanning BRSR application dependencies'

                dependencyCheck(
                    odcInstallation: 'DP-Check',
                    additionalArguments: '''
                        --project "BRSR Application"
                        --scan "${WORKSPACE}/Backend"
                        --scan "${WORKSPACE}/frontend"
                        --exclude "**/venv/**"
                        --exclude "**/node_modules/**"
                        --exclude "**/build/**"
                        --format HTML
                        --format XML
                        --ossIndexRemoteErrorWarnOnly true
                        --out "${WORKSPACE}/dependency-check-report"
                    '''
                )

                archiveArtifacts(
                    artifacts: 'dependency-check-report/**',
                    allowEmptyArchive: false
                )
            }
        }


        // ==========================================
        // 7. SONARQUBE ANALYSIS
        // ==========================================

        stage('SonarQube Code Analysis') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                script {

                    def scannerHome = tool 'SonarScanner'

                    withSonarQubeEnv('SonarQube') {

                        sh """
                            ${scannerHome}/bin/sonar-scanner
                        """
                    }
                }
            }
        }


        // ==========================================
        // 8. SONARQUBE QUALITY GATE
        // ==========================================

        stage('SonarQube Quality Gate') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {

                timeout(time: 10, unit: 'MINUTES') {

                    waitForQualityGate abortPipeline: true
                }
            }
        }


        // ==========================================
        // 9. TRIVY FILESYSTEM SCAN
        // ==========================================

        stage('Trivy Filesystem Scan') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Scanning application dependencies and configuration'

                sh '''
                    trivy fs \
                        --scanners vuln,misconfig \
                        --severity HIGH,CRITICAL \
                        --exit-code 0 \
                        --skip-dirs frontend/node_modules \
                        --skip-dirs frontend/build \
                        --skip-dirs Backend/venv \
                        .
                '''
            }
        }


        // ==========================================
        // 10. DOCKER IMAGE BUILD
        // ==========================================

        stage('Docker Image Build') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Building BRSR application Docker images'

                sh '''
                    docker build --pull \
                        -t ${BACKEND_IMAGE} \
                        -f Backend/Dockerfile \
                        Backend

                    docker build --pull \
                        --build-arg REACT_APP_API_URL=/api \
                        -t ${FRONTEND_IMAGE} \
                        -f frontend/Dockerfile \
                        frontend
                '''
            }
        }


        // ==========================================
        // 11. TRIVY IMAGE SCAN
        // ==========================================

        stage('Trivy Image Scan') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Scanning application images for HIGH and CRITICAL vulnerabilities'

                sh '''
                    trivy image \
                        --severity HIGH,CRITICAL \
                        --exit-code 0 \
                        ${BACKEND_IMAGE}

                    trivy image \
                        --severity HIGH,CRITICAL \
                        --exit-code 0 \
                        ${FRONTEND_IMAGE}
                '''
            }
        }


        // ==========================================
        // 12. DOCKER HUB PUSH
        // ==========================================

        stage('Docker Hub Push') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {
                echo 'Pushing verified images to Docker Hub'

                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKER_USER',
                        passwordVariable: 'DOCKER_TOKEN'
                    )
                ]) {

                    sh '''
                        set -e

                        echo "$DOCKER_TOKEN" | docker login \
                            --username "$DOCKER_USER" \
                            --password-stdin

                        trap 'docker logout' EXIT

                        docker push ${BACKEND_IMAGE}

                        docker push ${FRONTEND_IMAGE}
                    '''
                }
            }
        }


        // ==========================================
        // 13. TRIGGER CD PIPELINE
        // ==========================================

        stage('Trigger CD Pipeline') {

            when {
                expression {
                    env.RUN_CI == 'true'
                }
            }

            steps {

                echo "Triggering CD with image tag: ${IMAGE_TAG}"

                build(
                    job: 'post-cd',
                    wait: false,
                    parameters: [
                        string(
                            name: 'IMAGE_TAG',
                            value: env.IMAGE_TAG
                        )
                    ]
                )
            }
        }

    }


    // ==========================================
    // POST BUILD ACTIONS
    // ==========================================

    post {

        success {
            script {

                if (env.RUN_CI == 'true') {

                    echo 'BRSR CI PIPELINE SUCCESSFUL'

                    echo "Docker images pushed with tag: ${env.IMAGE_TAG}"

                } else {

                    echo 'Deployment-only changes detected.'
                    echo 'CI stages skipped successfully.'
                }
            }
        }

        failure {
            echo 'BRSR CI PIPELINE FAILED - Check the failed stage'
        }

        always {
            echo 'CI pipeline execution completed'
        }

    }
}
