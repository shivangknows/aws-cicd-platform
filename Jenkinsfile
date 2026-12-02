// Assumes Jenkins runs as a container on the same EC2 host as the app,
// with /var/run/docker.sock mounted in (see README "Set up Jenkins").
// The host's IAM instance profile (created by the Terraform ec2 module)
// is what authorizes the ECR login below — no AWS keys stored in Jenkins.

pipeline {
    agent any

    environment {
        AWS_REGION       = 'ap-south-1'                 // match your terraform.tfvars region
        ECR_REPO         = 'REPLACE_WITH_ECR_REPO_URL'   // from `terraform output ecr_repository_url`
        IMAGE_TAG        = "${env.BUILD_NUMBER}"
        CONTAINER_NAME   = 'password-recovery-app'
    }

    stages {
        stage('Checkout') {
            steps {
                checkout scm
            }
        }

        stage('Build Docker image') {
            steps {
                dir('app') {
                    sh "docker build -t ${CONTAINER_NAME}:${IMAGE_TAG} ."
                }
            }
        }

        stage('Push to ECR') {
            steps {
                sh """
                    aws ecr get-login-password --region ${AWS_REGION} \
                      | docker login --username AWS --password-stdin ${ECR_REPO}

                    docker tag ${CONTAINER_NAME}:${IMAGE_TAG} ${ECR_REPO}:${IMAGE_TAG}
                    docker tag ${CONTAINER_NAME}:${IMAGE_TAG} ${ECR_REPO}:latest

                    docker push ${ECR_REPO}:${IMAGE_TAG}
                    docker push ${ECR_REPO}:latest
                """
            }
        }

        stage('Deploy') {
            steps {
                sh """
                    docker pull ${ECR_REPO}:${IMAGE_TAG}

                    docker stop ${CONTAINER_NAME} || true
                    docker rm ${CONTAINER_NAME} || true

                    docker run -d \
                      --name ${CONTAINER_NAME} \
                      --restart unless-stopped \
                      -p 8501:8501 \
                      ${ECR_REPO}:${IMAGE_TAG}
                """
            }
        }

        stage('Smoke test') {
            steps {
                // Give the container a moment to come up, then hit Streamlit's
                // own health endpoint instead of assuming port 8501 == healthy.
                sh """
                    sleep 10
                    curl -f http://localhost:8501/_stcore/health
                """
            }
        }
    }

    post {
        success {
            echo "Deployed build #${env.BUILD_NUMBER} successfully."
        }
        failure {
            echo "Build #${env.BUILD_NUMBER} failed — see docs/RUNBOOK.md for common causes, or check `docker logs ${CONTAINER_NAME}`."
        }
    }
}
