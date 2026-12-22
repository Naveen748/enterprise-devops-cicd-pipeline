
pipeline {
    agent any

    environment {
        IMAGE_NAME = 'enterprise-banking-api'
    }

    stages {

        stage('Install Dependencies') {
            steps {
                sh '''
                    set -eu

                    python3 -m venv .venv-ci
                    .venv-ci/bin/pip install --upgrade pip
                    .venv-ci/bin/pip install -r app/requirements.txt
                '''
            }
        }

        stage('Run Python Tests') {
            steps {
                sh '''
                    set -eu

                    .venv-ci/bin/python -m pytest -v app/tests/
                '''
            }
        }

        stage('Build Docker Image') {
            steps {
                sh '''
                    set -eu

                    docker build \
                      -t ${IMAGE_NAME}:ci-${BUILD_NUMBER} \
                      -f app/Dockerfile app
                '''
            }
        }

        stage('Smoke Test') {
            steps {
                sh '''
                    set -eu

                    IMAGE_TAG="${IMAGE_NAME}:ci-${BUILD_NUMBER}"

                    docker rm -f banking-api-ci >/dev/null 2>&1 || true

                    cleanup() {
                        docker rm -f banking-api-ci >/dev/null 2>&1 || true
                    }

                    trap cleanup EXIT

                    docker run -d \
                      --name banking-api-ci \
                      --network container:jenkins \
                      "$IMAGE_TAG"

                    HEALTH_OK=0

                    for i in $(seq 1 15); do
                        if curl --fail --silent \
                          http://127.0.0.1:5000/health; then

                            echo
                            echo "Application health check successful"
                            HEALTH_OK=1
                            break
                        fi

                        sleep 2
                    done

                    if [ "$HEALTH_OK" -ne 1 ]; then
                        echo "Application health check failed"
                        exit 1
                    fi

                    METRICS_OUTPUT="$(curl --fail --silent \
                      http://127.0.0.1:5000/metrics)"

                    if ! printf '%s\n' "$METRICS_OUTPUT" | \
                      grep -q 'banking_api_http_requests_total'; then
                        echo "Prometheus metrics check failed"
                        exit 1
                    fi

                    echo "Prometheus metrics check successful"
                    echo "All smoke tests passed"
                '''
            }
        }

        stage('Push Docker Image') {
            steps {
                withCredentials([
                    usernamePassword(
                        credentialsId: 'dockerhub-credentials',
                        usernameVariable: 'DOCKERHUB_USER',
                        passwordVariable: 'DOCKERHUB_TOKEN'
                    )
                ]) {
                    sh '''
                        set -eu

                        LOCAL_IMAGE="${IMAGE_NAME}:ci-${BUILD_NUMBER}"
                        REMOTE_IMAGE="${DOCKERHUB_USER}/${IMAGE_NAME}"

                        printf '%s' "$DOCKERHUB_TOKEN" | \
                          docker login \
                          --username "$DOCKERHUB_USER" \
                          --password-stdin

                        trap 'docker logout >/dev/null 2>&1 || true' EXIT

                        docker tag "$LOCAL_IMAGE" \
                          "$REMOTE_IMAGE:build-${BUILD_NUMBER}"

                        docker tag "$LOCAL_IMAGE" \
                          "$REMOTE_IMAGE:latest"

                        docker push "$REMOTE_IMAGE:build-${BUILD_NUMBER}"

                        docker push "$REMOTE_IMAGE:latest"

                        echo "Docker Hub publishing completed"
                    '''
                }
            }
        }
    }

    post {
        always {
            sh '''
                docker rm -f banking-api-ci >/dev/null 2>&1 || true
            '''
        }

        success {
            echo 'Enterprise Banking API CI/CD pipeline completed successfully!'
        }

        failure {
            echo 'Pipeline failed. Please check Jenkins Console Output.'
        }
    }
}
