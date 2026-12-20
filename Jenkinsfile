pipeline {
    agent any

    environment {
        IMAGE_NAME = 'banking-api'
        IMAGE_TAG = 'latest'
    }

    stages {

pipeline {
    agent any

    stages {

        stage('Smoke test') {
            steps {
                sh '''
                    set -eu

                    docker rm -f banking-api-ci >/dev/null 2>&1 || true

                    docker run -d \
                      --name banking-api-ci \
                      --network container:jenkins \
                      ${IMAGE_NAME}:${IMAGE_TAG}

                    cleanup() {
                        docker rm -f banking-api-ci >/dev/null 2>&1 || true
                    }

                    trap cleanup EXIT

                    for i in $(seq 1 15); do
                        if curl --fail --silent http://127.0.0.1:5000/health; then
                            echo "Application health check successful"
                            exit 0
                        fi
                        sleep 2
                    done

                    echo "Application health check failed"
                    exit 1
                '''
            }
        }

    }
}
