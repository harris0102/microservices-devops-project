pipeline {
    agent any

    environment {
        DOCKERHUB_USER = "harrydocker0102"
        IMAGE_TAG = "${BUILD_NUMBER}"
        KUBECONFIG = "/var/jenkins_home/.kube/config"
    }

    stages {
        stage('1. Code Fetch') {
            steps {
                checkout scm
                sh '''
                    echo "=== Repository & Branch Information ==="
                    git remote -v
                    echo "Branch: ${GIT_BRANCH}"
                    echo "Commit: $(git rev-parse HEAD)"
                    git status -s
                    echo "Checkout Status: SUCCESS"
                '''
            }
        }

        stage('2. Code Build') {
            parallel {
                stage('Build Vote') {
                    steps {
                        sh 'docker build -t vote-build-check ./vote'
                    }
                }
                stage('Build Result') {
                    steps {
                        sh 'docker build -t result-build-check ./result'
                    }
                }
                stage('Build Worker') {
                    steps {
                        sh 'docker build --build-arg BUILDPLATFORM=linux/amd64 -t worker-build-check ./worker'
                    }
                }
            }
        }

        stage('3. Code Unit Testing') {
            steps {
                sh '''
                    mkdir -p test-reports
                    docker rm -f vote-unit-runner || true
                    docker run --name vote-unit-runner vote-build-check \
                        sh -c "pip install --no-cache-dir pytest && pytest tests/ --junitxml=/usr/local/app/unit-results.xml"
                    docker cp vote-unit-runner:/usr/local/app/unit-results.xml test-reports/unit-results.xml
                    docker rm -f vote-unit-runner || true
                '''
            }
            post {
                always {
                    junit allowEmptyResults: false, testResults: 'test-reports/unit-results.xml'
                }
            }
        }

        stage('4. Docker Image Creation') {
            steps {
                withCredentials([usernamePassword(credentialsId: 'dockerhub-creds', usernameVariable: 'DH_USER', passwordVariable: 'DH_PASS')]) {
                    sh '''
                        echo "$DH_PASS" | docker login -u "$DH_USER" --password-stdin

                        docker tag vote-build-check ${DOCKERHUB_USER}/voting-vote:${IMAGE_TAG}
                        docker tag vote-build-check ${DOCKERHUB_USER}/voting-vote:latest
                        docker tag worker-build-check ${DOCKERHUB_USER}/voting-worker:${IMAGE_TAG}
                        docker tag worker-build-check ${DOCKERHUB_USER}/voting-worker:latest
                        docker tag result-build-check ${DOCKERHUB_USER}/voting-result:${IMAGE_TAG}
                        docker tag result-build-check ${DOCKERHUB_USER}/voting-result:latest

                        docker push ${DOCKERHUB_USER}/voting-vote:${IMAGE_TAG}
                        docker push ${DOCKERHUB_USER}/voting-vote:latest
                        docker push ${DOCKERHUB_USER}/voting-worker:${IMAGE_TAG}
                        docker push ${DOCKERHUB_USER}/voting-worker:latest
                        docker push ${DOCKERHUB_USER}/voting-result:${IMAGE_TAG}
                        docker push ${DOCKERHUB_USER}/voting-result:latest
                    '''
                }
            }
        }

        stage('5. Functional Testing (Selenium)') {
            steps {
                sh '''
                    docker network create e2e-test-net || true
                    docker rm -f test-redis test-db test-vote test-worker test-result selenium-chrome e2e-runner || true

                    docker run -d --name test-redis --network e2e-test-net --network-alias redis redis:alpine
                    docker run -d --name test-db --network e2e-test-net --network-alias db -e POSTGRES_USER=postgres -e POSTGRES_PASSWORD=postgres postgres:15-alpine
                    until docker exec test-db pg_isready -U postgres; do sleep 2; done
                    docker run -d --name test-vote --network e2e-test-net --network-alias vote ${DOCKERHUB_USER}/voting-vote:${IMAGE_TAG}
                    docker run -d --name test-worker --network e2e-test-net ${DOCKERHUB_USER}/voting-worker:${IMAGE_TAG}
                    docker run -d --name test-result --network e2e-test-net --network-alias result ${DOCKERHUB_USER}/voting-result:${IMAGE_TAG}
                    docker run -d --name selenium-chrome --network e2e-test-net --network-alias selenium-chrome --shm-size=1g selenium/standalone-chrome:latest
                    sleep 8

                    mkdir -p test-reports selenium-tests/screenshots
                    docker create --name e2e-runner --network e2e-test-net \
                        -w /workspace \
                        -e VOTE_URL="http://vote:80" \
                        -e RESULT_URL="http://result:4000" \
                        -e SELENIUM_HUB="http://selenium-chrome:4444/wd/hub" \
                        python:3.11-slim \
                        sh -c "pip install --no-cache-dir pytest selenium && pytest selenium-tests/test_e2e.py --junitxml=/workspace/selenium-results.xml"
                    docker cp selenium-tests e2e-runner:/workspace/selenium-tests
                    docker start -a e2e-runner
                '''
            }
            post {
                always {
                    sh '''
                        mkdir -p test-reports selenium-tests/screenshots
                        docker cp e2e-runner:/workspace/selenium-results.xml test-reports/selenium-results.xml || true
                        docker cp e2e-runner:/workspace/selenium-tests/screenshots/. selenium-tests/screenshots/ || true
                        docker rm -f test-redis test-db test-vote test-worker test-result selenium-chrome e2e-runner || true
                        docker network rm e2e-test-net || true
                    '''
                    junit allowEmptyResults: true, testResults: 'test-reports/selenium-results.xml'
                    archiveArtifacts artifacts: 'selenium-tests/screenshots/*.png', allowEmptyArchive: true
                }
            }
        }

        stage('6. Kubernetes Deployment') {
            steps {
                sh '''
                    export KUBECONFIG=/var/jenkins_home/.kube/config

                    kubectl apply -f k8s-specifications/db-pv-pvc.yaml
                    kubectl apply -f k8s-specifications/db-deployment.yaml
                    kubectl apply -f k8s-specifications/redis-deployment.yaml
                    kubectl apply -f k8s-specifications/vote-deployment.yaml
                    kubectl apply -f k8s-specifications/worker-deployment.yaml
                    kubectl apply -f k8s-specifications/result-deployment.yaml

                    kubectl rollout status deployment/db --timeout=120s
                    kubectl rollout status deployment/redis --timeout=120s
                    kubectl rollout status deployment/vote --timeout=120s
                    kubectl rollout status deployment/worker --timeout=120s
                    kubectl rollout status deployment/result --timeout=120s

                    echo "=== Verifying Deployed Pods, Services, PV/PVC, and HPA ==="
                    kubectl get pods,svc,pv,pvc,hpa
                '''
            }
        }
    }
}