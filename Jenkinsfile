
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

    stages {

        stage('Checkout') {
            steps {
                echo 'Downloading BRSR application source code'
                checkout scm

                sh '''
                    echo "Worker: $(hostname)"
                    echo "User: $(whoami)"
                    git log -1 --oneline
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


    }

    post {
        success {
            echo 'BRSR CI PIPELINE SUCCESSFUL'
        }

        failure {
            echo 'BRSR CI PIPELINE FAILED - Check the failed stage'
        }

        always {
            echo 'CI pipeline execution completed'
        }
    }
}
