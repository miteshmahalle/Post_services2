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


        stage('Gitleaks Secret Scan') {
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


        stage('Backend Validation') {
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


        stage('Frontend Build') {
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


        stage('OWASP Dependency Check') {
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


        stage('SonarQube Code Analysis') {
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


        stage('SonarQube Quality Gate') {
            steps {
                timeout(time: 10, unit: 'MINUTES') {
                    waitForQualityGate abortPipeline: true
                }
            }
        }


        stage('Trivy Filesystem Scan') {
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


        stage('Docker Image Build') {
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


        stage('Trivy Image Scan') {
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


        stage('Docker Hub Push') {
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

    }


    post {

        success {
            echo 'BRSR CI PIPELINE SUCCESSFUL'

            echo "Docker images pushed with tag: ${env.IMAGE_TAG}"
        }

        failure {
            echo 'BRSR CI PIPELINE FAILED - Check the failed stage'
        }

        always {
            echo 'CI pipeline execution completed'
        }

    }
}
