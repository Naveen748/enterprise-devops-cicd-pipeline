pipeline {
 agent any
 environment {
 IMAGE_NAME = 'enterprise-banking-api'
 IMAGE_TAG = "${BUILD_NUMBER}"
 }
 stages {
 stage('Checkout') {
 steps { checkout scm }
 }
 stage('Test') {
 steps {
 dir('app') {
 sh 'python3 -m venv .venv'
 sh '. .venv/bin/activate && pip install -r requirements.txt'
 sh '. .venv/bin/activate && python -m pytest -v'
 }
 }
 }
 stage('Build image') {
 steps {
 sh 'docker build -t ${IMAGE_NAME}:${IMAGE_TAG} app/'
 }
 }
 stage('Smoke test') {
 steps {
 sh '''
 docker run -d --rm --name banking-api-ci -p 5001:5000 ${IMAGE_NAME}:${IMAGE_TAG}
 sleep 5
 curl --fail http://localhost:5001/health
 docker stop banking-api-ci
 '''
 }
 }
 }
 post {
 always {
 sh 'docker ps -a'
 }
 }
}
