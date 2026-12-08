// Pipeline DevSecOps - ENSAF Réclamations
//
// Jenkins tourne dans un conteneur et pilote le Docker de la machine hôte.
// Chaque outil de sécurité est lancé dans son propre conteneur : rien à installer.
// "--volumes-from jenkins" donne à ces conteneurs l'accès au code (workspace).
//
// Les analyses de sécurité (Gitleaks, Bandit, pip-audit, npm audit, Trivy, ZAP) ne
// bloquent pas le pipeline : un problème le marque UNSTABLE (orange) et les rapports
// sont archivés dans "Artifacts". Les tests, le build et le déploiement sont bloquants.

pipeline {
    agent any

    options {
        buildDiscarder(logRotator(numToKeepStr: '10'))
        disableConcurrentBuilds()
        timeout(time: 45, unit: 'MINUTES')
    }

    environment {
        VOLUMES      = '--volumes-from jenkins'
        IMAGE        = 'ensaf-reclamations:latest'
        APP_NETWORK  = 'ensaf_default'        // réseau créé par docker compose (projet "ensaf")
        TEST_NETWORK = 'ensaf-ci'
        TEST_DB      = 'ensaf-testdb'
    }

    stages {

        stage('Préparation') {
            steps {
                sh '''
                    rm -rf reports && mkdir -p reports
                    docker version --format 'Docker {{.Server.Version}}'
                    docker compose version
                '''
            }
        }

        stage('Secrets (Gitleaks)') {
            steps {
                // Un mot de passe ou une clé trouvé dans le code marque le build en orange
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        docker run --rm $VOLUMES zricethezav/gitleaks:latest \
                            detect --no-git --source "$WORKSPACE" --no-banner --redact \
                            --report-format json --report-path "$WORKSPACE/reports/gitleaks.json"
                    '''
                }
            }
        }

        stage('SAST + dépendances') {
            parallel {
                stage('Python : Bandit + pip-audit') {
                    steps {
                        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                            sh '''
                                docker run --rm $VOLUMES -w "$WORKSPACE/backend" python:3.12-slim sh -c "
                                    pip install -q --disable-pip-version-check bandit pip-audit &&
                                    bandit -r app -ll -f txt -o ../reports/bandit.txt ; B=\\$? ;
                                    cat ../reports/bandit.txt ;
                                    pip-audit -r requirements.txt | tee ../reports/pip-audit.txt ; P=\\$? ;
                                    exit \\$(( B + P ))"
                            '''
                        }
                    }
                }
                stage('JavaScript : npm audit') {
                    steps {
                        catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                            sh '''
                                docker run --rm $VOLUMES -w "$WORKSPACE/frontend" node:22-alpine sh -c "
                                    npm audit --omit=dev --audit-level=high > ../reports/npm-audit.txt ; C=\\$? ;
                                    cat ../reports/npm-audit.txt ; exit \\$C"
                            '''
                        }
                    }
                }
            }
        }

        stage('Tests unitaires') {
            steps {
                // Base MySQL jetable, uniquement pour les tests
                sh '''
                    docker network create $TEST_NETWORK >/dev/null 2>&1 || true
                    docker rm -f $TEST_DB >/dev/null 2>&1 || true
                    docker run -d --name $TEST_DB --network $TEST_NETWORK \
                        -e MYSQL_ROOT_PASSWORD=ci-root -e MYSQL_DATABASE=reclamations_test \
                        -e MYSQL_USER=reclamations_test -e MYSQL_PASSWORD=ci-test \
                        --health-cmd "mysqladmin ping -h 127.0.0.1 -uroot -pci-root --silent" \
                        --health-interval 3s --health-retries 60 \
                        mysql:8.4

                    echo "Attente de MySQL..."
                    for i in $(seq 1 60); do
                        [ "$(docker inspect -f '{{.State.Health.Status}}' $TEST_DB)" = "healthy" ] && break
                        sleep 3
                    done

                    docker run --rm --network $TEST_NETWORK $VOLUMES -w "$WORKSPACE/backend" \
                        -e MYSQL_HOST=$TEST_DB -e MYSQL_TEST_PASSWORD=ci-test \
                        python:3.12-slim sh -c "
                            pip install -q --disable-pip-version-check -r requirements-dev.txt &&
                            python -m pytest -q -p no:cacheprovider \
                                --cov=app --cov-report=term --junitxml=../reports/tests.xml"
                '''
            }
            post {
                always {
                    sh 'docker rm -f $TEST_DB >/dev/null 2>&1 || true; docker network rm $TEST_NETWORK >/dev/null 2>&1 || true'
                }
            }
        }

        stage('Build image Docker') {
            steps {
                sh 'docker compose build app'
            }
        }

        stage('Scan image (Trivy)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        set +e
                        docker run --rm -v /var/run/docker.sock:/var/run/docker.sock \
                            -v trivy-cache:/root/.cache/ aquasec/trivy:latest \
                            image --no-progress --severity HIGH,CRITICAL --ignore-unfixed \
                            --exit-code 1 $IMAGE > reports/trivy.txt 2>&1
                        CODE=$?
                        cat reports/trivy.txt
                        exit $CODE
                    '''
                }
            }
        }

        stage('Déploiement') {
            steps {
                // --wait : attend que MySQL et l'application soient "healthy"
                sh '''
                    docker compose up -d --wait --wait-timeout 180
                    docker compose ps
                '''
            }
        }

        stage('DAST (OWASP ZAP)') {
            steps {
                catchError(buildResult: 'UNSTABLE', stageResult: 'UNSTABLE') {
                    sh '''
                        docker rm -f zap >/dev/null 2>&1 || true
                        set +e
                        docker run --name zap --network $APP_NETWORK zaproxy/zaproxy:stable sh -c "
                            mkdir -p /zap/wrk &&
                            zap-baseline.py -t http://app:5000 -r zap-report.html -J zap-report.json -I"
                        CODE=$?
                        docker cp zap:/zap/wrk/zap-report.html reports/ 2>/dev/null
                        docker cp zap:/zap/wrk/zap-report.json reports/ 2>/dev/null
                        docker rm -f zap >/dev/null
                        exit $CODE
                    '''
                }
            }
        }
    }

    post {
        always {
            archiveArtifacts artifacts: 'reports/**', allowEmptyArchive: true
        }
        success {
            echo 'Application déployée : http://localhost:8080'
        }
    }
}
